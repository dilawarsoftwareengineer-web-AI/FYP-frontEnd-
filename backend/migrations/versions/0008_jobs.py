"""new job kinds, worker heartbeats and daily platform snapshots

Revision ID: 0008_jobs
Revises: 0007_ranking
Create Date: 2026-12-27 00:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0008_jobs'
down_revision = '0007_ranking'
branch_labels = None
depends_on = None

OLD = ("verification", "report")
NEW = OLD + ("tier_recalc", "analytics_refresh", "rank_all", "maintenance", "analytics_rollup")


def _check(values):
    return "kind IN (" + ",".join(f"'{v}'" for v in values) + ")"


def upgrade():
    with op.batch_alter_table('background_jobs') as batch:
        batch.drop_constraint('ck_job_kind', type_='check')
        batch.create_check_constraint('ck_job_kind', _check(NEW))
    op.create_table('worker_heartbeats',
                    sa.Column('worker_id', sa.String(length=120), nullable=False),
                    sa.Column('mode', sa.String(length=16), nullable=False),
                    sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
                    sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=False),
                    sa.Column('processed', sa.Integer(), nullable=False),
                    sa.PrimaryKeyConstraint('worker_id'))
    op.create_table('platform_snapshots',
                    sa.Column('day', sa.String(length=10), nullable=False),
                    sa.Column('metrics', sa.JSON(), nullable=False),
                    sa.Column('computed_at', sa.DateTime(timezone=True), nullable=False),
                    sa.PrimaryKeyConstraint('day'))


def downgrade():
    op.drop_table('platform_snapshots')
    op.drop_table('worker_heartbeats')
    op.execute("DELETE FROM background_jobs WHERE kind NOT IN ('verification', 'report')")
    with op.batch_alter_table('background_jobs') as batch:
        batch.drop_constraint('ck_job_kind', type_='check')
        batch.create_check_constraint('ck_job_kind', _check(OLD))
