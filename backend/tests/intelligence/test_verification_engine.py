import pytest

from app.verification import engine as e

PROFILE = {"name": "Indus Agro Pvt Ltd", "owner_name": "Ali Khan", "owner_cnic": "35202-1234567-1", "registration_number": "0123456"}


def test_signature_validation():
    assert e.validate_upload(b"%PDF-1.7 x", "application/pdf", "tax", 1000) == "application/pdf"
    assert e.validate_upload(b"\x89PNG\r\n\x1a\nxx", "image/png", "cnic", 1000) == "image/png"
    assert e.validate_upload(b"\xff\xd8\xff\xe0xx", "image/jpg", "registration", 1000) == "image/jpeg"


@pytest.mark.parametrize("data,mime,doc,code,status", [
    (b"", "application/pdf", "tax", "empty_file", 400),
    (b"MZ\x90\x00", "application/pdf", "tax", "unsupported_media_type", 415),
    (b"%PDF-1.7", "image/png", "tax", "mime_mismatch", 415),
    (b"%PDF-1.7", "application/pdf", "passport", "invalid_doc_type", 400),
])
def test_rejections(data, mime, doc, code, status):
    with pytest.raises(e.UploadRejected) as ex:
        e.validate_upload(data, mime, doc, 1000)
    assert ex.value.code == code and ex.value.status == status


def test_size_boundary():
    ok = b"%PDF-" + b"a" * 995
    assert len(ok) == 1000 and e.validate_upload(ok, "application/pdf", "tax", 1000)
    with pytest.raises(e.UploadRejected) as ex:
        e.validate_upload(ok + b"a", "application/pdf", "tax", 1000)
    assert ex.value.status == 413


def test_missing_engines_raise_unavailable(monkeypatch):
    monkeypatch.setattr(e, "tesseract_available", lambda: False)
    monkeypatch.setattr(e, "easyocr_available", lambda: False)
    with pytest.raises(e.OCRUnavailable):
        e.run_ocr([object()])


def test_easyocr_fallback_below_confidence():
    text, conf, eng = e.run_ocr([1], tesseract=lambda i: ("blurry", 0.59), easy=lambda i: ("clear text", 0.9))
    assert (text, eng) == ("clear text", "easyocr")
    text, conf, eng = e.run_ocr([1], tesseract=lambda i: ("good", 0.6), easy=lambda i: ("other", 0.99))
    assert (text, eng) == ("good", "tesseract")  # 0.6 is not below threshold


def test_extract_and_compare():
    text = "Business Name: INDUS AGRO (PRIVATE) LIMITED\nOwner Name: Ali Khan\nCNIC 35202-1234567-1\nRegistration No: 0123456"
    f = e.extract_fields(text, "registration")
    assert f == {"cnic": "35202-1234567-1", "name": "INDUS AGRO (PRIVATE) LIMITED", "owner": "Ali Khan", "registration_no": "0123456"}
    sims, rules = e.compare_document(f, PROFILE)
    assert sims["cnic"] == 1.0 and sims["owner"] == 1.0 and sims["registration_no"] == 1.0
    assert sims["name"] > 0.8
    assert all(rules.values())


def test_similarity_and_rules():
    assert e.similarity("ABC Traders", "abc  traders.") == 1.0
    assert e.similarity("", "") == 0.0
    assert 0 < e.similarity("kitten", "sitting") < 1
    assert e.rule_ok("cnic", "35202-1234567-1") and e.rule_ok("cnic", "3520212345671")
    assert not e.rule_ok("cnic", "35202-123456-1")
    assert not e.rule_ok("registration_no", "ABCDEF")


def _doc(t, readable, sims=None, rules=None):
    return e.DocOutcome(t, readable, similarities=sims or {}, rules=rules or {})


def test_trust_score_formula_and_threshold():
    perfect = [_doc(t, True, {"name": 1.0}, {"name": True}) for t in e.DOC_TYPES]
    r = e.trust_score(perfect, 3)
    assert r["trust_score"] == 100 and r["badge"] == "verified"
    # S=0.5, V=1, C=1 -> 100*(0.225+0.35+0.2)=77.5 -> 78 (half-up)
    half = [_doc(t, True, {"name": 0.5}, {"name": True}) for t in e.DOC_TYPES]
    assert e.trust_score(half, 3)["trust_score"] == 78


def test_threshold_boundary_70_vs_69():
    # S=s, V=1, C=1: score = 45s + 55. s=1/3 -> 70.0 -> verified ; s=0.31 -> 68.95 -> 69 -> pending
    at = [_doc(t, True, {"name": 1 / 3}, {"name": True}) for t in e.DOC_TYPES]
    below = [_doc(t, True, {"name": 0.31}, {"name": True}) for t in e.DOC_TYPES]
    assert e.trust_score(at, 3) ["trust_score"] == 70 and e.trust_score(at, 3)["badge"] == "verified"
    assert e.trust_score(below, 3)["trust_score"] == 69 and e.trust_score(below, 3)["badge"] == "pending"


def test_requires_three_readable_docs():
    two = [_doc("registration", True, {"n": 1.0}, {"n": True}), _doc("tax", True, {"n": 1.0}, {"n": True}), _doc("cnic", False)]
    r = e.trust_score(two, 3)
    assert r["trust_score"] == 93 and r["badge"] == "pending"


def test_no_documents_not_verified_and_failed_ocr_never_verified():
    assert e.trust_score([], 0)["badge"] == "not_verified"
    failed = [_doc(t, False) for t in e.DOC_TYPES]
    r = e.trust_score(failed, 3)
    assert r["trust_score"] == 0 and r["badge"] == "pending"


def test_fraud_indicators():
    a = e.DocOutcome("cnic", True, fields={"cnic": "11111-1111111-1"}, similarities={"name": 0.2})
    b = e.DocOutcome("tax", True, fields={"cnic": "35202-1234567-1"})
    names = {i["indicator"] for i in e.fraud_indicators([a, b], PROFILE, duplicate_hash=True)}
    assert {"cnic_inconsistent_across_documents", "name_mismatch_cnic", "document_reused_by_another_business"} <= names
    assert "cnic_mismatch_with_profile" not in names  # profile CNIC matches one document
    only = e.DocOutcome("cnic", True, fields={"cnic": "11111-1111111-1"})
    assert "cnic_mismatch_with_profile" in {i["indicator"] for i in e.fraud_indicators([only], PROFILE)}


def test_preprocess_real_image():
    np = pytest.importorskip("numpy")
    cv2 = pytest.importorskip("cv2")
    img = np.full((60, 200, 3), 255, np.uint8)
    cv2.putText(img, "TEST", (10, 45), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 2)
    ok, buf = cv2.imencode(".png", img)
    imgs = e.decode_to_images(buf.tobytes(), "image/png")
    out = e.preprocess(imgs[0])
    assert out.shape == (60, 200) and set(np.unique(out)) <= {0, 255}
