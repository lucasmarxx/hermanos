from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from dependencies import pegar_session, verificar_token, verificar_admin
from models import Servico, Usuario
from schemas.servicos import ServicoCreateSchema, ServicoResponseSchema

roteador_servicos = APIRouter(prefix='/servicos', tags=['servicos'])
