from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from dependencies import pegar_session, verificar_token, verificar_admin
from models import Produto, Usuario, MovimentoEstoque
from schemas.produto import ProdutoCreateSchema, ProdutoResponseSchema, ReporEstoqueSchema

roteador_produtos = APIRouter(prefix='/produtos', tags = ['produtos'])