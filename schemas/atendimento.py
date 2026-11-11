from datetime import datetime
from decimal import Decimal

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
    servico_id: int | None
    produto_id: int | None
    quantidade: int
    preco_unitario: Decimal

    model_config = ConfigDict(from_attributes = True)

class AtendimentoResponseSchema(BaseModel):
    id: int
    barbeiro_id: int
    cliente_nome: str | None
    data_criacao: datetime
    data_fechamento: datetime | None
    status: str
    forma_pagamento: str | None
    total: Decimal
    itens: list[ItemAtendimentoResponseSchema] = []

    model_config = ConfigDict(from_attributes = True)

