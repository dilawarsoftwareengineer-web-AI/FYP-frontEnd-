"""Allow the ts2_reassess background job. Only the kind check changes; no row is touched.

Revision ID: 0017_ts2_job
"""
from __future__ import annotations

from alembic import op

revision = "0017_ts2_job"
down_revision = "0016_trust_preview"
branch_labels = None
depends_on = None

OLD = ("verification", "report", "tier_recalc", "analytics_refresh", "rank_all", "maintenance", "analytics_rollup")


def _check(kinds) -> None:
    with op.batch_alter_table("background_jobs") as table:
        table.drop_constraint("ck_job_kind", type_="check")
        table.create_check_constraint("ck_job_kind", "kind IN (" + ",".join(f"'{k}'" for k in kinds) + ")")


def upgrade() -> None:
    _check((*OLD, "ts2_reassess"))


def downgrade() -> None:
    op.execute("DELETE FROM background_jobs WHERE kind = 'ts2_reassess'")
    _check(OLD)
