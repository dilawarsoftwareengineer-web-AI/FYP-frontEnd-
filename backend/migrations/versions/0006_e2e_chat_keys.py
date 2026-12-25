"""end-to-end chat: user keys and per-message public keys

Revision ID: 0006_e2e_chat
Revises: 0005_engagement
Create Date: 2026-12-26 00:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0006_e2e_chat'
down_revision = '0005_engagement'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('chat_keys',
                    sa.Column('user_id', sa.Integer(), nullable=False),
                    sa.Column('public_key', sa.String(length=200), nullable=False),
                    sa.Column('wrapped_key', sa.String(length=400), nullable=False),
                    sa.Column('wrap_iv', sa.String(length=24), nullable=False),
                    sa.Column('salt', sa.String(length=64), nullable=False),
                    sa.Column('iterations', sa.Integer(), nullable=False),
                    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
                    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
                    sa.PrimaryKeyConstraint('user_id'))
    with op.batch_alter_table('messages') as batch:
        batch.add_column(sa.Column('sender_key', sa.String(length=200), nullable=True))
        batch.add_column(sa.Column('recipient_key', sa.String(length=200), nullable=True))


def downgrade():
    with op.batch_alter_table('messages') as batch:
        batch.drop_column('recipient_key')
        batch.drop_column('sender_key')
    op.drop_table('chat_keys')
