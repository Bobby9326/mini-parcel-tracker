"""create parcels table

Revision ID: 0001
Revises:
"""
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "parcels",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("tracking_number", sa.String(64), nullable=False),
        sa.Column("sender_name", sa.String(255), nullable=False),
        sa.Column("receiver_name", sa.String(255), nullable=False),
        sa.Column("destination", sa.String(500), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tracking_number", name="uq_parcels_tracking_number"),
        sa.CheckConstraint(
            "status IN ('PENDING', 'PACKED', 'SHIPPED', 'DELIVERED', 'CANCELLED')",
            name="ck_parcels_status",
        ),
    )
    op.create_index("ix_parcels_status", "parcels", ["status"])


def downgrade() -> None:
    op.drop_index("ix_parcels_status", table_name="parcels")
    op.drop_table("parcels")
