"""add optional estimated request cost"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b2d81e4c6a30"
down_revision: Union[str, None] = "a6d49c2f3b10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "usage",
        sa.Column("cost_usd", sa.Numeric(14, 8), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("usage", "cost_usd")
