from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from dependencies import pegar_session, verificar_token, verificar_admin
from models import Produto, Usuario, MovimentoEstoque
from schemas.produto import ProdutoCreateSchema, ProdutoResponseSchema, ReporEstoqueSchema

roteador_produtos = APIRouter(prefix='/produtos', tags = ['produtos'])

@roteador_produtos.get('/', response_model=List[ProdutoResponseSchema])
async def listar_produtos(
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    return session.query(Produto).filter(Produto.ativo == True).all()

@roteador_produtos.get('/alertas', response_model=List[ProdutoResponseSchema])
async def produtos_em_alerta(
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    return (
        session.query(Produto).filter(
            Produto.ativo == True,
            Produto.estoque_atual <= Produto.estoque_minimo,
        )
        .all()
    )