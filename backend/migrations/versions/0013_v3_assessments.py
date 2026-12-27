"""V3 experimental assessments. Additive only: one new table, no existing data is touched.

Revision ID: 0013_v3_assessments
Revises: 0012_model_comparisons
"""
import sqlalchemy as sa
from alembic import op

revision = "0013_v3_assessments"
down_revision = "0012_model_comparisons"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "v3_assessments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("business_id", sa.Integer(), sa.ForeignKey("business_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("input_hash", sa.String(64), nullable=False),
        sa.Column("category", sa.String(40), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_v3_assessments_business_id", "v3_assessments", ["business_id"])


def downgrade() -> None:
    op.drop_table("v3_assessments")
