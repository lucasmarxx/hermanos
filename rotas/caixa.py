from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, date, timezone, timedelta
from typing import Optional
import zoneinfo

from dependencies import pegar_session, verificar_token, verificar_admin
from models import Atendimento, Comissao, Usuario, Produto, MovimentoEstoque, Despesa
from schemas.caixa import DespesaCreateSchema, DespesaResponseSchema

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

@roteador_caixa.get('/resultado')
async def resultado_do_periodo(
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

    fuso_brasilia = zoneinfo.ZoneInfo('America/Sao_Paulo')

    def _periodo_utc(d_ini, d_fim):
        ini_local = datetime.combine(d_ini, datetime.min.time()).replace(tzinfo=fuso_brasilia)
        fim_local = datetime.combine(d_fim, datetime.max.time()).replace(tzinfo=fuso_brasilia)
        return ini_local.astimezone(timezone.utc), fim_local.astimezone(timezone.utc)

    inicio_dt, fim_dt = _periodo_utc(data_inicio, data_fim)

    # Período anterior de mesma duração (imediatamente antes)
    duracao_dias = (data_fim - data_inicio).days + 1
    data_fim_ant = data_inicio - timedelta(days=1)
    data_ini_ant = data_fim_ant - timedelta(days=duracao_dias - 1)
    ini_ant_dt, fim_ant_dt = _periodo_utc(data_ini_ant, data_fim_ant)

    def _calcular(ini_dt, fim_dt):
        receita = (
            session.query(func.sum(Atendimento.total))
            .filter(
                Atendimento.status == 'FINALIZADO',
                Atendimento.data_fechamento >= ini_dt,
                Atendimento.data_fechamento <= fim_dt,
            )
            .scalar()
        ) or 0

        comissoes = (
            session.query(func.sum(Comissao.valor))
            .join(Atendimento)
            .filter(
                Atendimento.status == 'FINALIZADO',
                Atendimento.data_fechamento >= ini_dt,
                Atendimento.data_fechamento <= fim_dt,
            )
            .scalar()
        ) or 0

        movs = (
            session.query(MovimentoEstoque)
            .filter(
                MovimentoEstoque.tipo == 'ENTRADA',
                MovimentoEstoque.data >= ini_dt,
                MovimentoEstoque.data <= fim_dt,
            ).all()
        )
        custo_estoque = 0
        for mov in movs:
            produto = session.query(Produto).filter(Produto.id == mov.produto_id).first()
            if produto and produto.preco_custo:
                custo_estoque += float(produto.preco_custo) * mov.quantidade

        despesas = (
            session.query(Despesa)
            .filter(
                Despesa.data_despesa >= ini_dt,
                Despesa.data_despesa <= fim_dt,
            ).all()
        )
        despesas_op = sum(float(d.valor) for d in despesas)

        resultado = float(receita) - float(comissoes) - custo_estoque - despesas_op
        return {
            'receita_bruta': float(receita),
            'comissoes': float(comissoes),
            'custo_estoque': custo_estoque,
            'despesas_operacionais': despesas_op,
            'resultado_liquido': resultado,
        }

    atual = _calcular(inicio_dt, fim_dt)
    anterior = _calcular(ini_ant_dt, fim_ant_dt)

    def _variacao_pct(atual_v, ant_v):
        if ant_v == 0:
            return None
        return ((atual_v - ant_v) / abs(ant_v)) * 100

    variacao_receita = _variacao_pct(atual['receita_bruta'], anterior['receita_bruta'])
    variacao_resultado = _variacao_pct(atual['resultado_liquido'], anterior['resultado_liquido'])

    # Break-even: (custos + despesas) / (1 - comissao_sobre_receita)
    # comissao_sobre_receita aproximada = comissoes / receita_bruta (se receita > 0)
    custos_fixos_var = atual['custo_estoque'] + atual['despesas_operacionais']
    if atual['receita_bruta'] > 0:
        pct_comissao = atual['comissoes'] / atual['receita_bruta']
    else:
        pct_comissao = 0.0
    if pct_comissao >= 1:
        break_even = None
    else:
        break_even = custos_fixos_var / (1 - pct_comissao)

    return {
        'periodo': {
            'inicio': inicio,
            'fim': fim,
            'anterior_inicio': data_ini_ant.isoformat(),
            'anterior_fim': data_fim_ant.isoformat(),
        },
        'atual': atual,
        'anterior': anterior,
        'variacao_receita_pct': variacao_receita,
        'variacao_resultado_pct': variacao_resultado,
        'break_even': break_even,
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

@roteador_caixa.get('/custos')
async def custos_do_periodo(
    inicio: str, # YYYY-MM-DD
    fim: str,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    try:
        data_inicio = datetime.strptime(inicio, '%Y-%m-%d').date()
        data_fim = datetime.strptime(fim, '%Y-%m-%d').date()
        inicio_dt = datetime.combine(data_inicio, datetime.min.time()).replace(tzinfo=timezone.utc)
        fim_dt = datetime.combine(data_fim, datetime.max.time()).replace(tzinfo=timezone.utc)

    except ValueError:
        raise HTTPException(400, 'Datas inválidas. Use YYYY-MM-DD.')

    # buscar todas ENTRADAS de estoque no periodo
    movimentacoes = (
        session.query(MovimentoEstoque)
        .filter(
            MovimentoEstoque.tipo == 'ENTRADA',
            MovimentoEstoque.data >= inicio_dt,
            MovimentoEstoque.data <= fim_dt,
        ).all()
    )

    total_custo_estoque = 0
    detalhes_estoque = []

    for mov in movimentacoes:
        produto = session.query(Produto).filter(Produto.id == mov.produto_id).first()
        if produto and produto.preco_custo:
            custo_item = float(produto.preco_custo) * mov.quantidade
            total_custo_estoque += custo_item
            detalhes_estoque.append({
                'data': mov.data.strftime('%d/%m/%Y'),
                'produto': produto.nome,
                'quantidade': mov.quantidade,
                'custo_unitario': float(produto.preco_custo),
                'custo_total': custo_item
            })

    despesas = (
        session.query(Despesa)
        .filter(
            Despesa.data_despesa >= inicio_dt,
            Despesa.data_despesa <= fim_dt,
        ).all()
    )

    total_despesas_operacionais = sum(float(d.valor) for d in despesas)

    detalhes_despesas = [{
        'id': d.id,
        'data': d.data_despesa.strftime('%d/%m/%Y'),
        'descricao': d.descricao,
        'categoria': d.categoria,
        'valor': float(d.valor)
    } for d in despesas]

    total_geral = total_custo_estoque + total_despesas_operacionais

    return {
        'periodo': {'inicio': inicio, 'fim': fim},
        'total_custo_estoque': total_custo_estoque,
        'total_despesas_operacionais': total_despesas_operacionais,
        'total_geral': total_geral,
        'detalhes_estoque': detalhes_estoque,
        'detalhes_despesas': detalhes_despesas
    }

@roteador_caixa.post('/despesas', response_model=DespesaResponseSchema)
async def criar_despesa(
    schema: DespesaCreateSchema,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    nova = Despesa(
        descricao = schema.descricao,
        categoria = schema.categoria,
        valor = schema.valor,
        data_despesa = schema.data_despesa or datetime.now(timezone.utc),
        usuario_id = usuario.id
    )
    session.add(nova)
    session.commit()
    session.refresh(nova)
    return nova

@roteador_caixa.get('/despesas')
async def listar_despesas(
    inicio: str,
    fim: str,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    try:
        data_inicio = datetime.strptime(inicio, '%Y-%m-%d').date()
        data_fim = datetime.strptime(fim, '%Y-%m-%d').date()
        inicio_dt = datetime.combine(data_inicio, datetime.min.time()).replace(tzinfo=timezone.utc)
        fim_dt = datetime.combine(data_fim, datetime.max.time()).replace(tzinfo=timezone.utc)

    except ValueError:
        raise HTTPException(400, 'Datas inválidas.')

    despesas = session.query(Despesa).filter(
        Despesa.data_despesa >= inicio_dt,
        Despesa.data_despesa <= fim_dt
    ).order_by(Despesa.data_despesa.desc()).all()

    return despesas

@roteador_caixa.delete('/despesas/{id_despesa}')
async def apagar_despesa(
    id_despesa: int,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    despesa = session.query(Despesa).filter(Despesa.id == id_despesa).first()
    if not despesa:
        raise HTTPException(404, 'Despesa não encontrada.')

    session.delete(despesa)
    session.commit()

    return {'mensagem': f'Despesa {id_despesa} apagada.'}