from datetime import UTC, datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
import zoneinfo

from dependencies import pegar_session, verificar_token, verificar_admin
from models import (
    Atendimento,
    Comissao,
    ItemAtendimento,
    MovimentoEstoque,
    Produto,
    Servico,
    Usuario,
)
from schemas.atendimento import (
    AbrirAtendimentoSchema,
    AdicionarProdutoSchema,
    AtendimentoResponseSchema,
    FinalizarAtendimentoSchema,
    VendaAvulsaSchema,
    RetroativoSchema,
    ItemRetroSchema,
    RetroativoCompostoSchema,
    AdminLancamentoSchema,
    AdicionarServicoSchema,
    EditarHorarioSchema
)

def _to_utc_iso(dt):
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC).isoformat()
    return dt.astimezone(UTC).isoformat()

def montar_resposta_atendimento(atendimento) -> dict:
    """Serializa um atendimento incluindo o nome de cada item."""
    return {
        "id": atendimento.id,
        "barbeiro_id": atendimento.barbeiro_id,
        "cliente_nome": atendimento.cliente_nome,
        "data_criacao": _to_utc_iso(atendimento.data_criacao),
        "data_fechamento": _to_utc_iso(atendimento.data_fechamento),
        "status": atendimento.status,
        "forma_pagamento": atendimento.forma_pagamento,
        "total": atendimento.total,
        "observacao": atendimento.observacao,
        "itens": [
            {
                "id": item.id,
                "tipo": item.tipo,
                "servico_id": item.servico_id,
                "produto_id": item.produto_id,
                "quantidade": item.quantidade,
                "preco_unitario": item.preco_unitario,
                "nome": (
                    item.servico.nome if item.tipo == "SERVICO" and item.servico
                    else item.produto.nome if item.tipo == "PRODUTO" and item.produto
                    else None
                ),
            }
            for item in atendimento.itens
        ],
    }

roteador_atendimentos = APIRouter(prefix='/atendimentos', tags=['atendimentos'])

@roteador_atendimentos.post('/', response_model=AtendimentoResponseSchema)
async def abrir_atendimento(
    schema: AbrirAtendimentoSchema,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):

    ## VALIDA se os serviços existem!!!
    servicos = session.query(Servico).filter(Servico.id.in_(schema.servico_ids)).all()

    if len(servicos) != len(schema.servico_ids):
        raise HTTPException(400, 'Um ou mais serviços não foram encontrados.')

    ## DEFINE quem é o barbeiro
    barbeiro_id = schema.barbeiro_id if (usuario.admin and schema.barbeiro_id) else usuario.id

    ## CRIA O ATENDIMENTO
    atendimento = Atendimento(
        barbeiro_id = barbeiro_id,
        cliente_nome = schema.cliente_nome,
        status = 'ABERTO',
    )

    session.add(atendimento)
    session.flush() # GERA O ID DO ATENDIMENTO SEM COMMITAR

    ## ADICIONA OS ITENS (SERVIÇOS)
    total = 0
    for servico in servicos:
        item = ItemAtendimento(
            atendimento_id = atendimento.id,
            tipo = 'SERVICO',
            servico_id = servico.id,
            quantidade = 1,
            preco_unitario = servico.preco, # SNAPSHOT DO PREÇO
        )
        session.add(item)
        total += servico.preco

    atendimento.total = total
    session.commit()
    session.refresh(atendimento)
    
    return montar_resposta_atendimento(atendimento)

