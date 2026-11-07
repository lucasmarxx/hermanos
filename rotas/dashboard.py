from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, date, timezone, timedelta
from typing import Optional

from dependencies import pegar_session, verificar_admin
from models import Atendimento, Comissao, Usuario, Produto, Servico, ItemAtendimento

roteador_dashboard = APIRouter(prefix='/dashboard', tags=['dashboard'])
