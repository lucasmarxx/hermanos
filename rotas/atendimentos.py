from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timezone

from dependencies import pegar_session, verificar_token, verificar_admin
from models import (
    Usuario, Atendimento, ItemAtendimento, Servico, Produto, MovimentoEstoque
)

from schemas.atendimento import (
    AbrirAtendimentoSchema,
    AdicionarProdutoSchema,
    FinalizarAtendimentoSchema,
    AtendimentoResponseSchema,
)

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
    
    return atendimento