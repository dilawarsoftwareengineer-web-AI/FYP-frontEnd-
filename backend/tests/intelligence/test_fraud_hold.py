"""A flagged document set stays Pending until an administrator decides (BR-4, FR-12.2)."""
import pytest

import app.database.models as m
from app.verification import engine, service
from tests.intelligence.test_api_integration import env  # noqa: F401  (fixture)

CLEAN = {"name": "Indus Agro", "cnic": "35202-1234567-1"}


@pytest.fixture()
def flow(env, monkeypatch):  # noqa: F811
    """Three readable documents with matching scores; `flags` controls what the fraud checks report."""
    client, as_, _, _, S, _ = env
    db = S()
    b = db.query(m.BusinessProfile).filter_by(name="Indus Agro").one()
    b.badge, b.trust_score = "pending", None
    for t in engine.DOC_TYPES:
        db.add(m.VerificationDocument(business_id=b.id, doc_type=t, original_filename=f"{t}.pdf", storage_key=t,
                                      content_type="application/pdf", size_bytes=1, sha256=f"{t}-v1", status="uploaded"))
    db.commit()
    flags: list = [{"indicator": "cnic_mismatch_with_profile", "severity": "high"}]
    monkeypatch.setattr(service, "_process_document", lambda _db, doc, _p: engine.DocOutcome(
        doc_type=doc.doc_type, readable=True, fields=CLEAN, similarities={"name": 1.0}, rules={"name": True}))
    monkeypatch.setattr(engine, "fraud_indicators", lambda *a, **k: list(flags))

    def run():
        service.process_verification(db, b.id)
        db.refresh(b)
        return b.badge

    def decide(decision):
        r = client.post(f"/api/admin/verifications/{b.id}/override", headers=as_("admin"),
                        json={"decision": decision, "reason_code": "documents_consistent" if decision == "approve" else "details_mismatch", "reason": "checked the originals"})
        assert r.status_code == 200, r.text
        db.expire_all()

    yield {"db": db, "b": b, "flags": flags, "run": run, "decide": decide, "client": client, "as_": as_}
    db.close()


def test_clean_set_is_verified(flow):
    flow["flags"].clear()
    assert flow["run"]() == "verified"


def test_flagged_set_is_held_and_visible_to_owner_and_admin(flow):
    assert flow["run"]() == "pending"
    assert flow["b"].tier != "top"
    status = flow["client"].get("/api/verification/status", headers=flow["as_"]("business")).json()
    assert status["under_review"] is True and status["badge"] == "pending"
    evidence = flow["client"].get(f"/api/admin/verifications/{flow['b'].id}", headers=flow["as_"]("admin")).json()
    assert [f["indicator"] for f in evidence["fraud_indicators"]] == ["cnic_mismatch_with_profile"]
    assert flow["run"]() == "pending"  # re-running never releases it


@pytest.mark.parametrize("decision,badge", [("approve", "verified"), ("reject", "not_verified")])
def test_admin_decision_stands_for_the_same_documents(flow, decision, badge):
    flow["run"]()
    alerts = flow["db"].query(m.FraudAlert).count()
    flow["decide"](decision)
    assert flow["run"]() == badge
    assert flow["db"].query(m.FraudAlert).count() == alerts  # no duplicate alerts for a reviewed set


def test_new_document_needs_a_new_review(flow):
    flow["run"]()
    flow["decide"]("approve")
    doc = flow["db"].query(m.VerificationDocument).filter_by(business_id=flow["b"].id, doc_type="tax").one()
    doc.sha256 = "tax-v2"
    flow["db"].commit()
    assert flow["run"]() == "pending"


def test_reupload_request_withdraws_the_approval(flow):
    flow["run"]()
    flow["decide"]("approve")
    doc = flow["db"].query(m.VerificationDocument).filter_by(business_id=flow["b"].id, doc_type="tax").one()
    r = flow["client"].post(f"/api/admin/verifications/{flow['b'].id}/documents/{doc.id}/request-reupload",
                            headers=flow["as_"]("admin"), json={"reason_code": "unreadable", "reason": "scan is cropped"})
    assert r.status_code == 200, r.text
    flow["db"].expire_all()
    assert flow["run"]() == "pending"