@roteador_atendimentos.post('/{id_atendimento}/produtos', response_model=AtendimentoResponseSchema)
async def adicionar_produto(
    id_atendimento: int,
    schema: AdicionarProdutoSchema,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    atendimento = session.query(Atendimento).filter(Atendimento.id == id_atendimento).first()

    if not atendimento:
        raise HTTPException(404, 'Atendimento não encontrado')

    if atendimento.status != 'ABERTO':
        raise HTTPException(400, 'Só é possível adicionar produtos a atendimentos abertos.')

    if not usuario.admin and atendimento.barbeiro_id != usuario.id:
        raise HTTPException(403, 'Você não é o dono desta comanda.')

    produto = session.query(Produto).filter(Produto.id == schema.produto_id).first()
    if not produto or not produto.ativo:
        raise HTTPException(404, 'Produto não encontrado ou inativo.')
    if produto.estoque_atual < schema.quantidade:
        raise HTTPException(400, f'Estoque insuficiente. Disponível: {produto.estoque_atual}.')

    try:
        ### BAIXA O ESTOQUE E REGISTRA O MOVIMENTO
        produto.estoque_atual -= schema.quantidade
        mov = MovimentoEstoque(
            produto_id = produto.id,
            tipo = 'SAIDA',
            quantidade = schema.quantidade,
            motivo = 'VENDA',
            usuario_id = usuario.id,
        )

        session.add(mov)

        item_existente = (
            session.query(ItemAtendimento)
            .filter(
                ItemAtendimento.atendimento_id == atendimento.id,
                ItemAtendimento.tipo == 'PRODUTO',
                ItemAtendimento.produto_id == produto.id,
                ItemAtendimento.preco_unitario == produto.preco_venda,
            ).first()
        )

        if item_existente:
            item_existente.quantidade += schema.quantidade
        else:
            item = ItemAtendimento(
                atendimento_id = atendimento.id,
                tipo = 'PRODUTO',
                produto_id = produto.id,
                quantidade = schema.quantidade,
                preco_unitario = produto.preco_venda
            )
            session.add(item)

        # ### CRIA O ITEM NA COMANDA
        # item = ItemAtendimento(
        #     atendimento_id = atendimento.id,
        #     tipo = 'PRODUTO',
        #     produto_id = produto.id,
        #     quantidade = schema.quantidade,
        #     preco_unitario = produto.preco_venda,
        # )

        # session.add(item)

        ### ATUALIZA O TOTAL
        session.flush()  ## ATUALIZA O RELACIONAMENTO ITENS DO ATENDIMENTO
        atendimento.recalcular_total()

        session.commit()
        session.refresh(atendimento)
    except Exception:
        session.rollback()
        raise HTTPException(500, 'Erro ao adicionar produto.')

    return montar_resposta_atendimento(atendimento)

@roteador_atendimentos.post('/{id_atendimento}/servicos', response_model=AtendimentoResponseSchema)
async def adicionar_servico(
    id_atendimento: int,
    schema: AdicionarServicoSchema,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    atendimento = session.query(Atendimento).filter(Atendimento.id == id_atendimento).first()
    if not atendimento:
        raise HTTPException(404, 'Atendimento não encontrado.')
    if atendimento.status != 'ABERTO':
        raise HTTPException(400, 'Só é possível adicionar serviços a atendimentos abertos.')
    if not usuario.admin and atendimento.barbeiro_id != usuario.id:
        raise HTTPException(403, 'Você não é o dono desta comanda.')

    servico = session.query(Servico).filter(Servico.id == schema.servico_id).first()
    if not servico or not servico.ativo:
        raise HTTPException(404, 'Serviço não encontrado ou inativo.')

    try:
        item = ItemAtendimento(
            atendimento_id=atendimento.id,
            tipo='SERVICO',
            servico_id=servico.id,
            quantidade=schema.quantidade,
            preco_unitario=servico.preco,  # snapshot
        )
        session.add(item)
        session.flush()
        atendimento.recalcular_total()
        session.commit()
        session.refresh(atendimento)
    except Exception:
        session.rollback()
        raise HTTPException(500, 'Erro ao adicionar serviço.')

    return montar_resposta_atendimento(atendimento)

@roteador_atendimentos.delete('/{id_atendimento}/itens/{id_item}', response_model=AtendimentoResponseSchema)
async def remover_item(
    id_atendimento: int,
    id_item: int,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    atendimento = session.query(Atendimento).filter(Atendimento.id == id_atendimento).first()

    if not atendimento:
        raise HTTPException(404, 'Atendimento não encontrado.')
    if atendimento.status != 'ABERTO':
        raise HTTPException(400, 'Só é possível remover itens em atendimentos abertos.')
    if not usuario.admin and atendimento.barbeiro_id != usuario.id:
        raise HTTPException(403, 'Você não é o dono dessa comanda.')

    ## BUSCAR O ITEM ANTES DE TENTAR ACESSAR PROPRIEDADES

    item = session.query(ItemAtendimento).filter(
        ItemAtendimento.id == id_item,
        ItemAtendimento.atendimento_id == id_atendimento).first()

    if not item:
        raise HTTPException(404, 'Item não encontrado nessa comanda.')

    try:
        # SE FOR PRODUTO, DEVOLVE 1 unidado AO ESTOQUE (independente da qtd)
        if item.tipo == 'PRODUTO':
            produto = session.query(Produto).filter(Produto.id == item.produto_id).first()
            produto.estoque_atual += 1  ##### devolve 1 unidade, não tudo
            mov = MovimentoEstoque(
                produto_id = produto.id,
                tipo = 'ENTRADA',
                quantidade=1,
                motivo='CANCELAMENTO',
                usuario_id = usuario.id,
            )

            session.add(mov)

        if item.quantidade > 1:
            item.quantidade -= 1
        else: 
            session.delete(item)
            
        session.flush()
        atendimento.recalcular_total()

        session.commit()
        session.refresh(atendimento)

    except Exception:
        session.rollback()
        raise HTTPException(500, 'Erro ao remover item.')

    return montar_resposta_atendimento(atendimento)

@roteador_atendimentos.post('/{id_atendimento}/finalizar', response_model=AtendimentoResponseSchema)
async def finalizar_atendimento(
    id_atendimento: int,
    schema: FinalizarAtendimentoSchema,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    atendimento = session.query(Atendimento).filter(Atendimento.id == id_atendimento).first()

    if not atendimento:
        raise HTTPException(404, 'Atendimento não encontrado.')
    if atendimento.status != 'ABERTO':
        raise HTTPException(400, 'Esse atendimento já foi finalizado ou cancelado.')
    if not usuario.admin and atendimento.barbeiro_id != usuario.id:
        raise HTTPException(403, 'Você não é o dono dessa comanda.')

    formas_validas = ['DINHEIRO', 'PIX', 'DEBITO', 'CREDITO']
    if schema.forma_pagamento not in formas_validas:
        raise HTTPException(400, f'Forma de pagamento inválida. Use: {formas_validas}.')

    try:
        atendimento.status = 'FINALIZADO'
        atendimento.forma_pagamento = schema.forma_pagamento
        atendimento.data_fechamento = datetime.now(UTC)

        #### COMISSAO ####
        total_servicos = sum(
            float(item.preco_unitario) * item.quantidade 
            for item in atendimento.itens
            if item.tipo == 'SERVICO'
        )

        barbeiro = session.query(Usuario).filter(Usuario.id == atendimento.barbeiro_id).first()
        percentual = float(barbeiro.percentual_comissao or 50.00)
        valor_comissao = (total_servicos * percentual) / 100

        comissao = Comissao(
            atendimento_id = atendimento.id,
            barbeiro_id = barbeiro.id,
            valor = valor_comissao,
            percentual = percentual,
        )
        session.add(comissao)

        session.commit()
        session.refresh(atendimento)

    except Exception as e:
        import traceback
        traceback.print_exc()
        session.rollback()
        raise HTTPException(500, 'Erro ao finalizar atendimento.')

    return montar_resposta_atendimento(atendimento)

@roteador_atendimentos.post('/{id_atendimento}/cancelar', response_model=AtendimentoResponseSchema)
async def cancelar_atendimento(
    id_atendimento: int,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    atendimento = session.query(Atendimento).filter(Atendimento.id == id_atendimento).first()

    if not atendimento:
        raise HTTPException(404, 'Atendimento não encontrado.')
    if atendimento.status != 'ABERTO':
        raise HTTPException(400, 'Só é possível cancelar atendimentos em aberto.')
    if not usuario.admin and atendimento.barbeiro_id != usuario.id:
        raise HTTPException(403, 'Você não é o dono dessa comanda.')

    try:
        ### DEVOLVE TODOS OS PRODUTOS AO ESTOQUE
        for item in atendimento.itens:
            if item.tipo == 'PRODUTO':
                produto = session.query(Produto).filter(Produto.id == item.produto_id).first()
                produto.estoque_atual += item.quantidade
                mov = MovimentoEstoque(
                    produto_id = produto.id,
                    tipo = 'ENTRADA',
                    quantidade = item.quantidade,
                    motivo = 'CANCELAMENTO_COMANDA',
                    usuario_id = usuario.id,
                )
                session.add(mov)

        atendimento.status = 'CANCELADO'
        atendimento.data_fechamento = datetime.now(UTC)
        session.commit()
        session.refresh(atendimento)

    except Exception:
        session.rollback()
        raise HTTPException(500, 'Erro ao cancelar atendimento.')

    return montar_resposta_atendimento(atendimento)

@roteador_atendimentos.post('/{id_atendimento}/reabrir', response_model=AtendimentoResponseSchema)
async def reabrir_atendimento(
    id_atendimento: int,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    atendimento = session.query(Atendimento).filter(Atendimento.id == id_atendimento).first()
    if not atendimento:
        raise HTTPException(404, 'Atendimento não encontrado.')
    if not usuario.admin and atendimento.barbeiro_id != usuario.id:
        raise HTTPException(403, 'Você não é o dono dessa comanda.')
    if atendimento.status != 'FINALIZADO':
        raise HTTPException(400, 'Só é possível reabrir atendimentos finalizados.')

    comissao = session.query(Comissao).filter(Comissao.atendimento_id == atendimento.id).first()
    if comissao and comissao.pago:
        raise HTTPException(400, 'Comissão já paga. Não é possível reabrir.')

    if not usuario.admin:
        # barbeiro: só dentro de 48h do fechamento
        data_fech = atendimento.data_fechamento
        if data_fech and data_fech.tzinfo is None:
            data_fech = data_fech.replace(tzinfo=UTC)
        agora = datetime.now(UTC)
        if data_fech and data_fech < (agora - timedelta(hours=48)):
            raise HTTPException(400, 'Só é possível reabrir até 48h após o fechamento.')

    try:
        if comissao:
            session.delete(comissao)
        atendimento.status = 'ABERTO'
        atendimento.data_fechamento = None
        atendimento.forma_pagamento = None
        atendimento.editado_por = usuario.id
        atendimento.editado_em = datetime.now(UTC)
        session.commit()
        session.refresh(atendimento)
    except Exception:
        session.rollback()
        raise HTTPException(500, 'Erro ao reabrir atendimento.')

    return montar_resposta_atendimento(atendimento)

@roteador_atendimentos.patch('/{id_atendimento}/horario', response_model=AtendimentoResponseSchema)
async def editar_horario(
    id_atendimento: int,
    schema: EditarHorarioSchema,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    atendimento = session.query(Atendimento).filter(Atendimento.id == id_atendimento).first()
    if not atendimento:
        raise HTTPException(404, 'Atendimento não encontrado.')
    if not usuario.admin and atendimento.barbeiro_id != usuario.id:
        raise HTTPException(403, 'Você não é o dono dessa comanda.')

    if schema.data_fechamento and schema.data_fechamento.tzinfo is None:
        schema.data_fechamento = schema.data_fechamento.replace(tzinfo=UTC)
    if schema.data_criacao and schema.data_criacao.tzinfo is None:
        schema.data_criacao = schema.data_criacao.replace(tzinfo=UTC)

    agora = datetime.now(UTC)

    if not usuario.admin:
        if schema.data_criacao is not None:
            raise HTTPException(403, 'Apenas admin pode editar a data de criação.')
        if schema.data_fechamento is None:
            raise HTTPException(400, 'Informe data_fechamento.')
        if atendimento.status != 'FINALIZADO':
            raise HTTPException(400, 'Só é possível editar horário de atendimento finalizado.')

        data_fech_atual = atendimento.data_fechamento
        if data_fech_atual and data_fech_atual.tzinfo is None:
            data_fech_atual = data_fech_atual.replace(tzinfo=UTC)

        if data_fech_atual:
            limite = agora - timedelta(hours=48)
            if data_fech_atual < limite:
                raise HTTPException(400, 'Só é possível editar horário até 48h após o fechamento.')
            
        if schema.data_fechamento > agora:
            raise HTTPException(400, 'A data não pode ser no futuro.')
        if schema.data_fechamento < (agora - timedelta(hours=48)):
            raise HTTPException(400, 'Só é permitido editar para até 48h atrás.')

    try:
        if schema.data_fechamento is not None:
            atendimento.data_fechamento = schema.data_fechamento
        if schema.data_criacao is not None:
            atendimento.data_criacao = schema.data_criacao
        atendimento.editado_por = usuario.id
        atendimento.editado_em = agora
        session.commit()
        session.refresh(atendimento)
    except Exception:
        session.rollback()
        raise HTTPException(500, 'Erro ao editar horário.')

    return montar_resposta_atendimento(atendimento)

@roteador_atendimentos.get('/abertos', response_model=list[AtendimentoResponseSchema])
async def listar_abertos(
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    query = session.query(Atendimento).filter(Atendimento.status == 'ABERTO')

    if not usuario.admin:
        query = query.filter(Atendimento.barbeiro_id == usuario.id)

    return [montar_resposta_atendimento(a) for a in query.all()]

@roteador_atendimentos.get('/meus', response_model=list[AtendimentoResponseSchema])
async def listar_meus_atendimentos(
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    atendimentos = (
        session.query(Atendimento)
        .filter(Atendimento.barbeiro_id == usuario.id)
        .order_by(Atendimento.data_criacao.desc())
        .all()
    )

    return [montar_resposta_atendimento(a) for a in atendimentos]

@roteador_atendimentos.post('/avulsa', response_model=AtendimentoResponseSchema)
async def criar_venda_avulsa(
    schema: VendaAvulsaSchema,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    if schema.valor <= 0:
        raise HTTPException(400, 'O valor deve ser maior que zero.')

    atendimento = Atendimento(
        barbeiro_id = usuario.id,
        status = 'FINALIZADO',
        forma_pagamento = schema.forma_pagamento,
        total = schema.valor,
        data_fechamento = datetime.now(timezone.utc),
        observacao = schema.observacao
    )

    session.add(atendimento)
    session.flush()

    barbeiro = session.query(Usuario).filter(Usuario.id == usuario.id).first()
    percentual = float(barbeiro.percentual_comissao or 50.00)
    valor_comissao = (float(schema.valor) * percentual) / 100

    comissao = Comissao(
        atendimento_id = atendimento.id,
        barbeiro_id = barbeiro.id,
        valor = valor_comissao,
        percentual = percentual,
    )

    session.add(comissao)
    session.commit()
    session.refresh(atendimento)

    return montar_resposta_atendimento(atendimento)

@roteador_atendimentos.get('/historico', response_model=List[AtendimentoResponseSchema])
async def historico_atendimentos(
    data: Optional[str] = None, # YYYY-MM-DD
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin), # só o gerente vê
):
    query = session.query(Atendimento).filter(Atendimento.status == 'FINALIZADO')

    if data:
        try:
            data_alvo = datetime.strptime(data, '%Y-%m-%d').date()
            inicio = datetime.combine(data_alvo, datetime.min.time()).replace(tzinfo=UTC)
            fim = datetime.combine(data_alvo, datetime.max.time()).replace(tzinfo=UTC)
            query = query.filter(Atendimento.data_fechamento >= inicio, Atendimento.data_fechamento <= fim)

        except ValueError:
            raise HTTPException(400, 'Data inválida. Use YYYY-MM-DD.')

    atendimentos = query.order_by(Atendimento.data_fechamento.desc()).all()
    return [montar_resposta_atendimento(a) for a in atendimentos]

@roteador_atendimentos.post('/retroativo-composto', response_model=AtendimentoResponseSchema)
async def criar_atendimento_retroativo_composto(
    schema: RetroativoCompostoSchema,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    ## Validação de data
    try:
        data_lancamento = datetime.strptime(schema.data_hora, '%d/%m/%Y')
        data_lancamento = data_lancamento.replace(hour=12, minute=0, second=0)

        fuso_brasilia = zoneinfo.ZoneInfo('America/Sao_Paulo')
        data_lancamento = data_lancamento.replace(tzinfo=fuso_brasilia).astimezone(timezone.utc)
    except ValueError:
        raise HTTPException(400, 'Data inválida. Use o formato DD/MM/YYYY.')

    agora = datetime.now(timezone.utc)

    if data_lancamento > agora:
        raise HTTPException(400, 'A data não pode ser no futuro.')
    if data_lancamento < (agora - timedelta(hours=48)):
        raise HTTPException(400, 'Só é permitido lançar retroativamente até 48 horas atrás.')
    if not schema.observacao or len(schema.observacao.strip()) < 5:
        raise HTTPException(400, 'É obrigatório informar uma observação.')

    if not schema.itens:
        raise HTTPException(400, 'O atendimento precisa ter pelo menos 01(um) item.')
    
    ## criação de atendimento vazio
    try:
        atendimento = Atendimento(
            barbeiro_id = usuario.id,
            status = 'FINALIZADO',
            forma_pagamento = schema.forma_pagamento,
            data_fechamento = data_lancamento,
            observacao = f'[RETROATIVO] {schema.observacao}'
        )
        session.add(atendimento)
        session.flush()

        total_servicos = 0
        total_geral = 0

        #percorrer itens e adicionar
        for item_schema in schema.itens:
            if item_schema.tipo == 'SERVICO':
                servico = session.query(Servico).filter(Servico.id == item_schema.item_id).first()
                if not servico:
                    raise HTTPException(404, f'Serviço ID {item_schema.item_id} não encontrado.')

                preco_servico = float(servico.preco)
                novo_item = ItemAtendimento(
                    atendimento_id = atendimento.id,
                    tipo = 'SERVICO',
                    servico_id = servico.id,
                    quantidade = item_schema.quantidade,
                    preco_unitario = servico.preco
                )
                total_servicos += preco_servico * item_schema.quantidade

            elif item_schema.tipo == 'PRODUTO':
                produto = session.query(Produto).filter(Produto.id == item_schema.item_id).first()
                if not produto or not produto.ativo:
                    raise HTTPException(404, f'Produto ID {item_schema.item_id} não encontrado.')
                if produto.estoque_atual < item_schema.quantidade:
                    raise HTTPException(400, f'Estoque insuficiente para {produto.nome}')

                ## Baixar estoque e criar movimento
                produto.estoque_atual -= item_schema.quantidade
                mov = MovimentoEstoque(
                    produto_id = produto.id,
                    tipo = 'SAIDA',
                    quantidade = item_schema.quantidade,
                    motivo = 'VENDA RETROATIVA',
                    usuario_id = usuario.id
                )
                session.add(mov)

                preco_produto = float(produto.preco_venda)
                novo_item = ItemAtendimento(
                    atendimento_id = atendimento.id,
                    tipo = 'PRODUTO',
                    produto_id = produto.id,
                    quantidade = item_schema.quantidade,
                    preco_unitario = produto.preco_venda
                )
                total_geral += preco_produto * item_schema.quantidade
            else:
                raise HTTPException(400, 'Tipo de item inválido.')

            session.add(novo_item)

        # Calculo do total geral e comissao p serviços
        atendimento.total = float(total_servicos) + float(total_geral)
        session.flush()

        barbeiro = session.query(Usuario).filter(Usuario.id == usuario.id).first()
        percentual = float(barbeiro.percentual_comissao or 50.00)
        valor_comissao = (total_servicos * percentual) / 100

        comissao = Comissao(
            atendimento_id = atendimento.id,
            barbeiro_id = barbeiro.id,
            valor = valor_comissao,
            percentual = percentual
        )
        session.add(comissao)
        session.commit()
        session.refresh(atendimento)

    except HTTPException:
        session.rollback()
        raise

    except Exception as e:
        session.rollback()
        print(f'ERRO NO RETROATIVO: {e}')
        raise HTTPException(500, f'Erro ao criar atendimento retroativo composto. {str(e)}')

    return montar_resposta_atendimento(atendimento)

@roteador_atendimentos.post('/admin-lancamento', response_model=AtendimentoResponseSchema)
async def admin_criar_lancamento_manual(
    schema: AdminLancamentoSchema,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin) # só gerente, óbvio
):
    try:
        data_lancamento = datetime.strptime(schema.data_hora, '%d/%m/%Y %H:%M')
        fuso_brasilia = zoneinfo.ZoneInfo('America/Sao_Paulo')
        data_lancamento = data_lancamento.replace(tzinfo=fuso_brasilia).astimezone(timezone.utc)
    except ValueError:
        raise HTTPException(400, 'Data inválida. Use o formato DD/MM/YYYY HH:MM.')

    barbeiro = session.query(Usuario).filter(Usuario.id == schema.barbeiro_id).first()
    if not barbeiro:
        raise HTTPException(404, 'Barbeiro não encontrado.')

    try:
        atendimento = Atendimento(
            barbeiro_id = schema.barbeiro_id,
            status = 'FINALIZADO',
            forma_pagamento = schema.forma_pagamento,
            data_fechamento = data_lancamento,
            observacao = f'[ADMIN] {schema.observacao}'
        )
        session.add(atendimento)
        session.flush()

        total_servicos = 0
        total_geral = 0

        for item_schema in schema.itens:
            if item_schema.tipo == 'SERVICO':
                servico = session.query(Servico).filter(Servico.id == item_schema.item_id).first()
                if not servico:
                    raise HTTPException(404, f'Serviço ID {item_schema.item_id} não encontrado.')

                preco_servico = float(servico.preco)
                novo_item = ItemAtendimento(
                    atendimento_id = atendimento.id,
                    tipo = 'SERVICO',
                    servico_id = servico.id,
                    quantidade = item_schema.quantidade,
                    preco_unitario = servico.preco
                )
                total_servicos += preco_servico * item_schema.quantidade

            elif item_schema.tipo == 'PRODUTO':
                produto = session.query(Produto).filter(Produto.id == item_schema.item_id).first()
                if not produto:
                    raise HTTPException(404, f'Produto ID {item_schema.item_id} não encontrado.')

                produto.estoque_atual -= item_schema.quantidade
                mov = MovimentoEstoque(
                    produto_id = produto.id,
                    tipo = 'SAIDA',
                    quantidade = item_schema.quantidade,
                    motivo = 'VENDA_MANUAL_ADMIN',
                    usuario_id = usuario.id
                )
                session.add(mov)

                preco_produto = float(produto.preco_venda)
                novo_item = ItemAtendimento(
                    atendimento_id = atendimento.id,
                    tipo='PRODUTO',
                    produto_id = produto.id,
                    quantidade = item_schema.quantidade,
                    preco_unitario = produto.preco_venda
                )
                total_geral += preco_produto * item_schema.quantidade

            session.add(novo_item)

        atendimento.total = total_servicos + total_geral
        session.flush()

        percentual = float(barbeiro.percentual_comissao or 50.00)
        valor_comissao = (total_servicos * percentual) / 100

        comissao = Comissao(
            atendimento_id=atendimento.id,
            barbeiro_id=barbeiro.id,
            valor=valor_comissao,
            percentual=percentual,
        )
        session.add(comissao)
        session.commit()
        session.refresh(atendimento)

    except HTTPException:
        session.rollback()
        raise

    except Exception as e:
        session.rollback()
        raise HTTPException(500, f'Erro ao criar lançamento manual: {str(e)}')

    return montar_resposta_atendimento(atendimento)

@roteador_atendimentos.get('/{id_atendimento}', response_model=AtendimentoResponseSchema)
async def visualizar_atendimento(
    id_atendimento: int,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    atendimento = session.query(Atendimento).filter(Atendimento.id == id_atendimento).first()

    if not atendimento:
        raise HTTPException(404, 'Atendimento não encontrado.')
    if not usuario.admin and atendimento.barbeiro.id != usuario.id:
        raise HTTPException(403, 'Você não tem permissão para ver essa comanda.')

    return montar_resposta_atendimento(atendimento)