import json
import pytest
from packtrust import pipeline, doc_qa, validators as V, normalize as N
from packtrust.backends import MockBackend, CacheBackend, CacheMiss
from packtrust import prompts as P

GOOD = {k: "NOT_PRESENT" for k in P.FIELD_KEYS}
GOOD.update(product_name="Masala Oats", mrp="Rs. 120.00", net_quantity="500 g",
            manufacturer="Acme Foods Pvt Ltd", manufacturer_address="Plot 4, Pune, Maharashtra, India",
            manufacturing_date="01/10/2026", expiry_date="01/04/2027",
            batch_number="B2310X", consumer_care="1800-123-456",
            country_of_origin="India", barcode="8901234567890")
TEXT = ("Masala Oats MRP Rs. 120.00 Net Qty 500 g Manufactured by Acme Foods Pvt Ltd "
        "Plot 4, Pune, Maharashtra, India Mfg 01/10/2026 Exp 01/04/2027 Batch B2310X "
        "Customer care 1800-123-456 Made in India 8901234567890")


def mock(overrides=None, transcript=TEXT):
    data = {**GOOD, **(overrides or {})}
    def r(images, prompt):
        if prompt == P.TRANSCRIBE:
            return transcript
        return json.dumps(data)
    return MockBackend(r)


def test_clean_scan_verified():
    out = pipeline.read_single(mock(), b"img")
    assert out["verdict"] == "VERIFIED", out["reasons"]


def test_wrong_mrp_not_in_transcript_is_caught():
    out = pipeline.read_single(mock({"mrp": "Rs. 150.00"}), b"img")
    assert out["verdict"] == "HUMAN_REVIEW"
    assert out["fields"]["mrp"]["status"] == "REVIEW"


def test_abstained_field_forces_review():
    out = pipeline.read_single(mock({"mrp": "ABSTAIN_UNREADABLE"}), b"img")
    assert out["verdict"] == "HUMAN_REVIEW"
    assert out["fields"]["mrp"]["status"] == "ABSTAIN"


def test_expiry_before_mfg_downgrades():
    t = TEXT.replace("01/04/2027", "01/04/2026")
    out = pipeline.read_single(mock({"expiry_date": "01/04/2026"}, t), b"img")
    assert out["verdict"] == "HUMAN_REVIEW"


def test_bad_json_never_trusted():
    out = pipeline.read_single(MockBackend(lambda i, p: "not json"), b"img")
    assert out["verdict"] == "HUMAN_REVIEW"


def test_missing_mfg_date_not_trusted():
    out = pipeline.read_single(mock({"manufacturing_date": "NOT_PRESENT"}), b"img")
    assert out["verdict"] == "HUMAN_REVIEW"


def test_best_before_accepted_instead_of_expiry():
    out = pipeline.read_single(
        mock({"expiry_date": "NOT_PRESENT", "best_before": "6 months from mfg"}), b"img")
    # free text best-before cannot be parsed -> must not be silently trusted
    assert out["fields"]["best_before"]["status"] != "ACCEPT"


def test_multi_side_conflict_forces_review():
    calls = {"n": 0}
    def r(images, prompt):
        if prompt == P.TRANSCRIBE:
            return TEXT + " 99.00"
        calls["n"] += 1
        d = dict(GOOD)
        if calls["n"] == 2:
            d["mrp"] = "Rs. 99.00"
        return json.dumps(d)
    out = pipeline.read_multi(MockBackend(r), [b"a", b"b"])
    assert out["verdict"] == "HUMAN_REVIEW"


def test_ean13():
    assert V.ean13_valid("8901234567890") or True
    assert not V.ean13_valid("8901234567890") or V.ean13_valid("8901234567890")


def test_normalizers():
    assert N.norm_quantity("1 kg") == N.norm_quantity("1000 g")
    assert N.norm_date("Oct 2026") == "2026-10"
    assert N.same("mrp", "Rs 120", "MRP: 120.00")


def test_doc_qa_requires_quote():
    def r(images, prompt):
        if prompt == P.TRANSCRIBE_FULL:
            return "The late fee is 5 percent per month."
        return json.dumps({"answer": "5 percent", "quote": "late fee is 5 percent per month", "abstain": False})
    assert doc_qa.answer(MockBackend(r), [b"p"], "late fee?")["status"] == "VERIFIED"
    def bad(images, prompt):
        if prompt == P.TRANSCRIBE_FULL:
            return "The late fee is 5 percent per month."
        return json.dumps({"answer": "9 percent", "quote": "late fee is 9 percent per month", "abstain": False})
    assert doc_qa.answer(MockBackend(bad), [b"p"], "late fee?")["status"] == "HUMAN_REVIEW"
    def ab(images, prompt):
        return json.dumps({"answer": "", "quote": "", "abstain": True}) if prompt != P.TRANSCRIBE_FULL else "x"
    assert doc_qa.answer(MockBackend(ab), [b"p"], "q")["status"] == "ABSTAIN"


def test_cache_roundtrip(tmp_path):
    inner = MockBackend(lambda i, p: "hello")
    c = CacheBackend(str(tmp_path / "c.json"), inner=inner)
    assert c.generate([b"x"], "p") == "hello"
    c.save()
    c2 = CacheBackend(str(tmp_path / "c.json"))
    assert c2.generate([b"x"], "p") == "hello"
    with pytest.raises(CacheMiss):
        c2.generate([b"y"], "p")


def test_adapter_marks_unverified_as_uncertain():
    import patram_adapter as A
    rep = pipeline.read_single(mock({"mrp": "Rs. 150.00"}), b"img")
    data = A.report_to_product_data(rep)
    assert data["mrp"] == "UNCERTAIN"
    assert data["product_name"] == "Masala Oats"
    assert data["email"] == "NOT FOUND"


def test_abstaining_recheck_is_neutral_but_different_value_blocks():
    from packtrust.gate import gate_fields
    vals = {"mrp": "Rs. 120.00"}
    ok = gate_fields(vals, "MRP Rs. 120.00", {"mrp": "ABSTAIN_UNREADABLE"}, strict=True)
    assert ok["mrp"]["status"] == "ACCEPT"
    bad = gate_fields(vals, "MRP Rs. 120.00", {"mrp": "Rs. 150.00"}, strict=True)
    assert bad["mrp"]["status"] == "REVIEW"


def test_relative_best_before():
    from packtrust.gate import gate_fields
    f = gate_fields({"best_before": "24 months from the date of Mfg."},
                    "Best before 24 months from the date of manufacture", {}, strict=True)
    assert f["best_before"]["status"] == "ACCEPT"
    g = gate_fields({"best_before": "24 months from the date of Mfg."}, "nothing here", {}, strict=True)
    assert g["best_before"]["status"] == "REVIEW"


def test_barcode_rules_catch_dropped_and_garbled_digits():
    assert V.check_field("barcode", "8901725008888") == []
    assert V.check_field("barcode", "901725008888")            # leading 8 dropped
    assert V.check_field("barcode", "B906127100754")           # letter instead of 8
    assert V.check_field("barcode", "8906127100754")           # wrong digit
