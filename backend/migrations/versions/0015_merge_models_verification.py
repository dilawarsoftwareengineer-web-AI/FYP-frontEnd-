"""Join the model-assessment and business-verification migration branches. No schema change.

Revision ID: 0015_merge_heads
"""
revision = "0015_merge_heads"
down_revision = ("0013_v3_assessments", "0014_business_verification")
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
