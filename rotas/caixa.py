from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, date, timezone
from typing import Optional

from dependencies import pegar_session, verificar_token, verificar_admin
from models import Atendimento, Comissao, Usuario, Produto

roteador_caixa = APIRouter(prefix='/caixa', tags = ['caixa'])

@roteador_caixa.get('/dia')
async def caixa_do_dia(
    data: Optional[str] = None, # FORMATO 'YYY--MM--DD'
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    if data:
        try:
            data_alvo = datetime.strptime(data, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(400, 'Data inválida. Use YYYY-MM-DD.')
    else:
        data_alvo = date.today()

    inicio = datetime.combine(data_alvo, datetime.min.time()).replace(tzinfo=timezone.utc)
    fim = datetime.combine(data_alvo, datetime.max.time()).replace(tzinfo=timezone.utc)

    atendimentos = (
        session.query(Atendimento)
        .filter(
            Atendimento.status == 'FINALIZADO',
            Atendimento.data_fechamento >= inicio,
            Atendimento.data_fechamento <= fim,
        ).all()
    )

    ##### AGRUPA POR FORMA DE PAGAMENTO #####
    por_forma = {'DINHEIRO': 0, 'PIX': 0, 'DEBITO': 0, 'CREDITO': 0}
    total = 0
    for a in atendimentos:
        por_forma[a.forma_pagamento] = por_forma.get(a.forma_pagamento, 0) + float(a.total)
        total += float(a.total)

    ##### TOTAL COMISSOES DIA #####
    comissoes = (
        session.query(func.sum(Comissao.valor))
        .join(Atendimento)
        .filter(
            Atendimento.status == 'FINALIZADO',
            Atendimento.data_fechamento >= inicio,
            Atendimento.data_fechamento <= fim,
        )
        .scalar()
    ) or 0

    return {
        'data': data_alvo.isoformat(),
        'qtd_atendimentos': len(atendimentos),
        'total_recebido': total,
        'por_forma_pagamento': por_forma,
        'total_comissoes': float(comissoes),
        'lucro_loja': total - float(comissoes),
    }

@roteador_caixa.get('/periodo')
async def caixa_por_periodo(
    inicio: str,  # YYYY-MM-DD
    fim: str,     # YYYY-MM-DD
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    try:
        data_inicio = datetime.strptime(inicio, '%Y-%m-%d').date()
        data_fim = datetime.strptime(fim, '%Y-%m-%d').date()
    except ValueError:
        raise HTTPException(400, 'Datas inválidas. Use YYYY-MM-DD.')

    if data_inicio > data_fim:
        raise HTTPException(400, 'Data inicial deve ser anterior à final.')

    inicio_dt = datetime.combine(data_inicio, datetime.min.time()).replace(tzinfo=timezone.utc)
    fim_dt = datetime.combine(data_fim, datetime.max.time()).replace(tzinfo=timezone.utc)

    atendimentos = (
        session.query(Atendimento)
        .filter(
            Atendimento.status == 'FINALIZADO',
            Atendimento.data_fechamento >= inicio_dt,
            Atendimento.data_fechamento <= fim_dt,
        ).all()
    )

    por_forma = {'DINHEIRO': 0, 'PIX': 0, 'DEBITO': 0, 'CREDITO': 0}
    total = 0
    for a in atendimentos:
        por_forma[a.forma_pagamento] = por_forma.get(a.forma_pagamento, 0) + float(a.total)
        total += float(a.total)

    comissoes = (
        session.query(func.sum(Comissao.valor))
        .join(Atendimento)
        .filter(
            Atendimento.status == 'FINALIZADO',
            Atendimento.data_fechamento >= inicio_dt,
            Atendimento.data_fechamento <= fim_dt,
        ).scalar()
    ) or 0

    return {
        'periodo': {'inicio': inicio, 'fim': fim},
        'qtd_atendimentos': len(atendimentos),
        'total_recebido': total,
        'por_forma_pagamento': por_forma,
        'total_comissoes': float(comissoes),
        'lucro_loja': total - float(comissoes),
    }

@roteador_caixa.get('/grafico')
async def grafico_faturamento(
    inicio: str,    #### YYYY-MM-DD
    fim: str,       #### YYYY-MM-DD
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    try:
        data_inicio = datetime.strptime(inicio, '%Y-%m-%d').date()
        data_fim = datetime.strptime(fim, '%Y-%m-%d').date()
    except ValueError:
        raise HTTPException(400, 'Datas inválidas. Use YYYY-MM-DD.')

    if data_inicio > data_fim:
        raise HTTPException(400, 'Data inicial deve ser anterior à data final.')

    inicio_dt = datetime.combine(data_inicio, datetime.min.time()).replace(tzinfo=timezone.utc)
    fim_dt = datetime.combine(data_fim, datetime.max.time()).replace(tzinfo=timezone.utc)

    ### Agrupamento de faturamento por dia
    resultados = (
        session.query(
            func.date(Atendimento.data_fechamento).label('dia'),
            func.sum(Atendimento.total).label('total')
        )
        .filter(
            Atendimento.status == 'FINALIZADO',
            Atendimento.data_fechamento >= inicio_dt,
            Atendimento.data_fechamento <= fim_dt,
        )
        .group_by(func.date(Atendimento.data_fechamento))
        .all()
    )

    return [
        {'data': str(r.dia), 'total': float(r.total)}
        for r in resultados
    ]