"""criar tabela despesas

Revision ID: 163947000833
Revises: b513a405f085
Create Date: 2026-12-10 18:30:47.732063

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '163947000833'
down_revision: Union[str, Sequence[str], None] = 'b513a405f085'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('despesas',
        sa.Column('id', sa.INTEGER(), nullable=False),
        sa.Column('descricao', sa.VARCHAR(), nullable=False),
        sa.Column('categoria', sa.VARCHAR(), nullable=False),
        sa.Column('valor', sa.NUMERIC(precision=10, scale=2), nullable=False),
        sa.Column('data_despesa', sa.DATETIME(), nullable=False),
        sa.Column('usuario_id', sa.INTEGER(), nullable=True),
        sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

def downgrade() -> None:
    op.drop_table('despesas')