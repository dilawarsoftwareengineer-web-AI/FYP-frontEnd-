"""Business verification: check records, warning lists, decisions, appeals, and encrypted CNIC numbers.

Adds tables. The only existing data rewritten is the CNIC (business_profiles.owner_cnic and the copies in
profile history). Plain copies are kept in ``cnic_plaintext_backup`` until an operator has checked the
result and run ``python -m scripts.drop_cnic_backup``.

Revision ID: 0014_business_verification
Revises: 0011_documents
"""
import json

import sqlalchemy as sa
from alembic import op

from app.verification import crypto

revision = "0014_business_verification"
down_revision = "0011_documents"
branch_labels = None
depends_on = None


def _fk(target: str, ondelete: str = "CASCADE"):
    return sa.ForeignKey(target, ondelete=ondelete)


def _when(name: str, nullable: bool = False):
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


def _business(**kw):
    return sa.Column("business_id", sa.Integer(), _fk("business_profiles.id"), nullable=False, **kw)


def _id():
    return sa.Column("id", sa.Integer(), primary_key=True)


def _user(name: str):
    return sa.Column(name, sa.Integer(), _fk("users.id", "SET NULL"))


def _create_tables() -> None:
    op.create_table(
        "verification_checks", _id(), _business(), sa.Column("code", sa.String(32), nullable=False),
        sa.Column("result", sa.String(16), nullable=False), sa.Column("source", sa.String(300), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False), sa.Column("subject_key", sa.String(64), nullable=False),
        _user("performed_by"), _when("performed_at"), _user("overridden_by"), sa.Column("override_reason", sa.Text()),
        _when("overridden_at", True), _when("superseded_at", True),
        sa.CheckConstraint("result IN ('pass','flag','not_checked','not_applicable')", name="ck_vc_result"))
    op.create_index("ix_verification_checks_business_id", "verification_checks", ["business_id"])
    op.create_index("ix_vc_current", "verification_checks", ["business_id", "superseded_at"])
    op.create_table(
        "warning_entries", _id(), sa.Column("entity_name", sa.String(300), nullable=False),
        sa.Column("name_key", sa.String(300), nullable=False), sa.Column("list_type", sa.String(100), nullable=False),
        sa.Column("source_url", sa.String(500), nullable=False), sa.Column("list_date", sa.Date(), nullable=False),
        _user("imported_by"), _when("imported_at"),
        sa.UniqueConstraint("name_key", "list_type", "list_date", name="uq_warning_entry"))
    op.create_index("ix_warning_entries_name_key", "warning_entries", ["name_key"])
    op.create_table("verification_declarations",
                    sa.Column("business_id", sa.Integer(), _fk("business_profiles.id"), primary_key=True),
                    sa.Column("former_names", sa.JSON(), nullable=False), sa.Column("directors", sa.JSON(), nullable=False))
    op.create_table("identifier_digests", _id(), _business(), sa.Column("kind", sa.String(16), nullable=False),
                    sa.Column("digest", sa.String(64), nullable=False),
                    sa.UniqueConstraint("business_id", "kind", "digest", name="uq_identifier"))
    op.create_index("ix_identifier_digests_business_id", "identifier_digests", ["business_id"])
    op.create_index("ix_identifier_lookup", "identifier_digests", ["kind", "digest"])
    op.create_table(
        "field_corrections", _id(), sa.Column("document_id", sa.Integer(), _fk("verification_documents.id"), nullable=False),
        _business(), sa.Column("field", sa.String(32), nullable=False), sa.Column("original", sa.String(300)),
        sa.Column("corrected", sa.String(300), nullable=False), _user("corrected_by"), _when("created_at"))
    op.create_index("ix_field_corrections_document_id", "field_corrections", ["document_id"])
    op.create_index("ix_field_corrections_business_id", "field_corrections", ["business_id"])
    op.create_table(
        "verification_decisions", _id(), _business(),
        sa.Column("document_id", sa.Integer(), _fk("verification_documents.id", "SET NULL")),
        sa.Column("decision", sa.String(24), nullable=False), sa.Column("reason_code", sa.String(40), nullable=False),
        sa.Column("note", sa.Text(), nullable=False), sa.Column("internal_note", sa.Text()),
        sa.Column("outcome", sa.String(24), nullable=False), _user("actor_id"), _when("created_at"))
    op.create_index("ix_verification_decisions_business_id", "verification_decisions", ["business_id"])
    op.create_table(
        "verification_appeals", sa.Column("business_id", sa.Integer(), _fk("business_profiles.id"), primary_key=True),
        sa.Column("statement", sa.Text(), nullable=False), sa.Column("status", sa.String(16), nullable=False),
        sa.Column("response", sa.Text()), _when("created_at"), _user("decided_by"), _when("decided_at", True))


