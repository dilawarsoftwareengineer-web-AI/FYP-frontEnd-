"""What an administrator, an investor and a business may see and do around verification."""
from __future__ import annotations

from sqlalchemy import select

from app.database.models import AuditLog, Notification, User
from app.verification import redact
from tests.core.conftest import *  # noqa: F401,F403
from tests.core.conftest import BUSINESS, _fresh_db, business_client, db, make_admin, register  # noqa: F401
from tests.core.test_documents import NTN, TEXT, biz, fake_ocr  # noqa: F401


def test_upload_alerts_each_admin_once_and_queues_even_a_verified_business(biz, db):
    admin = make_admin()
    _, profile, upload, run = biz
    for t in ("registration", "tax", "cnic"):
        upload(t)
    assert run()["badge"] == "verified"
    upload("bank", text="Example Bank Limited\nDate 01-11-2026")  # no account title: a person has to look
    s = run()
    alerts = db.scalars(select(Notification).join(User, User.id == Notification.user_id).where(User.role == "admin")).all()
    assert len(alerts) == 4 and alerts[-1].link == f"/dashboard/admin/verification?business={profile['id']}"
    assert not any("35202" in (a.body or "") for a in alerts)
    assert s["badge"] == "verified"
    assert admin.get("/api/admin/verifications?badge=pending").json()["total"] == 0
    waiting = admin.get("/api/admin/verifications?badge=awaiting").json()
    assert waiting["total"] == 1 and waiting["items"][0]["documents_awaiting"] == 1


def test_owner_sees_stages_comparison_and_score_breakdown(biz):
    _, _, upload, run = biz
    for t in ("registration", "tax", "cnic"):
        upload(t)
    s = run()
    items = {i["doc_type"]: i["document"] for sec in s["sections"] for i in sec["items"] if i["document"]}
    assert items["cnic"]["stage"] == "completed" and items["cnic"]["review_state"] == "matched_automatically"
    assert {r["result"] for r in items["registration"]["comparison"]} == {"match"}
    assert "35202-1234567" not in str(items["cnic"]["comparison"])
    a = s["assessment"]
    assert a["score"] == s["trust_score"] == round(sum(f["points"] for f in a["factors"]))
    assert s["score_history"][0]["source"] == "computed"


def test_missing_profile_detail_is_the_owners_action_not_the_admins(biz):
    client, _, upload, run = biz
    client.put("/api/verification/details", json={"ntn_number": None})
    upload("tax")
    s = run()
    tax = next(i["document"] for sec in s["sections"] for i in sec["items"] if i["doc_type"] == "tax")
    assert (tax["review_state"], tax["waiting_on"]) == ("action_required", "owner")


def test_admin_cannot_decide_a_replaced_or_already_decided_document(biz):
    admin = make_admin()
    _, profile, upload, run = biz
    old = upload("registration")
    run()
    key = admin.get(f"/api/admin/verifications/{profile['id']}").json()["document_set"]
    new = upload("registration", text=TEXT["registration"] + "\nReissued")
    run()
    body = {"decision": "approve", "reason_code": "documents_consistent", "reason": "Checked"}
    assert admin.post(f"/api/admin/documents/{old}/review", json=body).json()["error"]["code"] == "stale_document"
    assert admin.post(f"/api/admin/documents/{new}/review", json=body).status_code == 200
    assert admin.post(f"/api/admin/documents/{new}/review", json=body).json()["error"]["code"] == "already_decided"
    r = admin.post(f"/api/admin/verifications/{profile['id']}/override",
                   json={**body, "document_set": key})
    assert r.status_code == 409 and r.json()["error"]["code"] == "stale_document"
    assert admin.post(f"/api/admin/documents/{new}/review", json={**body, "reason": "   "}).status_code == 422


def test_cnic_is_masked_for_admin_and_absent_for_investor_and_other_business():
    owner, profile = business_client()
    url = f"/api/businesses/{profile['id']}"
    assert owner.get(url).json()["owner_cnic"] == BUSINESS["owner_cnic"]
    admin = make_admin()
    assert BUSINESS["owner_cnic"] not in admin.get(url).text
    investor = register("inv@example.com", "investor")
    assert "owner_cnic" not in investor.get(url).json() and "owner_name" not in investor.get(url).json()
    other = register("other@example.com", "business")
    assert other.get(url).status_code == 403


