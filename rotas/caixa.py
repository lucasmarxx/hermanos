from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, date, timezone
from typing import Optional

from dependencies import pegar_session, verificar_token, verificar_admin
from models import Atendimento, Comissao, Usuario, Produto

roteador_caixa = APIRouter(prefix='/caixa', tags = ['caixa'])