"""assistant conversations

Revision ID: 0009_assistant
Revises: 0008_jobs
Create Date: 2026-12-27 00:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0009_assistant'
down_revision = '0008_jobs'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('assistant_conversations',
                    sa.Column('id', sa.Integer(), nullable=False),
                    sa.Column('user_id', sa.Integer(), nullable=False),
                    sa.Column('title', sa.String(length=120), nullable=False),
                    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
                    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
                    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
                    sa.PrimaryKeyConstraint('id'))
    op.create_index('ix_assistant_conversations_user_id', 'assistant_conversations', ['user_id'])
    op.create_table('assistant_messages',
                    sa.Column('id', sa.Integer(), nullable=False),
                    sa.Column('conversation_id', sa.Integer(), nullable=False),
                    sa.Column('role', sa.String(length=16), nullable=False),
                    sa.Column('status', sa.String(length=16), nullable=False),
                    sa.Column('ciphertext', sa.LargeBinary(), nullable=False),
                    sa.Column('nonce', sa.LargeBinary(), nullable=False),
                    sa.Column('source', sa.String(length=16), nullable=True),
                    sa.Column('notice', sa.String(length=300), nullable=True),
                    sa.Column('data_used', sa.JSON(), nullable=False),
                    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
                    sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
                    sa.CheckConstraint("role IN ('user','assistant')", name='ck_am_role'),
                    sa.CheckConstraint("status IN ('pending','complete','failed')", name='ck_am_status'),
                    sa.ForeignKeyConstraint(['conversation_id'], ['assistant_conversations.id'], ondelete='CASCADE'),
                    sa.PrimaryKeyConstraint('id'))
    op.create_index('ix_assistant_messages_conversation_id', 'assistant_messages', ['conversation_id'])


def downgrade():
    op.drop_table('assistant_messages')
    op.drop_table('assistant_conversations')
