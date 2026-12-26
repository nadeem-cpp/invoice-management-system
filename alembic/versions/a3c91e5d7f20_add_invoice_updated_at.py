"""add invoice.updated_at (used by the Excel backup)

Revision ID: a3c91e5d7f20
Revises: 62b78541b5a9
Create Date: 2026-12-26 23:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a3c91e5d7f20'
down_revision: Union[str, None] = '62b78541b5a9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('invoice', schema=None) as batch_op:
        batch_op.add_column(sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True))
        batch_op.create_index(batch_op.f('ix_invoice_updated_at'), ['updated_at'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('invoice', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_invoice_updated_at'))
        batch_op.drop_column('updated_at')
