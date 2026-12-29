from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from dependencies import pegar_session, verificar_admin, verificar_token
from models import Atendimento, Comissao, Usuario

roteador_comissoes = APIRouter(prefix='/comissoes', tags=['comissoes'])

@roteador_comissoes.get('/barbeiro/{id_barbeiro}')
async def comissoes_por_barbeiro(
    id_barbeiro: int,
    mes: str | None = None,    # 'YYYY-MM'
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    ####### APENAS ADMIN OU O PRÓPRIO BARBEIRO PODE VER #######
    if not usuario.admin and usuario.id != id_barbeiro:
        raise HTTPException(403, 'Sem permissão.')

    barbeiro = session.query(Usuario).filter(Usuario.id == id_barbeiro).first()
    if not barbeiro:
        raise HTTPException(404, 'Barbeiro não encontrado.')

    query = session.query(Comissao).filter(Comissao.barbeiro_id == id_barbeiro)

    if mes:
        try:
            ano, mes_num = map(int, mes.split('-'))
            inicio = datetime(ano, mes_num, 1, tzinfo=UTC)
            if mes_num == 12:
                fim = datetime(ano + 1, 1, 1, tzinfo=UTC)
            else:
                fim = datetime(ano, mes_num + 1, 1, tzinfo=UTC)

            query = query.filter(Comissao.data_criacao >= inicio, Comissao.data_criacao < fim)

        except Exception:
            raise HTTPException(400, 'Mês inválido. Use YYYY-MM.')

    comissoes = (
    session.query(Comissao)
    .filter(Comissao.barbeiro_id == id_barbeiro)
    .order_by(Comissao.data_criacao.desc())
    .all()
    )

    total_pendente = sum(float(c.valor) for c in comissoes if not c.pago)
    total_pago = sum(float(c.valor) for c in comissoes if c.pago)

    return{
        'barbeiro_id': barbeiro.id,
        'barbeiro_nome': barbeiro.nome,
        'percentual': float(barbeiro.percentual_comissao),
        'total_pendente': total_pendente,
        'total_pago': total_pago,
        'qtd_comissoes': len(comissoes),
        'comissoes': [
            {
                'id': c.id,
                'atendimento_id': c.atendimento_id,
                'valor': float(c.valor),
                'percentual': float(c.percentual),
                'pago': c.pago,
                'forma_pagamento': c.atendimento.forma_pagamento if c.atendimento else None,
                'data_criacao': c.data_criacao,
                'data_pagamento': c.data_pagamento,
            } for c in comissoes
        ],
    }

@roteador_comissoes.post('/barbeiro/{id_barbeiro}/pagar')
async def pagar_comissoes(
    id_barbeiro: int,
    mes: str | None = None,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    barbeiro = session.query(Usuario).filter(Usuario.id == id_barbeiro).first()
    if not barbeiro:
        raise HTTPException(404, 'Barbeiro não encontrado.')

    query = session.query(Comissao).filter(
        Comissao.barbeiro_id == id_barbeiro,
        Comissao.pago == False,
    )
    if mes:
        try:
            ano, mes_num = map(int, mes.split('-'))
            inicio = datetime(ano, mes_num, 1, tzinfo=UTC)
            fim = datetime(ano + 1, 1, 1, tzinfo=UTC) if mes_num == 12 else datetime(ano, mes_num +1, 1, tzinfo = UTC)
            query = query.filter(Comissao.data_criacao >= inicio, Comissao.data_criacao < fim)

        except Exception:
            raise HTTPException(400, 'Mês inválido. Use YYYY-MM.')

    try:
        comissoes = query.all()
        total_pago = sum(float(c.valor) for c in comissoes)
        agora = datetime.now(UTC)
        for c in comissoes:
            c.pago = True
            c.data_pagamento = agora
        session.commit()
    except Exception:
        session.rollback()
        raise HTTPException(500, 'Erro ao pagar comissões.')

    return{
        'barbeiro': barbeiro.nome,
        'qtd_paga': len(comissoes),
        'total_pago': total_pago,
    }

######## É O 'CLIQUE DE PAGAMENTO' DE COMISSOES, CLIQUE DO GERENTE