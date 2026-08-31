"""สูตรคำนวณความเสียหาย และตัวคุมการเปลี่ยนสถานะสี

ทุกฟังก์ชันที่นี่รับตัวเลขเข้า คืนตัวเลขออก ไม่มีผลข้างเคียง
"""
import numpy as np

from smartvibe.config import MIN_CONSEC, Thresholds


def health_from_fn(fn_now, fn_base):
    """Health = ความแข็งเกร็งที่เหลืออยู่ คิดเป็นเปอร์เซ็นต์

    มาจาก fn ∝ √(k/m) เลยได้ k/k₀ = (fn/fn₀)²
    พูดง่าย ๆ คือ ตึกนิ่มลง เสียงประจำตัวจะต่ำลง

    ใช้ได้เฉพาะตอนกระตุ้นแบบกว้าง ๆ (เคาะ, white noise, sweep)
    ถ้าเปิดลำโพงความถี่เดียว ค่าที่วัดได้คือความถี่ลำโพง ไม่ใช่ของตึก
    """
    if not fn_now or not fn_base:
        return None
    return float(np.clip((fn_now / fn_base) ** 2 * 100.0, 0.0, 130.0))


def similarity_pct(now, base):
    """สองค่านี้เหมือนกันกี่เปอร์เซ็นต์ (ใช้กับ Transmissibility)

    สมมาตร คือค่าจะเพิ่มหรือลดก็ทำให้เปอร์เซ็นต์ตกเท่ากัน
    เพราะเราสนใจว่า "เปลี่ยนไปไหม" ไม่ใช่ "เปลี่ยนไปทางไหน"
    """
    if base is None or now is None or base <= 0 or now <= 0:
        return None
    return float(100.0 * min(now, base) / max(now, base))


def next_status(status: str, consec: int, direction, pct: float, th: Thresholds):
    """ตัดสินสีสถานะรอบถัดไป

    กติกาสำคัญ: ต้องเข้าเงื่อนไขติดกันครบ MIN_CONSEC รอบถึงจะยอมเปลี่ยนสี
    ไม่งั้นสัญญาณรบกวนรอบเดียวก็ทำให้ไฟกระพริบแล้ว

    คืน (สีใหม่, นับได้กี่รอบแล้ว, กำลังไปทางไหน)
    """
    if status == "green":
        consec = consec + 1 if pct < th.g2y else 0
        if consec >= MIN_CONSEC:
            return "yellow", 0, None
        return "green", consec, direction

    if status == "yellow":
        # เหลืองไปได้สองทาง เลยต้องดูด้วยว่ากำลังไปทางเดิมหรือเปล่า
        cur = "up" if pct >= th.y2g else ("down" if pct < th.y2r else None)
        if cur != direction:
            consec = 0
        if cur is None:
            return "yellow", 0, None
        consec += 1
        if consec >= MIN_CONSEC:
            return ("green" if cur == "up" else "red"), 0, None
        return "yellow", consec, cur

    # แดง
    consec = consec + 1 if pct >= th.r2y else 0
    if consec >= MIN_CONSEC:
        return "yellow", 0, None
    return "red", consec, direction


def median_filter(history: list, value: float, size: int) -> float:
    """ใส่ค่าใหม่เข้าไป แล้วคืนค่ากลางของ N รอบล่าสุด

    ช่วยให้ค่าเด้งแรง ๆ รอบเดียวไม่ลากผลลัพธ์ไปด้วย
    หมายเหตุ: ฟังก์ชันนี้แก้ list ที่ส่งเข้ามาโดยตรง
    """
    history.append(value)
    while len(history) > size:
        history.pop(0)
    return float(np.median(history))
