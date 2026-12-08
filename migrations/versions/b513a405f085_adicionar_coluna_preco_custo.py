"""adicionar coluna preco_custo

Revision ID: b513a405f085
Revises: df31014f4581
Create Date: 2026-12-07 21:56:02.058531

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b513a405f085'
down_revision: Union[str, Sequence[str], None] = 'df31014f4581'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Adiciona a coluna apenas se ela não existir (seguro para rodar)
    op.add_column('produtos', sa.Column('preco_custo', sa.Numeric(precision=10, scale=2), nullable=True))

def downgrade() -> None:
    # Remove a coluna se precisar voltar atrás
    op.drop_column('produtos', 'preco_custo')