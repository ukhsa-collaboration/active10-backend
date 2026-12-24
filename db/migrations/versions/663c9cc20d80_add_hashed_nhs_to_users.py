"""add hashed_nhs to users

Revision ID: 663c9cc20d80
Revises: 61e6095572bf
Create Date: 2026-12-07 10:16:59.655545

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '663c9cc20d80'  # pragma: allowlist secret
down_revision: Union[str, None] = '61e6095572bf'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('hashed_nhs', sa.String(length=64), nullable=True))
    with op.get_context().autocommit_block():
        op.create_index(
            op.f('ix_users_hashed_nhs'),
            'users',
            ['hashed_nhs'],
            unique=False,
            postgresql_concurrently=True,
        )


def downgrade() -> None:
    with op.get_context().autocommit_block():
        op.drop_index(
            op.f('ix_users_hashed_nhs'), table_name='users', postgresql_concurrently=True
        )
    op.drop_column('users', 'hashed_nhs')
