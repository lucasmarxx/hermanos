from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from dependencies import pegar_session, verificar_token, verificar_admin
from models import Servico, Usuario
from schemas.servicos import ServicoCreateSchema, ServicoResponseSchema

roteador_servicos = APIRouter(prefix='/servicos', tags=['servicos'])

@roteador_servicos.get('/', response_model=List[ServicoResponseSchema])
async def listar_servicos(
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
    ): 
    return session.query(Servico).filter(Servico.ativo == True).all()


@roteador_servicos.post('/', response_model=ServicoResponseSchema)
async def criar_servico(
    schema: ServicoCreateSchema,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    novo = Servico(nome = schema.nome, preco = schema.preco, ativo=True)
    session.add(novo)
    session.commit()
    session.refresh(novo)

    return novo

@roteador_servicos.put('/{id_servico}', response_model=ServicoResponseSchema)
async def editar_servico(
    id_servico: int,
    schema: ServicoCreateSchema,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    servico = session.query(Servico).filter(Servico.id == id_servico).first()
    if not servico:
        raise HTTPException(status_code=404, detail='Serviço não encontrado.')

    servico.nome = schema.nome
    servico.preco = schema.preco

    session.commit()
    session.refresh(servico)
    return servico

@roteador_servicos.delete('/{id_servico}')
async def desativar_servico(
    id_servico: int,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    servico = session.query(Servico).filter(Servico.id == id_servico).first()
    if not servico:
        raise HTTPException(404, 'Serviço não encontrado.')

    servico.ativo = False ### NUNCA DELETAR DE VERDADE ###
    session.commit()

    return {'mensagem': f'Serviço {servico.nome} desativado.'}