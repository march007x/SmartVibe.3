"""ค่าตั้งต้นทั้งหมดของแดชบอร์ด — อยากปรับพฤติกรรมระบบ แก้ที่ไฟล์นี้ไฟล์เดียว

ส่วนที่เป็นความลับ (โดเมน Firebase, API key) ไม่ได้อยู่ที่นี่
มันอยู่ใน .streamlit/secrets.toml ซึ่งไม่ถูกอัปขึ้น GitHub
"""
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import streamlit as st

# โฟลเดอร์บนสุดของโปรเจกต์ (ถัดจากแพ็กเกจนี้ขึ้นไปหนึ่งชั้น)
ROOT = Path(__file__).resolve().parent.parent
_SECRETS_FILE = ROOT / ".streamlit" / "secrets.toml"


@lru_cache(maxsize=1)
def _file_secrets() -> dict:
    """อ่าน .streamlit/secrets.toml ตรง ๆ ด้วยตัวเอง

    เผื่อกรณีที่ Streamlit หาไฟล์ไม่เจอ เพราะมันหาจากโฟลเดอร์ที่สั่งรัน
    ไม่ใช่โฟลเดอร์ของโปรเจกต์
    """
    if not _SECRETS_FILE.exists():
        return {}
    try:
        try:
            import tomllib                  # Python 3.11 ขึ้นไปมีมาให้เลย
        except ImportError:
            import tomli as tomllib         # 3.10 ต้องลงเพิ่ม
        return tomllib.loads(_SECRETS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def secret(key: str, default: str = "") -> str:
    """ขอค่าลับสักตัว ไล่หาจาก 4 ที่ตามลำดับ

    1. st.secrets      — ช่อง Secrets บน Streamlit Cloud
    2. ไฟล์ secrets.toml ในโปรเจกต์ — ตอนรันบนเครื่องตัวเอง
    3. environment variable — เผื่อ deploy ด้วยวิธีอื่น เช่น Docker
    4. ค่า default     — ไม่เจอเลยก็ยังไม่พัง

    st.secrets จะโยน error ถ้าไม่มีไฟล์ secrets เลย เลยต้องครอบ try ไว้
    """
    try:
        val = st.secrets.get(key, None)
        if val not in (None, ""):
            return str(val)
    except Exception:
        pass

    val = _file_secrets().get(key)
    if val not in (None, ""):
        return str(val)

    return os.environ.get(key, default)


# ---------- Firebase ----------
# DB_PATH ต้องตรงกับที่ตั้งไว้ในเฟิร์มแวร์เป๊ะ ๆ
# ถ้าสองฝั่งชี้คนละที่ ข้อมูลจะไม่มาถึงแดชบอร์ดเลย
FIREBASE_DOMAIN = secret("FIREBASE_DOMAIN")
FIREBASE_TOKEN = secret("FIREBASE_TOKEN")
DB_PATH = "History3F"
META_PATH = "History3F_meta"

# ---------- การดึงข้อมูล ----------
BUFFER_SIZE = 900     # เก็บไว้ในหน่วยความจำกี่จุด (900 จุด = 18 วินาทีที่ 50 Hz)
FIRST_FETCH = 600     # เปิดหน้าเว็บครั้งแรกดึงมาเท่านี้
INCR_LIMIT = 400      # รอบถัด ๆ ไปดึงแค่ของใหม่ ไม่เกินเท่านี้
REFRESH_MS = 2200     # รีเฟรชหน้าเว็บทุกกี่มิลลิวินาที
                      # ต้องยาวกว่าเวลาประมวลผลจริง (~1,250 ms) เสมอ
                      # ไม่งั้นรอบใหม่จะมาตัดงานรอบเก่าทิ้งกลางคัน
HTTP_TIMEOUT = 3.0

# ---------- การประมวลผลสัญญาณ ----------
NPERSEG = 512         # ความยาวหน้าต่างของ Welch — ต้องคงที่
                      # ถ้าปล่อยให้แปรตามจำนวนข้อมูล ค่าแอมพลิจูดจะกระโดดเอง
                      # ทั้งที่โครงสร้างไม่ได้เปลี่ยนอะไรเลย
NOMINAL_FS = 50.0     # อัตราสุ่มที่ออกแบบไว้
SEARCH_LO = 2.0       # ค้นหาพีคในช่วงความถี่นี้
SEARCH_HI = 24.0      # จะถูกบีบไม่ให้เกิน 0.45 เท่าของอัตราสุ่มอีกชั้น
TRACK_HALF = 2.0      # ตามล่าพีคในระยะ ±เท่านี้ Hz
COH_MIN = 0.75        # ต่ำกว่านี้ถือว่าข้อมูลรอบนั้นเชื่อไม่ได้

# ---------- ตรรกะสถานะ ----------
HISTORY_SIZE = 7      # กรองด้วยค่ามัธยฐานจากกี่รอบล่าสุด
MIN_CONSEC = 3        # ต้องเข้าเงื่อนไขติดกันกี่รอบถึงยอมเปลี่ยนสถานะ (กันไฟกระพริบ)
SINE_SHARP = 40       # พีคคมเกินนี้ = น่าจะโดนกระตุ้นด้วยเสียงความถี่เดียว

FLOOR_NAMES = ["ชั้น 1", "ชั้น 2", "ชั้น 3"]
N_FLOORS = 3

# ---------- ประวัติที่เก็บไว้ให้ AI ดูแนวโน้ม ----------
TREND_SAMPLE_SEC = 30    # จดค่าลงสมุดทุกกี่วินาที (ไม่ใช่ทุกรอบรีเฟรช)
TREND_MAX_POINTS = 240   # เก็บย้อนหลังกี่จุด (240 จุด ≈ 2 ชั่วโมง)


@dataclass
class Thresholds:
    """เกณฑ์เปลี่ยนสีสถานะ ผู้ใช้เลื่อนปรับเองได้จากแถบด้านซ้าย

    เกณฑ์ขาฟื้นตั้งสูงกว่าขาลงเล็กน้อย เหมือนแอร์ที่ตัดที่ 25 องศา
    แล้วกลับมาทำงานที่ 26 ถ้าใช้เลขเดียวกันสถานะจะกระพริบไปมาไม่หยุด
    """
    g2y: float = 90.0        # เขียว → เหลือง เมื่อ Health ต่ำกว่านี้
    y2r: float = 70.0        # เหลือง → แดง
    y2g: float = 94.0        # เหลือง → เขียว (ขาฟื้น)
    r2y: float = 75.0        # แดง → เหลือง (ขาฟื้น)
    rms_min: float = 0.010   # ต่ำกว่านี้ถือว่ายังเขย่าไม่แรงพอ
