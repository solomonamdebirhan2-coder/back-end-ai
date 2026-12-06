"""add provider-reported token usage"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a6d49c2f3b10"
down_revision: Union[str, None] = "9cb6078f0dbb"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("usage", sa.Column("input_tokens", sa.Integer(), nullable=True))
    op.add_column("usage", sa.Column("output_tokens", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("usage", "output_tokens")
    op.drop_column("usage", "input_tokens")
