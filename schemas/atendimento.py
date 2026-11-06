from pydantic import BaseModel
from decimal import Decimal
from typing import Optional, List
from datetime import datetime

class AbrirAtendimentoSchema(BaseModel):
    # cliente_nome: Optional[str] = None   #### Nome não é necessário, serve para edição posterior
    servico_ids: List[int]
    barbeiro_id: Optional[int] = None ### só admin usa; barbeiro usa o do token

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

    class Config:
        from_attributes = True

class AtendimentoResponseSchema(BaseModel):
    id: int
    barbeiro_id: int
    cliente_nome: Optional[str]
    data_criacao: datetime
    data_fechamento: Optional[datetime]
    status: str
    forma_pagamento: Optional[str]
    total: Decimal
    itens: List[ItemAtendimentoResponseSchema] = []

    class Config:
        from_attributes = True

