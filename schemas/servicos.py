from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class ServicoCreateSchema(BaseModel):
    nome: str
    preco: Decimal

class ServicoResponseSchema(BaseModel):
    id: int
    nome: str
    preco: Decimal
    ativo: bool

    model_config = ConfigDict(from_attributes = True)