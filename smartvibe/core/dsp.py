"""แปลงสัญญาณสั่นสะเทือนให้กลายเป็นตัวเลขที่อ่านความหมายได้

เนื้อหาในไฟล์นี้เป็นคณิตศาสตร์ล้วน ๆ ไม่รู้จักหน้าเว็บเลย
ทดสอบด้วย: pytest tests/test_dsp.py
"""
import numpy as np
from scipy.signal import coherence, csd, welch

from smartvibe import config as C

# numpy รุ่นใหม่เปลี่ยนชื่อ trapz เป็น trapezoid
try:
    _integrate = np.trapezoid
except AttributeError:
    _integrate = np.trapz


def estimate_fs(t_ms: np.ndarray, nominal: float = C.NOMINAL_FS) -> float:
    """เดาว่าจริง ๆ แล้วข้อมูลมาถี่แค่ไหน จากช่วงห่างกลางของเวลาที่ประทับมา"""
    dt = np.diff(np.asarray(t_ms, dtype=float))
    dt = dt[(dt >= 5) & (dt <= 150)]        # ตัดค่าเพี้ยนทิ้งก่อนหาค่ากลาง
    return float(1000.0 / np.median(dt)) if len(dt) >= 10 else nominal


def resample_uniform(t_ms: np.ndarray, sig: np.ndarray, fs: float) -> np.ndarray:
    """จัดข้อมูลที่มาไม่ตรงจังหวะให้เรียงห่างเท่ากันก่อน

    เครื่องมือวิเคราะห์ความถี่ทุกตัวสมมติว่าข้อมูลมาสม่ำเสมอ
    """
    t = (np.asarray(t_ms, float) - t_ms[0]) / 1000.0
    if t[-1] <= 0:
        return np.asarray(sig, float)
    return np.interp(np.arange(0.0, t[-1], 1.0 / fs), t, np.asarray(sig, float))


def compute_psd(sig: np.ndarray, fs: float):
    """กระจายสัญญาณออกเป็นสเปกตรัม ว่าพลังงานไปกองอยู่ที่ความถี่ไหนบ้าง

    ความยาวหน้าต่าง (NPERSEG) ต้องคงที่เสมอ ถ้าปล่อยให้แปรตามจำนวนข้อมูล
    ความละเอียดของสเปกตรัมจะเปลี่ยน แล้วค่าแอมพลิจูดจะกระโดดเองทั้งที่ตึกไม่ได้เปลี่ยน
    """
    sig = np.asarray(sig, float)
    n = min(C.NPERSEG, len(sig))
    if n < 64:
        return None, None
    return welch(sig, fs=fs, nperseg=n, noverlap=n // 2,
                 window="hann", detrend="linear", scaling="density")


def band_rms(fw, psd, lo: float, hi: float) -> float:
    """แรงสั่นเฉลี่ยในช่วงความถี่ที่สนใจ

    ต้องอินทิเกรตพื้นที่ใต้กราฟ ไม่ใช่บวกค่าเฉย ๆ
    เพราะสเปกตรัมมีหน่วยเป็น "ต่อ Hz" ถ้าบวกดื้อ ๆ ค่าจะเปลี่ยนตามความละเอียดกราฟ
    """
    m = (fw >= lo) & (fw <= hi)
    if not m.any():
        return 0.0
    return float(np.sqrt(max(_integrate(psd[m], fw[m]), 0.0)))


def _parabolic(fw, psd, idx: int) -> float:
    """ประมาณยอดพีคให้ละเอียดกว่าช่องกราฟ โดยฟิตเส้นโค้งผ่าน 3 จุดรอบยอด"""
    if idx <= 0 or idx >= len(psd) - 1:
        return float(fw[idx])
    y0, y1, y2 = (np.log(psd[j] + 1e-20) for j in (idx - 1, idx, idx + 1))
    den = y0 - 2 * y1 + y2
    d = float(np.clip(0.5 * (y0 - y2) / den, -0.5, 0.5)) if abs(den) > 1e-12 else 0.0
    return float(fw[idx] + d * (fw[1] - fw[0]))


def peak_frequency(fw, psd, fs=None, lo=C.SEARCH_LO, hi=C.SEARCH_HI):
    """หายอดที่สูงที่สุด คืน (ความถี่, ความคมของยอด)

    เพดานการค้นถูกบีบไม่ให้เกิน 0.45 เท่าของอัตราสุ่ม
    เพราะเหนือกว่านั้นเครื่องมองไม่เห็น และความถี่จริงจะพับกลับลงมาเป็นยอดปลอม
    """
    if fs is not None:
        hi = min(hi, fs * 0.45)
    m = (fw >= lo) & (fw <= hi)
    if not m.any():
        return None, 0.0
    band = psd[m]
    idx = np.where(m)[0][int(np.argmax(band))]
    sharp = float(psd[idx] / (np.median(band) + 1e-20))
    return _parabolic(fw, psd, idx), sharp


