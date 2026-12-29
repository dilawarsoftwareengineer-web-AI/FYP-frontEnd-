"""Active Taxpayer List import and lookup. Every number and name here is invented."""
from __future__ import annotations

import io
from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.database.session import SessionLocal
from app.trust import atl
from app.trust.models import AtlEntry, AtlSnapshot
from tests.core.conftest import business_client, make_admin

TODAY = date.today()
LIST = "NTN,Business Name\n1234567-8,Synthetic Agritech Pvt Ltd\n7654321,Other Test Co\n0000001,Zero Led Co\n"
NOTE = "Synthetic file made for the test suite"


def _load(db, text=LIST, release=TODAY):
    return atl.import_file(db, io.BytesIO(text.encode()), release, NOTE, None)


def test_a_staged_release_is_not_used_until_activated(db):
    row = _load(db)
    assert (row.status, row.row_count) == ("staged", 3)
    assert atl.lookup(db, "1234567-8")["status"] == "PROVIDER_UNAVAILABLE"
    atl.activate(db, row.id, "checked the synthetic source", None)
    hit = atl.lookup(db, "1234567", "Synthetic Agritech")
    assert (hit["status"], hit["name_comparison"], hit["source_kind"]) == ("MATCHED", "matches", "local_dataset")
    assert atl.lookup(db, "1234567", "Completely Different Traders")["status"] == "MISMATCHED"
    assert atl.lookup(db, "0000001")["status"] == "MATCHED"  # leading zeros kept
    miss = atl.lookup(db, "9999999")
    assert (miss["status"], miss["listed"]) == ("NOT_FOUND", False)
    assert atl.lookup(db, None)["status"] == "NOT_RUN"


def test_numbers_are_not_stored_and_an_identical_file_is_imported_once(db):
    first = _load(db)
    assert _load(db).id == first.id
    stored = db.scalars(select(AtlEntry.digest)).all()
    assert len(stored) == 3 and not any("1234567" in d or "7654321" in d for d in stored)


@pytest.mark.parametrize("text,code", [
    ("<html><body>Error</body></html>", "not_a_list"), ("", "unsupported_schema"),
    ("Name,City\nA,B\n", "unsupported_schema"), ("NTN,Name\n", "too_many_bad_rows"),
    ("NTN,Name\n1234567,A\nabc,B\n", "too_many_bad_rows"), ('NTN,Name\n1234567,"cut off', "unreadable_file"),
])
def test_a_bad_file_imports_nothing(db, text, code):
    with pytest.raises(atl.AtlError) as err:
        _load(db, text)
    assert err.value.code == code
    assert db.scalars(select(AtlSnapshot)).all() == [] and db.scalars(select(AtlEntry)).all() == []


def test_an_old_or_shrunken_release_needs_confirmation_and_rollback_works(db):
    good = _load(db, release=TODAY - timedelta(days=1))
    atl.activate(db, good.id, "checked the synthetic source", None)
    older = _load(db, LIST + "1111111,Older\n", TODAY - timedelta(days=30))
    small = _load(db, "NTN\n2222222\n")
    for row, code in ((older, "older_release"), (small, "much_smaller")):
        with pytest.raises(atl.AtlError) as err:
            atl.activate(db, row.id, "checked the synthetic source", None)
        assert err.value.code == code
    assert atl.active(db).id == good.id
    atl.activate(db, small.id, "checked the synthetic source", None, allow_regression=True)
    assert atl.lookup(db, "1234567")["status"] == "NOT_FOUND"
    atl.activate(db, good.id, "rolled back", None, allow_regression=True)
    assert atl.lookup(db, "1234567")["status"] == "MATCHED"
    with pytest.raises(atl.AtlError):
        atl.discard(db, good.id)


def test_a_stale_release_is_inconclusive(db):
    row = _load(db, release=TODAY - timedelta(days=settings.fbr_atl_max_age_days + 1))
    atl.activate(db, row.id, "checked the synthetic source", None)
    out = atl.lookup(db, "1234567")
    assert (out["status"], out["stale"], out["listed"]) == ("INCONCLUSIVE", True, True)


def test_only_an_administrator_can_import_and_the_case_shows_the_result(db):
    owner, profile = business_client(ntn_number="1234567-8")
    admin = make_admin()
    form = {"release_date": TODAY.isoformat(), "acquisition_note": NOTE}
    upload = {"file": ("atl.csv", LIST.encode(), "text/csv")}
    assert owner.post("/api/admin/atl/imports", data=form, files=upload).status_code == 403
    assert owner.get("/api/admin/atl").status_code == 403
    made = admin.post("/api/admin/atl/imports", data=form, files=upload)
    assert made.status_code == 201, made.text
    url = f"/api/admin/atl/{made.json()['id']}/activate"
    assert admin.post(url, json={"provenance_review": "short"}).status_code == 422
    assert admin.post(url, json={"provenance_review": "checked the synthetic source"}).status_code == 200
    seen = admin.get(f"/api/admin/official-checks/{profile['id']}").json()["atl"]
    assert (seen["status"], seen["listed"]) == ("MATCHED", True)
    listing = admin.get("/api/admin/atl").json()
    assert listing["items"][0]["status"] == "active" and listing["stale"] is False
