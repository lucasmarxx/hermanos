from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, date, timezone, timedelta
from typing import Optional

from dependencies import pegar_session, verificar_admin
from models import Atendimento, Comissao, Usuario, Produto, Servico, ItemAtendimento

roteador_dashboard = APIRouter(prefix='/dashboard', tags=['dashboard'])

@roteador_dashboard.get('/resumo')
async def resumo_geral(
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    hoje = date.today()
    inicio_hoje = datetime.combine(hoje, datetime.min.time()).replace(tzinfo=timezone.utc)
    inicio_mes = datetime(hoje.year, hoje.month, 1, tzinfo=timezone.utc)

    ##### FATURAMENTO DIA

    fat_dia = (
        session.query(func.sum(Atendimento.total))
        .filter(
            Atendimento.status == 'FINALIZADO',
            Atendimento.data_fechamento >= inicio_hoje,
        )
        .scalar()
    ) or 0

    ##### FATURAMENTO MES
    fat_mes = (
        session.query(func.sum(Atendimento.total))
        .filter(
            Atendimento.status == 'FINALIZADO',
            Atendimento.data_fechamento >= inicio_mes,
        )
        .scalar()
    ) or 0

    ##### ATENDIMENTOS HOJE

    qtd_hoje = (
        session.query(func.count(Atendimento.id))
        .filter(
            Atendimento.status == 'FINALIZADO',
            Atendimento.data_fechamento >= inicio_hoje,
        )
        .scalar()
    ) or 0

    ##### PRODUTOS EM ALERTA

    alertas = (
        session.query(func.count(Produto.id))
        .filter(Produto.ativo == True, Produto.estoque_atual <= Produto.estoque_minimo)
        .scalar()
    ) or 0

    ##### COMANDAS ABERTAS AGORA

    abertos = (
        session.query(func.count(Atendimento.id))
        .filter(Atendimento.status == 'ABERTO')
        .scalar()
    ) or 0

    return {
        'faturamento_hoje': float(fat_dia),
        'faturamento_mes': float(fat_mes),
        'atendimento_hoje': qtd_hoje,
        'produtos_em_alerta': alertas,
        'comandas_abertas': abertos,
    }