def top_peaks(fw, psd, fs=None, n=3, lo=C.SEARCH_LO, hi=C.SEARCH_HI, min_sep=1.0):
    """หายอดเด่น n อันดับ ที่ห่างกันอย่างน้อย min_sep Hz

    ไว้ดูว่าสัญญาณสะอาดไหม ถ้าลำโพงเล่นความถี่ต่ำไม่ไหว
    จะเห็นยอดโผล่ที่ f, 2f, 3f พร้อมกัน ซึ่งการดูยอดเดียวจะมองไม่เห็น
    """
    if fs is not None:
        hi = min(hi, fs * 0.45)
    m = (fw >= lo) & (fw <= hi)
    if not m.any():
        return []
    idxs = np.where(m)[0]
    med = float(np.median(psd[idxs])) + 1e-20
    out = []
    for i in idxs[np.argsort(psd[idxs])[::-1]]:
        f = _parabolic(fw, psd, int(i))
        if all(abs(f - g) >= min_sep for g, _ in out):
            out.append((f, float(psd[i] / med)))
        if len(out) >= n:
            break
    return out


def tracked_peak(fw, psd, center, half=C.TRACK_HALF):
    """ตามดูว่ายอดเดิมเลื่อนไปไหนแล้ว คืน (ความถี่, แรงสั่น, เลื่อนไปเท่าไร)

    ข้อจำกัดที่ต้องรู้ก่อนใช้: ถ้ากระตุ้นด้วยเสียงความถี่เดียวนิ่ง ๆ
    ตึกจะสั่นที่ความถี่ลำโพงเท่านั้น เสียงประจำตัวของตึกจะไม่โผล่มาในสเปกตรัมเลย
    ฟังก์ชันนี้จึงคืนค่าเดิมทุกครั้งและตามหาอะไรไม่ได้
    ต้องเปลี่ยนวิธีกระตุ้นเป็นแบบกว้าง ๆ (เคาะ / white noise / sweep) ไม่ใช่แก้โค้ด
    """
    if center is None:
        return None, 0.0, 0.0
    m = (fw >= center - half) & (fw <= center + half)
    if not m.any():
        return None, 0.0, 0.0
    idx = np.where(m)[0][int(np.argmax(psd[m]))]
    f_pk = _parabolic(fw, psd, idx)
    df = fw[1] - fw[0]
    amp = band_rms(fw, psd, f_pk - 3 * df, f_pk + 3 * df)
    return f_pk, amp, float(f_pk - center)


def wideband_energy(fw, psd, fs=None, lo=C.SEARCH_LO, hi=C.SEARCH_HI) -> float:
    """พลังงานรวมทั้งย่าน ใช้เป็นตัวสำรองเวลาหายอดไม่เจอ"""
    if fs is not None:
        hi = min(hi, fs * 0.45)
    return band_rms(fw, psd, lo, hi)


def transmissibility_h1(sig_in, sig_out, fs, f_center, half=0.5):
    """ชั้นบนสั่นแรงกว่าชั้นล่างกี่เท่า พร้อมคะแนนความน่าเชื่อถือ

    ใช้วิธี H1 แทนการหารแอมพลิจูดตรง ๆ เพราะทนสัญญาณรบกวนได้ดีกว่า
    และได้ค่า coherence แถมมาบอกว่า "การสั่นสองชั้นนี้มาจากแหล่งเดียวกันจริงไหม"

    คืน (อัตราส่วน, coherence) — อัตราส่วนเป็น None ถ้า coherence ต่ำกว่าเกณฑ์
    ยอมไม่ตอบ ดีกว่าตอบด้วยตัวเลขที่เชื่อไม่ได้
    """
    n = min(C.NPERSEG, len(sig_in), len(sig_out))
    if n < 64:
        return None, 0.0
    kw = dict(fs=fs, nperseg=n, noverlap=n // 2, window="hann", detrend="linear")
    f, Pxx = welch(sig_in, **kw)
    _, Pxy = csd(sig_in, sig_out, **kw)
    _, Cxy = coherence(sig_in, sig_out, **kw)

    m = (f >= f_center - half) & (f <= f_center + half)
    if not m.any():
        return None, 0.0
    T = float(np.abs(np.sum(Pxy[m]) / (np.sum(Pxx[m]) + 1e-20)))
    coh = float(np.mean(Cxy[m]))
    return (T if coh >= C.COH_MIN else None), coh
