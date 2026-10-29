from pydantic import BaseModel
from decimal import Decimal
from typing import Optional

class ProdutoCreateSchema(BaseModel):
    nome: str
    # preco_custo: Optional[Decimal] = None         ## custo não foi solicitado
    preco_venda: Decimal
    estoque_atual: int = 0
    estoque_minimo: int = 3

class ProdutoResponseSchema(BaseModel):
    id: int
    nome: str
    # preco_custo: Optional[Decimal]                ## custo nao foi solicitado
    preco_venda: Decimal
    estoque_atual: int
    estoque_minimo: int
    ativo: bool

    class Config:
        from_attributes = True

class ReporEstoqueSchema(BaseModel):
    quantidade: int
    motivo: str = 'REPOSICAO'
