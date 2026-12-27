"""Dual-model assessments. Additive only: one new table, no existing data is touched.

Revision ID: 0012_model_comparisons
Revises: 0011_documents
"""
import sqlalchemy as sa
from alembic import op

revision = "0012_model_comparisons"
down_revision = "0011_documents"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "model_comparisons",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("business_id", sa.Integer(), sa.ForeignKey("business_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("input_hash", sa.String(64), nullable=False),
        sa.Column("v1_version", sa.String(64)),
        sa.Column("v1_probability", sa.Float()),
        sa.Column("v2_version", sa.String(64)),
        sa.Column("v2_probability", sa.Float()),
        sa.Column("v2_status", sa.String(24), nullable=False),
        sa.Column("compatibility", sa.String(24), nullable=False),
        sa.Column("agreement", sa.String(24), nullable=False),
        sa.Column("final_status", sa.String(32), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_model_comparisons_business_id", "model_comparisons", ["business_id"])
    op.create_index("ix_model_comparisons_final_status", "model_comparisons", ["final_status"])


def downgrade() -> None:
    op.drop_table("model_comparisons")
