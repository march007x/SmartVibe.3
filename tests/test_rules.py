"""เทสต์ของ core/rules.py — ตัวสรุปผลจากกฎวิศวกรรม

ทำได้เพราะ rules.py ไม่แตะ streamlit เลย เราเลยป้อนข้อมูลปลอมเข้าไปตรง ๆ ได้
เคสส่วนใหญ่ในไฟล์นี้เขียนขึ้นหลังเจอบั๊กจริง เพื่อไม่ให้บั๊กเดิมกลับมาอีก
"""
from smartvibe.config import Thresholds
from smartvibe.core import rules
from smartvibe.core.analysis import AnalysisResult, FloorResult

TH = Thresholds()


def make_result(mode="sine", T21=1.70, T32=1.38, coh=0.98,
                fns=(11.0, 11.0, 11.0), amps=(0.09, 0.15, 0.22),
                rms=0.05, healths=(None, None, None), n=900):
    r = AnalysisResult(fs=50.0, active_mode=mode, n_points=n,
                       f_drive=11.0, excitation_ok=rms >= TH.rms_min,
                       T21=T21, T32=T32, coh21=coh, coh32=coh)
    for i in range(3):
        fr = FloorResult(index=i, fn=fns[i], amp=amps[i], rms=rms,
                         sharpness=60.0, health=healths[i])
        r.floors.append(fr)
    return r


def base_ss(**kw):
    ss = {"base_T21": 1.70, "base_T32": 1.38,
          "base_fn0": 11.0, "base_fn1": 11.0, "base_fn2": 11.0}
    ss.update(kw)
    return ss


# ---------- ยังไม่ได้ล็อกค่าอ้างอิง ----------
def test_no_baseline_asks_to_lock():
    ss = {"base_T21": None, "base_T32": None,
          "base_fn0": None, "base_fn1": None, "base_fn2": None}
    v = rules.evaluate(make_result(), ss, TH)
    assert v.level == "info"
    assert "ค่าอ้างอิง" in v.headline
    assert any("ล็อก" in a for a in v.actions)


# ---------- โหมดไซน์: ชี้ว่าเสียหายช่วงชั้นไหน ----------
def test_healthy_reports_ok():
    v = rules.evaluate(make_result(), base_ss(), TH)
    assert v.level == "ok"
    assert "ไม่พบ" in v.headline


def test_span2_damage_is_localised():
    # ช่วงชั้น 2 เปลี่ยน 25% ส่วนช่วงชั้น 3 นิ่ง ต้องชี้ไปที่ช่วงชั้น 2
    v = rules.evaluate(make_result(T21=1.70 * 1.25), base_ss(), TH)
    assert v.level == "danger"
    assert "ช่วงชั้น 2" in v.headline
    assert "ช่วงชั้น 3" not in v.headline


def test_span3_damage_is_localised():
    v = rules.evaluate(make_result(T32=1.38 * 1.25), base_ss(), TH)
    assert v.level == "danger"
    assert "ช่วงชั้น 3" in v.headline


def test_small_change_stays_ok():
    # เปลี่ยนแค่ 5% ยังไม่ถึงเกณฑ์ ต้องไม่ตื่นตูม
    v = rules.evaluate(make_result(T21=1.70 * 1.05), base_ss(), TH)
    assert v.level == "ok"


def test_both_spans_same_direction_is_global():
    v = rules.evaluate(make_result(T21=1.70 * 1.25, T32=1.38 * 1.25),
                       base_ss(), TH)
    assert "ทั้งโครงสร้าง" in v.headline


# ---------- โหมดติดตามความถี่: บอกว่าเสียหายแค่ไหน ----------
def test_fn_mode_detects_stiffness_loss():
    # ความถี่ลด 10% เหลือ Health 81% คือเข้าเขตเฝ้าระวังแต่ยังไม่ถึงขั้นอันตราย
    v = rules.evaluate(
        make_result(mode="fn", fns=(9.9, 9.9, 9.9), healths=(81.0, 81.0, 81.0)),
        base_ss(), TH)
    assert v.level == "warn"
    assert "แข็งเกร็ง" in v.headline


def test_fn_mode_uniform_drop_says_cannot_localise():
    v = rules.evaluate(
        make_result(mode="fn", fns=(9.9, 9.9, 9.9), healths=(81.0, 81.0, 81.0)),
        base_ss(), TH)
    assert "ระบุตำแหน่งไม่ได้" in v.summary


