"""Six-section document submission: new categories, per-document review and history.

Additive only: existing rows are kept and get NULL in the new columns.

Revision ID: 0011_documents
Revises: 0010_predictions
"""
import sqlalchemy as sa
from alembic import op

revision = "0011_documents"
down_revision = "0010_predictions"
branch_labels = None
depends_on = None

OLD = "doc_type IN ('registration','tax','cnic')"
NEW = "doc_type IN ('registration','tax','cnic','income_tax','bank','address','activity','cnic_back')"


def upgrade() -> None:
    with op.batch_alter_table("verification_documents") as b:
        b.drop_constraint("ck_vd_type", type_="check")
        b.create_check_constraint("ck_vd_type", NEW)
        b.add_column(sa.Column("review_status", sa.String(24)))
        b.add_column(sa.Column("review_reason", sa.Text()))
        b.add_column(sa.Column("reviewed_by", sa.Integer()))
        b.add_column(sa.Column("reviewed_at", sa.DateTime(timezone=True)))
        b.add_column(sa.Column("removed_at", sa.DateTime(timezone=True)))
        b.create_foreign_key("fk_vd_reviewer", "users", ["reviewed_by"], ["id"], ondelete="SET NULL")
    with op.batch_alter_table("verification_results") as b:
        b.add_column(sa.Column("extracted", sa.JSON()))
        b.add_column(sa.Column("findings", sa.JSON()))
    with op.batch_alter_table("business_profiles") as b:
        b.add_column(sa.Column("ntn_number", sa.String(16)))
        b.add_column(sa.Column("business_address", sa.String(300)))
        b.add_column(sa.Column("income_tax_exception", sa.Text()))
    op.create_table(
        "document_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("verification_documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("business_id", sa.Integer(), sa.ForeignKey("business_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("reason", sa.Text()),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_document_events_business_id", "document_events", ["business_id"])
    op.create_index("ix_document_events_document_id", "document_events", ["document_id"])


def downgrade() -> None:
    op.drop_table("document_events")
    with op.batch_alter_table("business_profiles") as b:
        for c in ("ntn_number", "business_address", "income_tax_exception"):
            b.drop_column(c)
    with op.batch_alter_table("verification_results") as b:
        b.drop_column("extracted")
        b.drop_column("findings")
    op.execute("DELETE FROM verification_documents WHERE doc_type NOT IN ('registration','tax','cnic')")
    with op.batch_alter_table("verification_documents") as b:
        b.drop_constraint("fk_vd_reviewer", type_="foreignkey")
        b.drop_constraint("ck_vd_type", type_="check")
        b.create_check_constraint("ck_vd_type", OLD)
        for c in ("review_status", "review_reason", "reviewed_by", "reviewed_at", "removed_at"):
            b.drop_column(c)
