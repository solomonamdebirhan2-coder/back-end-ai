"""add database-backed login throttling"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c4a8d91e2f70"
down_revision: Union[str, None] = "b2d81e4c6a30"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "login_attempts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("email_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("ip_address", sa.String(length=64), nullable=False),
        sa.Column(
            "succeeded", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_login_attempts_email_fingerprint",
        "login_attempts",
        ["email_fingerprint"],
    )
    op.create_index(
        "ix_login_attempts_ip_address",
        "login_attempts",
        ["ip_address"],
    )


def downgrade() -> None:
    op.drop_index("ix_login_attempts_ip_address", table_name="login_attempts")
    op.drop_index("ix_login_attempts_email_fingerprint", table_name="login_attempts")
    op.drop_table("login_attempts")
