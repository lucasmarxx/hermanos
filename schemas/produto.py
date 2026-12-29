from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ProdutoCreateSchema(BaseModel):
    nome: str
    preco_custo: Optional[Decimal] = None         ## custo não foi solicitado
    preco_venda: Decimal
    estoque_atual: int = Field(default=0, ge=0)
    estoque_minimo: int = Field(default=3, ge=0)

class ProdutoResponseSchema(BaseModel):
    id: int
    nome: str
    preco_custo: Optional[Decimal]                ## custo nao foi solicitado
    preco_venda: Decimal
    estoque_atual: int
    estoque_minimo: int
    ativo: bool

    model_config = ConfigDict(from_attributes = True)

class ReporEstoqueSchema(BaseModel):
    quantidade: int
    motivo: str = 'REPOSICAO'
