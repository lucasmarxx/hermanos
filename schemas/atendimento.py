from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict


class AbrirAtendimentoSchema(BaseModel):
    # cliente_nome: Optional[str] = None   #### Nome não é necessário, serve para edição posterior
    servico_ids: list[int]
    barbeiro_id: int | None = None ### só admin usa; barbeiro usa o do token

class AdicionarProdutoSchema(BaseModel):
    produto_id: int
    quantidade: int = 1

class FinalizarAtendimentoSchema(BaseModel):
    forma_pagamento: str          # DNIHEIRO | PIX | DEBITO | CREDITO

class ItemAtendimentoResponseSchema(BaseModel):
    id: int
    tipo: str
    servico_id: Optional[int]
    produto_id: Optional[int]
    quantidade: int
    preco_unitario: Decimal
    nome: Optional[str] = None   # ← NOVO: nome do serviço ou do produto

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm_with_nome(cls, item):
        """Helper para preencher o nome a partir do relacionamento."""
        nome = None
        if item.tipo == "SERVICO" and item.servico:
            nome = item.servico.nome
        elif item.tipo == "PRODUTO" and item.produto:
            nome = item.produto.nome

        return cls(
            id=item.id,
            tipo=item.tipo,
            servico_id=item.servico_id,
            produto_id=item.produto_id,
            quantidade=item.quantidade,
            preco_unitario=item.preco_unitario,
            nome=nome,
        )
