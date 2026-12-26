"""ranking score on business profiles

Revision ID: 0007_ranking
Revises: 0006_e2e_chat
Create Date: 2026-12-27 00:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0007_ranking'
down_revision = '0006_e2e_chat'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('business_profiles') as batch:
        batch.add_column(sa.Column('tier_score', sa.Float(), nullable=True))
        batch.create_index('ix_business_profiles_tier_score', ['tier_score'])


def downgrade():
    with op.batch_alter_table('business_profiles') as batch:
        batch.drop_index('ix_business_profiles_tier_score')
        batch.drop_column('tier_score')
