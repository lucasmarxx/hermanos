from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timezone

from dependencies import pegar_session, verificar_token, verificar_admin
from models import (
    Usuario, Atendimento, ItemAtendimento, Servico, Produto, MovimentoEstoque
)

from schemas.atendimento import (
    AbrirAtendimentoSchema,
    AdicionarProdutoSchema,
    FinalizarAtendimentoSchema,
    AtendimentoResponseSchema,
)

roteador_atendimentos = APIRouter(prefix='/atendimentos', tags=['atendimentos'])