# ---------- ประตูคุณภาพข้อมูล ----------
def test_weak_excitation_lowers_confidence_and_warns():
    v = rules.evaluate(make_result(rms=0.001), base_ss(), TH)
    assert v.confidence < 60
    assert any("แรงสั่น" in f.title for f in v.findings)


def test_low_coherence_is_flagged():
    v = rules.evaluate(make_result(coh=0.40), base_ss(), TH)
    assert any("เชื่อถือไม่ได้" in f.title for f in v.findings)
    assert v.level != "ok"          # ข้อมูลเชื่อไม่ได้ ห้ามสรุปว่าปกติ


def test_clean_data_gives_high_confidence():
    v = rules.evaluate(make_result(), base_ss(), TH)
    assert v.confidence >= 80


def test_confidence_is_bounded():
    for r in (make_result(rms=0.0001, coh=0.1, n=50), make_result()):
        v = rules.evaluate(r, base_ss(), TH)
        assert 5 <= v.confidence <= 99


# ---------- ข้อมูลเดิมต้องได้คำตอบเดิมเป๊ะ (จุดที่ต่างจาก AI) ----------
def test_same_input_gives_identical_output():
    a = rules.evaluate(make_result(T21=1.70 * 1.25), base_ss(), TH)
    b = rules.evaluate(make_result(T21=1.70 * 1.25), base_ss(), TH)
    assert (a.level, a.headline, a.summary, a.confidence) == \
           (b.level, b.headline, b.summary, b.confidence)


def test_ok_headline_never_contradicts_warn_badge():
    """ป้ายบอกเฝ้าระวัง แต่พาดหัวบอกไม่พบอะไร = ขัดกันเอง ห้ามเกิด"""
    v = rules.evaluate(make_result(coh=0.40), base_ss(), TH)
    assert v.level == "warn"
    assert "ไม่พบ" not in v.headline


def test_no_transmissibility_does_not_claim_healthy():
    """อ่านค่าไม่ได้ ต้องบอกว่าอ่านไม่ได้ ไม่ใช่บอกว่าปกติ"""
    v = rules.evaluate(make_result(T21=None, T32=None, coh=0.30), base_ss(), TH)
    assert "ปกติ" not in v.headline
    assert v.level != "ok"


# ---------- บั๊กที่เจอหน้างาน: อ่านค่าได้แค่ช่วงเดียว ----------
# เซ็นเซอร์ตัวเดียวหลวม ทำให้ช่วงนั้นอ่านไม่ได้ แต่อีกช่วงยังมีค่าปกติ
# โค้ดเดิมเจอเคสนี้แล้วหน้าเว็บพังทั้งหน้า
def test_only_span2_unreadable_does_not_crash():
    v = rules.evaluate(make_result(T21=None), base_ss(), TH)
    assert v.headline and v.level != "ok"


def test_only_span3_unreadable_does_not_crash():
    v = rules.evaluate(make_result(T32=None), base_ss(), TH)
    assert v.headline and v.level != "ok"


def test_partial_read_with_damage_still_localises():
    v = rules.evaluate(make_result(T21=None, T32=1.38 * 1.30), base_ss(), TH)
    assert "ช่วงชั้น 3" in v.headline
    assert "ช่วงชั้น 2" in v.summary     # ต้องบอกด้วยว่าอีกช่วงอ่านไม่ได้


def test_partial_read_without_change_is_not_declared_healthy():
    v = rules.evaluate(make_result(T21=None), base_ss(), TH)
    assert "ไม่พบความผิดปกติ" not in v.headline


def test_every_none_combination_never_raises():
    """ลองทุกแบบที่ข้อมูลอาจหายไป หน้าเว็บต้องไม่พังสักกรณี"""
    import itertools
    ss_variants = [base_ss(),
                   base_ss(base_T21=None), base_ss(base_T32=None),
                   base_ss(base_T21=None, base_T32=None)]
    for T21, T32, fn0, mode, ss in itertools.product(
            (1.70, 2.10, None), (1.38, 1.80, None), (11.0, None),
            ("sine", "fn"), ss_variants):
        r = make_result(mode=mode, T21=T21, T32=T32,
                        fns=(fn0, 11.0, 11.0), healths=(88.0, None, 65.0))
        v = rules.evaluate(r, ss, TH)
        assert v.headline, f"พาดหัวว่าง: {T21=} {T32=} {fn0=} {mode=}"
        assert 5 <= v.confidence <= 99
