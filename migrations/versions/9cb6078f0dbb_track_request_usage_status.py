"""track request usage status"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9cb6078f0dbb"
down_revision: Union[str, None] = "0e3f2a65962f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "usage",
        sa.Column("status", sa.String(length=20), server_default="success", nullable=False),
    )
    op.add_column("usage", sa.Column("error_code", sa.String(length=100), nullable=True))


def downgrade() -> None:
    op.drop_column("usage", "error_code")
    op.drop_column("usage", "status")
