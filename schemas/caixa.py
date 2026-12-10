from pydantic import BaseModel, ConfigDict
from decimal import Decimal
from datetime import datetime
from typing import Optional

class DespesaCreateSchema(BaseModel):
    descricao: str
    categoria: str
    valor: Decimal
    data_despesa: Optional[datetime] = None

class DespesaResponseSchema(BaseModel):
    id: int
    descricao: str
    categoria: str
    valor: Decimal
    data_despesa: datetime

    model_config = ConfigDict(from_attributes=True)