"""väljakud, liikmed ja broneeringud

Revision ID: 0001
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "courts",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column("hourly_price_cents", sa.Integer, nullable=False),
        sa.CheckConstraint("hourly_price_cents >= 0", name="ck_courts_price_not_negative"),
    )
    op.create_table(
        "members",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("name", sa.String(100), nullable=False),
    )
    op.create_table(
        "bookings",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("court_id", sa.Integer, sa.ForeignKey("courts.id"), nullable=False),
        sa.Column("member_id", sa.Integer, sa.ForeignKey("members.id"), nullable=False),
        sa.Column("start", sa.DateTime, nullable=False),
        sa.Column("end", sa.DateTime, nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("price_cents", sa.Integer, nullable=False),
        sa.CheckConstraint('"end" > start', name="ck_bookings_end_after_start"),
    )
    op.create_index("ix_bookings_court_id", "bookings", ["court_id"])
    op.create_index("ix_bookings_member_id", "bookings", ["member_id"])


def downgrade() -> None:
    op.drop_index("ix_bookings_member_id", "bookings")
    op.drop_index("ix_bookings_court_id", "bookings")
    op.drop_table("bookings")
    op.drop_table("members")
    op.drop_table("courts")
