from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Literal

from pydantic import BaseModel, ConfigDict, Field


class AbrirAtendimentoSchema(BaseModel):
    cliente_nome: Optional[str] = None   #### Nome não é necessário, serve para edição posterior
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
    servico_id: Optional[int] = None
    produto_id: Optional[int] = None
    quantidade: int
    preco_unitario: Decimal
    nome: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class AtendimentoResponseSchema(BaseModel):
    id: int
    barbeiro_id: int
    cliente_nome: Optional[str] = None
    data_criacao: datetime
    data_fechamento: Optional[datetime] = None
    status: str
    forma_pagamento: Optional[str] = None
    total: Decimal
    observacao: Optional[str] = None
    itens: list[ItemAtendimentoResponseSchema] = []

    model_config = ConfigDict(from_attributes=True)

class VendaAvulsaSchema(BaseModel):
    valor: Decimal
    forma_pagamento: Literal['DINHEIRO', 'PIX', 'DEBITO', 'CREDITO']
    observacao: Optional[str] = None

class RetroativoSchema(BaseModel):
    data_hora: str # Formato YYYY-MM-DD HH:MM
    servico_id: int
    valor: Decimal
    forma_pagamento: str
    observacao: str # OBRIGATÓRIO

class ItemRetroSchema(BaseModel):
    tipo: str # 'SERVICO' ou 'PRODUTO'
    item_id: int
    quantidade: int = 1

class RetroativoCompostoSchema(BaseModel):
    data_hora: str
    forma_pagamento: str
    observacao: str
    itens: list[ItemRetroSchema]

class AdminLancamentoSchema(BaseModel):
    barbeiro_id: int
    data_hora: str # Formato DD/MM/YYYY HH:MM
    forma_pagamento: str
    observacao: Optional[str] = 'Lançamento manual via painel'
    itens: List[ItemRetroSchema] # Reutiliza o schema de itens do retroativo

class AdicionarServicoSchema(BaseModel):
    servico_id: int
    quantidade: int = Field(default=1, gt=0)

from datetime import datetime

class EditarHorarioSchema(BaseModel):
    data_fechamento: datetime | None = None
    data_criacao: datetime | None = None