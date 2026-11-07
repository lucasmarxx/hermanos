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