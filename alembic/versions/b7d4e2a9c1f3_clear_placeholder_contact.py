"""clear the 03xxxxxxxx placeholder phone number

New companies used to get "03xxxxxxxx" as their first phone number. It looked like a real
number in Settings but was never printed on bills. Replace it with an empty slot.

Revision ID: b7d4e2a9c1f3
Revises: a3c91e5d7f20
Create Date: 2026-12-27 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = 'b7d4e2a9c1f3'
down_revision: Union[str, None] = 'a3c91e5d7f20'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""UPDATE company SET contacts = replace(contacts, '"03xxxxxxxx"', '""')""")


def downgrade() -> None:
    pass  # the placeholder carried no information
