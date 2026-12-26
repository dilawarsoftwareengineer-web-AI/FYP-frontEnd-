"""prediction history: inputs, explanation and de-duplication key

Revision ID: 0010_predictions
Revises: 0009_assistant
Create Date: 2026-12-27 00:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0010_predictions'
down_revision = '0009_assistant'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('predictions') as batch:
        batch.add_column(sa.Column('input_hash', sa.String(length=64), nullable=True))
        batch.add_column(sa.Column('features', sa.JSON(), nullable=True))
        batch.add_column(sa.Column('contributions', sa.JSON(), nullable=True))


def downgrade():
    with op.batch_alter_table('predictions') as batch:
        batch.drop_column('contributions')
        batch.drop_column('features')
        batch.drop_column('input_hash')
