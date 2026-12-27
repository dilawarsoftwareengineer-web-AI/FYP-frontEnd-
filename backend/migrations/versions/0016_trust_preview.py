"""TS-2 preview: registration details, official checks, return exemptions and preview results.

Additive only; no existing table or value is changed.
"""
from __future__ import annotations

from alembic import op

from app.trust.models import OfficialCheck, RegistrationDetails, ReturnExemption, Ts2Assessment

revision = "0016_trust_preview"
down_revision = "0015_merge_heads"
branch_labels = None
depends_on = None

TABLES = (RegistrationDetails, OfficialCheck, ReturnExemption, Ts2Assessment)


def upgrade() -> None:
    for model in TABLES:
        model.__table__.create(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    for model in reversed(TABLES):
        model.__table__.drop(op.get_bind(), checkfirst=True)
