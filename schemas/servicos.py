from pydantic import BaseModel
from decimal import Decimal

class ServicoCreateSchema(BaseModel):
    nome: str
    preco: Decimal

class ServicoResponseSchema(BaseModel):
    id: int
    nome: str
    preco: Decimal
    ativo: bool

    class Config:
        from_attributes = True ##### (no pydantic v2, substitui o antigo orm_mode = True)