def _convert_cnics(convert) -> None:
    db = op.get_bind()
    for row in db.execute(sa.text("SELECT id, owner_cnic FROM business_profiles")).fetchall():
        db.execute(sa.text("UPDATE business_profiles SET owner_cnic = :v WHERE id = :i"), {"v": convert(row[1]), "i": row[0]})
    versions = sa.table("business_profile_versions", sa.column("id", sa.Integer), sa.column("snapshot", sa.JSON))
    for row in db.execute(sa.select(versions.c.id, versions.c.snapshot)).fetchall():
        snapshot = row[1] if isinstance(row[1], dict) else json.loads(row[1] or "{}")
        if snapshot.get("owner_cnic"):
            snapshot["owner_cnic"] = convert(snapshot["owner_cnic"])
            db.execute(versions.update().where(versions.c.id == row[0]).values(snapshot=snapshot))


def upgrade() -> None:
    _create_tables()
    db = op.get_bind()
    op.create_table("cnic_plaintext_backup",
                    sa.Column("business_id", sa.Integer(), _fk("business_profiles.id"), primary_key=True),
                    sa.Column("owner_cnic", sa.String(15), nullable=False))
    db.execute(sa.text("INSERT INTO cnic_plaintext_backup (business_id, owner_cnic) "
                       "SELECT id, owner_cnic FROM business_profiles"))
    with op.batch_alter_table("business_profiles") as batch:
        batch.alter_column("owner_cnic", existing_type=sa.String(15), type_=sa.String(128), existing_nullable=False)
    _convert_cnics(crypto.encrypt)
    for business_id, stored, plain in db.execute(sa.text(
            "SELECT p.id, p.owner_cnic, b.owner_cnic FROM business_profiles p "
            "JOIN cnic_plaintext_backup b ON b.business_id = p.id")).fetchall():
        if crypto.decrypt(stored) != plain:
            raise RuntimeError(f"CNIC of business {business_id} did not survive encryption; nothing was committed")
    digests = sa.table("identifier_digests", sa.column("business_id", sa.Integer), sa.column("kind", sa.String),
                       sa.column("digest", sa.String))
    for business_id, cnic, ntn in db.execute(sa.text("SELECT id, owner_cnic, ntn_number FROM business_profiles")).fetchall():
        for kind, value in (("cnic", crypto.decrypt(cnic)), ("ntn", ntn)):
            if value:
                db.execute(digests.insert().values(business_id=business_id, kind=kind, digest=crypto.digest(kind, value)))


def downgrade() -> None:
    _convert_cnics(crypto.decrypt)
    with op.batch_alter_table("business_profiles") as batch:
        batch.alter_column("owner_cnic", existing_type=sa.String(128), type_=sa.String(15), existing_nullable=False)
    for table in ("cnic_plaintext_backup", "verification_appeals", "verification_decisions", "field_corrections",
                  "identifier_digests", "verification_declarations", "warning_entries", "verification_checks"):
        op.drop_table(table)
