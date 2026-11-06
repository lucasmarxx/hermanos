from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from dependencies import pegar_session, verificar_token, verificar_admin
from models import Produto, Usuario, MovimentoEstoque
from schemas.produto import ProdutoCreateSchema, ProdutoResponseSchema, ReporEstoqueSchema

roteador_produtos = APIRouter(prefix='/produtos', tags = ['produtos'])

@roteador_produtos.get('/', response_model=List[ProdutoResponseSchema])
async def listar_produtos(
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    return session.query(Produto).filter(Produto.ativo == True).all()

@roteador_produtos.get('/alertas', response_model=List[ProdutoResponseSchema])
async def produtos_em_alerta(
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_token),
):
    return (
        session.query(Produto).filter(
            Produto.ativo == True,
            Produto.estoque_atual <= Produto.estoque_minimo,
        )
        .all()
    )

@roteador_produtos.post('/', response_model=ProdutoResponseSchema)
async def criar_produto(
    schema: ProdutoCreateSchema,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    novo = Produto(**schema.model_dump(), ativo = True)
    session.add(novo)
    session.commit()
    session.refresh(novo)

    if novo.estoque_atual > 0:
        mov = MovimentoEstoque(
            produto_id = novo.id,
            tipo = 'ENTRADA',
            quantidade = novo.estoque_atual,
            motivo = 'CADASTRO_INICIAL',
            usuario_id = usuario.id,
        )
        session.add(mov)
        session.commit()

    return novo

@roteador_produtos.post('/{id_produto}/repor', response_model=ProdutoResponseSchema)
async def repor_estoque(
    id_produto: int,
    schema: ReporEstoqueSchema,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    produto = session.query(Produto).filter(Produto.id == id_produto).first()
    if not produto:
        raise HTTPException(404, 'Produto não encontrado.')

    if schema.quantidade <= 0:
        raise HTTPException(400, 'Quantidade deve ser maior que zero.')

    try:
        produto.estoque_atual += schema.quantidade
        mov = MovimentoEstoque(
            produto_id = produto.id,
            tipo = 'ENTRADA',
            quantidade=schema.quantidade,
            motivo=schema.motivo,
            usuario_id = usuario.id,
        )
        session.add(mov)
        session.commit()
        session.refresh(produto)

    except Exception:
        session.rollback()
        raise HTTPException(500, 'Erro ao repor estoque!')

    return produto

@roteador_produtos.get('/{id_produto}/historico')
async def historico_estoque(
    id_produto: int,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    produto = session.query(Produto).filter(Produto.id == id_produto).first()
    if not produto:
        raise HTTPException(404, 'Produto não encontrado.')

    movs = (
        session.query(MovimentoEstoque).filter(MovimentoEstoque.produto_id == id_produto).order_by(MovimentoEstoque.data.desc()).all()
    )
    return [
        {
            'id': m.id,
            'tipo': m.tipo,
            'quantidade': m.quantidade,
            'motivo': m.motivo,
            'data': m.data
        } 
        for m in movs
    ]

@roteador_produtos.delete('/{id_produto}')
async def desativar_produto(
    id_produto: int,
    session: Session = Depends(pegar_session),
    usuario: Usuario = Depends(verificar_admin),
):
    produto = session.query(Produto).filter(Produto.id == id_produto).first()
    if not produto:
        raise HTTPException(404, 'Produto não encontrado.')

    produto.ativo = False
    session.commit()

    return {
        'mensagem': f'Produto {produto.nome} desativado.'
    }
