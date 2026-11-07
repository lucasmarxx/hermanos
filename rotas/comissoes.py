from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone
from typing import Optional

from dependencies import pegar_session, verificar_token, verificar_admin
from models import Comissao, Usuario, Atendimento

roteador_comissoes = APIRouter(prefix='/comissoes', tags=['comissoes'])