"""ที่เก็บค่าที่ต้องจำข้ามรอบรีเฟรช

รวมไว้ที่เดียว จะได้ไม่ต้องไล่ setdefault กระจายเต็มโค้ด
"""
import time

from smartvibe import config as C


def init(ss):
    """ตั้งค่าเริ่มต้นให้ครบก่อนใช้งาน เรียกได้ทุกรอบ ของเดิมไม่หาย"""
    ss.setdefault("last_uptime", 0)
    ss.setdefault("stuck_counter", 0)
    ss.setdefault("log_t0", time.time())
    ss.setdefault("last_log_time", 0.0)
    ss.setdefault("base_T21", None)
    ss.setdefault("base_T32", None)
    ss.setdefault("T_hist21", [])
    ss.setdefault("T_hist32", [])
    ss.setdefault("health_log", [])
    for i in range(C.N_FLOORS):
        ss.setdefault(f"base_fn{i}", None)
        ss.setdefault(f"fn_hist{i}", [])
        ss.setdefault(f"amp_hist{i}", [])
        ss.setdefault(f"status{i}", "green")
        ss.setdefault(f"consec{i}", 0)
        ss.setdefault(f"consec_dir{i}", None)


def lock_baseline(ss, result) -> bool:
    """จำสภาพตอนนี้ไว้เป็นค่าอ้างอิง คืน False ถ้ายังจำไม่ได้

    ระบบทั้งหมดทำงานด้วยการเทียบกับจุดนี้ ถ้าข้อมูลรอบนี้ยังไม่ดีพอ
    ปล่อยให้ล็อกไปจะเทียบผิดไปตลอด
    """
    if not result.excitation_ok:
        return False
    if any(f.fn is None for f in result.floors):
        return False
    if result.active_mode == "sine" and result.T21 is None:
        return False

    for i, fr in enumerate(result.floors):
        ss[f"base_fn{i}"] = fr.fn
        ss[f"status{i}"] = "green"
        ss[f"consec{i}"] = 0
        ss[f"consec_dir{i}"] = None
    ss["base_T21"], ss["base_T32"] = result.T21, result.T32
    return True


def reset_all(ss):
    """ล้างทุกอย่างกลับไปเหมือนเพิ่งเปิดเว็บ"""
    for i in range(C.N_FLOORS):
        ss[f"base_fn{i}"] = None
        ss[f"fn_hist{i}"] = []
        ss[f"amp_hist{i}"] = []
        ss[f"status{i}"] = "green"
        ss[f"consec{i}"] = 0
        ss[f"consec_dir{i}"] = None
    ss["base_T21"] = ss["base_T32"] = None
    ss["T_hist21"], ss["T_hist32"] = [], []
    ss["health_log"] = []
    ss["log_t0"] = time.time()
    ss["last_log_time"] = 0.0
    ss.pop("ai_result", None)
    ss.pop("ai_trend", None)
    ss.pop("ai_job", None)


def log_health(ss, result) -> bool:
    """จด Health ลงสมุดทุก ๆ 30 วินาที ไว้ให้ AI ดูแนวโน้ม

    ห้ามจดทุกรอบรีเฟรช ไม่งั้นชั่วโมงเดียวได้เป็นพันจุด
    เปลืองหน่วยความจำ และคำถามที่ส่งให้ AI จะยาวเกินจำเป็น

    คืน True ถ้ารอบนี้จดจริง
    """
    if not result.excitation_ok:
        return False                      # เขย่าไม่แรงพอ ค่าไม่น่าเชื่อ ไม่ต้องจด
    healths = [f.health for f in result.floors]
    if all(h is None for h in healths):
        return False                      # ยังไม่ได้ล็อกค่าอ้างอิง

    now = time.time()
    if now - ss["last_log_time"] < C.TREND_SAMPLE_SEC:
        return False
    ss["last_log_time"] = now

    ss["health_log"].append({
        "t": round(now - ss["log_t0"], 1),
        "h": [round(h, 1) if h is not None else None for h in healths],
        "fn": [round(f.fn, 3) if f.fn else None for f in result.floors],
        "mode": result.active_mode,
    })
    if len(ss["health_log"]) > C.TREND_MAX_POINTS:
        del ss["health_log"][:-C.TREND_MAX_POINTS]
    return True


def update_stuck(ss, df) -> int:
    """นับว่าข้อมูลไม่ขยับมากี่รอบแล้ว ใช้จับอาการบอร์ดเงียบ"""
    cur = df["uptime_ms"].iloc[-1]
    if cur == ss.last_uptime:
        ss.stuck_counter += 1
    else:
        ss.stuck_counter, ss.last_uptime = 0, cur
    return ss.stuck_counter
