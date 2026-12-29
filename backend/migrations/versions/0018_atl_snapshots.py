"""FBR Active Taxpayer List snapshots. Two new tables; no existing table or row changes.

Revision ID: 0018_atl
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0018_atl"
down_revision = "0017_ts2_job"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "atl_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("release_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(8), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False, unique=True),
        sa.Column("parser_version", sa.String(32), nullable=False),
        sa.Column("acquisition_note", sa.Text(), nullable=False),
        sa.Column("row_count", sa.Integer(), nullable=False),
        sa.Column("summary", sa.JSON(), nullable=False),
        sa.Column("imported_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("activated_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("activated_at", sa.DateTime(timezone=True)),
        sa.Column("provenance_review", sa.Text()),
        sa.CheckConstraint("status IN ('staged','active','retired')", name="ck_atl_status"),
    )
    op.create_table(
        "atl_entries",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("snapshot_id", sa.Integer(), sa.ForeignKey("atl_snapshots.id", ondelete="CASCADE"), nullable=False),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.Column("name", sa.String(200)),
    )
    op.create_index("ix_atl_lookup", "atl_entries", ["snapshot_id", "digest"])


def downgrade() -> None:
    op.drop_index("ix_atl_lookup", table_name="atl_entries")
    op.drop_table("atl_entries")
    op.drop_table("atl_snapshots")
