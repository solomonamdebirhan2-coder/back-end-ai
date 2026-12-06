"""store login source IPs as keyed fingerprints"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d9e3a6b17f42"
down_revision: Union[str, None] = "c4a8d91e2f70"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("login_attempts"):
        return

    columns = {
        column["name"] for column in sa.inspect(bind).get_columns("login_attempts")
    }
    if "ip_address" in columns and "ip_fingerprint" not in columns:
        op.alter_column(
            "login_attempts",
            "ip_address",
            new_column_name="ip_fingerprint",
            existing_type=sa.String(length=64),
            existing_nullable=False,
        )

    indexes = {
        index["name"] for index in sa.inspect(bind).get_indexes("login_attempts")
    }
    if "ix_login_attempts_ip_address" in indexes:
        op.drop_index("ix_login_attempts_ip_address", table_name="login_attempts")
    if "ix_login_attempts_ip_fingerprint" not in indexes:
        op.create_index(
            "ix_login_attempts_ip_fingerprint",
            "login_attempts",
            ["ip_fingerprint"],
        )


def downgrade() -> None:
    op.drop_index("ix_login_attempts_ip_fingerprint", table_name="login_attempts")
    op.alter_column(
        "login_attempts",
        "ip_fingerprint",
        new_column_name="ip_address",
        existing_type=sa.String(length=64),
        existing_nullable=False,
    )
    op.create_index(
        "ix_login_attempts_ip_address",
        "login_attempts",
        ["ip_address"],
    )
