from fastapi import APIRouter, Depends, HTTPException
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

@roteador_dashboard.get('/ranking-barbeiros')
async def ranking_barbeiros(
        mes: Optional[str] = None,
        session: Session = Depends(pegar_session),
        usuario: Usuario = Depends(verificar_admin),
):
    if mes:
        try:
            ano, mes_num = map(int, mes.split('-'))
            inicio = datetime(ano, mes_num, 1, tzinfo = timezone.utc)
            fim = datetime(ano +1, 1, 1, tzinfo=timezone.utc) if mes_num == 12 else datetime(ano, mes_num + 1, 1, tzinfo = timezone.utc)
        except Exception:
            raise HTTPException(400, 'Mês inválido. Use YYYY-MM.')

    else:
        hoje = date.today()
        inicio = datetime(hoje.year, hoje.month, 1, tzinfo=timezone.utc)
        fim = datetime(hoje.year + 1, 1, 1, tzinfo=timezone.utc) if hoje.month == 12 else datetime(hoje.year, hoje.month +1, 1, tzinfo=timezone.utc)

    resultado = (
        session.query(
            Usuario.id,
            Usuario.nome,
            func.count(Atendimento.id).label('qtd'),
            func.sum(Atendimento.total).label('total'),
        )
        .join(Atendimento, Atendimento.barbeiro_id == Usuario.id)
        .filter(
            Atendimento.status == 'FINALIZADO',
            Atendimento.data_fechamento >= inicio,
            Atendimento.data_fechamento < fim,
        )
        .group_by(Usuario.id, Usuario.nome)
        .order_by(func.sum(Atendimento.total).desc())
        .all()
    )

    return [
        {
            'barbeiro_id': r.id,
            'barbeiro_nome': r.nome,
            'qtd_atendimentos': r.qtd,
            'total_faturado': float(r.total or 0),
        } for r in resultado
    ]

@roteador_dashboard.get('/servicos-mais-vendidos')
async def servicos_mais_vendidos(
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    resultado = (
        session.query(
            Servico.nome,
            func.count(ItemAtendimento.id).label('qtd'),
        )
        .join(ItemAtendimento, ItemAtendimento.servico_id == Servico.id)
        .join(Atendimento, Atendimento.id == ItemAtendimento.atendimento_id)
        .filter(Atendimento.status == 'FINALIZADO')
        .group_by(Servico.nome)
        .order_by(func.count(ItemAtendimento.id).desc())
        .limit(10)
        .all()
    )

    return [{'servico': r.nome, 'qtd_vendida': r.qtd} for r in resultado]