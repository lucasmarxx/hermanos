from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from dependencies import pegar_session, verificar_token, verificar_admin
from models import Servico, Usuario
from schemas.servicos import ServicoCreateSchema, ServicoResponseSchema

roteador_servicos = APIRouter(prefix='/servicos', tags=['servicos'])

@roteador_servicos.get('/', response_model=List[ServicoResponseSchema])
async def listar_servicos(
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
    ): 
    return session.query(Servico).filter(Servico.ativo == True).all()