def test_version_history_is_read_only_masked_and_admin_only(db):
    owner, profile = business_client()
    url = f"/api/admin/businesses/{profile['id']}/versions"
    assert owner.get(url).status_code == 403
    r = make_admin().get(url)
    assert r.status_code == 200 and r.json()["items"] and BUSINESS["owner_cnic"] not in r.text
    assert db.scalar(select(AuditLog).where(AuditLog.action == "admin.versions_viewed"))


def test_admin_cannot_suspend_an_administrator(db):
    admin = make_admin()
    make_admin("second@example.com")
    other = db.scalar(select(User.id).where(User.email == "second@example.com"))
    assert admin.patch(f"/api/admin/users/{other}", json={"is_active": False, "reason": "Synthetic test reason"}).status_code == 403


def test_admin_has_no_access_to_private_conversations():
    admin = make_admin()
    assert admin.get("/api/conversations").status_code == 403
    assert admin.get("/api/conversations/1/messages").status_code in (403, 404)


def test_redaction_blacks_long_numbers_and_leaves_short_ones():
    words = ["CNIC:", "35202-", "1234567-1", "NTN:", "1234567-8"]
    data = {"text": words, "block_num": [1] * 5, "par_num": [1] * 5, "line_num": [1, 1, 1, 2, 2],
            "left": list(range(5)), "top": [0] * 5, "width": [1] * 5, "height": [1] * 5}
    assert [b[0] for b in redact._boxes(data)] == [1, 2]
    assert redact.mask_numbers("cnic 35202-1234567-1.png") == "cnic ******5671.png"
    assert redact.mask_numbers("tax-2026.pdf") == "tax-2026.pdf"


def test_recovery_dry_run_writes_nothing_and_applying_twice_changes_nothing(biz, db):
    from datetime import datetime, timedelta, timezone

    from app.database.models import VerificationDocument
    from app.jobs.models import BackgroundJob
    from scripts.recover_verification import recover

    make_admin()
    _, profile, upload, _ = biz
    upload("registration")
    # The stuck state: the file was stored, but no job survived and no administrator was told.
    db.query(BackgroundJob).delete()
    db.query(Notification).delete()
    for d in db.scalars(select(VerificationDocument)).all():
        d.status, d.uploaded_at = "uploaded", datetime.now(timezone.utc) - timedelta(hours=2)
    db.commit()

    def counts():
        db.expire_all()
        return db.query(BackgroundJob).count(), db.query(Notification).count()

    before = counts()
    first, second = recover(db), recover(db)
    assert first == second and (first["documents"], first["items"][0]["alerts_to_send"]) == (1, 1)
    assert counts() == before == (0, 0)
    applied = recover(db, apply=True)
    assert applied["businesses"] == 1 and counts() == (1, 1)
    assert recover(db, apply=True)["businesses"] == 0 and counts() == (1, 1)
    assert db.scalars(select(VerificationDocument.review_status)).all() == [None]


def test_file_replaced_while_being_read_is_not_overwritten_by_the_old_result(biz, db, monkeypatch):
    from app.database.models import TrustScoreRecord
    from app.verification import service

    _, profile, upload, run = biz
    for t in ("registration", "tax", "cnic"):
        upload(t)
    original, replaced = service.profile_dict, []

    def replace_midway(business):
        # Runs after the job has picked its files and before it stores anything.
        if not replaced:
            replaced.append(None)
            replaced[0] = upload("cnic", text="Name: Somebody Else\nIdentity Number: 11111-1111111-1")
        return original(business)

    monkeypatch.setattr(service, "profile_dict", replace_midway)
    out = service.process_verification(db, profile["id"])
    assert out["superseded"] is True
    assert db.query(TrustScoreRecord).count() == 0
    s = run()  # the replacement's own run
    assert s["badge"] != "verified"
    current = next(i["document"] for sec in s["sections"] for i in sec["items"] if i["doc_type"] == "cnic")
    assert current["document_id"] == replaced[0]
