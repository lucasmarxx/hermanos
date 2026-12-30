"""fix check constraint item atendimento

Revision ID: a050042c5298
Revises: 163947000833
Create Date: 2026-12-30 13:06:37.269101

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a050042c5298'
down_revision: Union[str, Sequence[str], None] = '163947000833'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('itens_atendimento') as batch_op:
        batch_op.create_check_constraint(
            'ck_item_tipo_consistente',
            "(tipo = 'SERVICO' AND servico_id IS NOT NULL AND produto_id IS NULL) OR "
            "(tipo = 'PRODUTO' AND produto_id IS NOT NULL AND servico_id IS NULL)",
        )


def downgrade() -> None:
    with op.batch_alter_table('itens_atendimento') as batch_op:
        batch_op.drop_constraint('ck_item_tipo_consistente', type_='check')