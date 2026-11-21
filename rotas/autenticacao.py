from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from jose import jwt
from datetime import datetime, timedelta, timezone
from fastapi.security import OAuth2PasswordRequestForm

from dependencies import pegar_session, bcrypt_context, verificar_token
from models import Usuario
from schemas.usuario import UsuarioSchema, LoginSchema, MensagemResponseSchema
from config import (
    SECRET_KEY,
    ALGORITHM,
    ACCESS_TOKEN_EXPIRE_MINUTES, 
    REFRESH_TOKEN_EXPIRE_DAYS
)


roteador_autenticacao = APIRouter(prefix='/autenticacao', tags=['autenticacao'])

def criar_token(id_usuario: int, duracao: timedelta):
    agora = datetime.now(timezone.utc)
    payload = {'sub': str(id_usuario), 'exp': int((agora + duracao).timestamp())}

    return jwt.encode(payload, SECRET_KEY, ALGORITHM)

def autenticar_usuario(email: str, senha: str, session: Session):
    usuario = session.query(Usuario).filter(Usuario.email == email).first()
    
    if not usuario or not usuario.ativo:
        return False
    if not bcrypt_context.verify(senha, usuario.senha):
        return False

    return usuario

@roteador_autenticacao.post('/criar_conta', response_model=MensagemResponseSchema)
async def criar_conta(usuario_schema: UsuarioSchema, session: Session = Depends(pegar_session)):
    existente = session.query(Usuario).filter(Usuario.email == usuario_schema.email).first()
    if existente:
        raise HTTPException(status_code=400, detail='Email já cadastrado.')

    senha_hash = bcrypt_context.hash(usuario_schema.senha)
    novo = Usuario(
        nome=usuario_schema.nome,
        email=usuario_schema.email,
        senha=senha_hash,
        ativo=True,
        role='barbeiro', #SEMPRE barbeiro.        ##### PROMOÇÃO SÓ PODE SER VIA ADMIN #####
    )
    session.add(novo)
    session.commit()

    return {'mensagem': f'Usuário cadastrado: {novo.email}.'}

@roteador_autenticacao.post('/login')
async def login(login_schema: LoginSchema, session: Session = Depends(pegar_session)):
    usuario = autenticar_usuario(login_schema.email, login_schema.senha, session)
    if not usuario:
        raise HTTPException(status_code=400, detail='Credenciais inválidas.')

    return {
        'access_token': criar_token(usuario.id, timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)),
        'refresh_token': criar_token(usuario.id, timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)),
        'token_type': 'Bearer',
    }

@roteador_autenticacao.post('/login-form')
async def login_form(dados: OAuth2PasswordRequestForm = Depends(), session: Session=Depends(pegar_session)):
    usuario = autenticar_usuario(dados.username, dados.password, session)
    if not usuario:
        raise HTTPException(status_code=400, detail='Credenciais inválidas.')

    return {
        'access_token': criar_token(usuario.id, timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)),
        'token_type': 'Bearer',
    }

@roteador_autenticacao.get('/refresh')
async def refresh(usuario: Usuario = Depends(verificar_token)):
    return {
        'access_token': criar_token(usuario.id, timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)),
        'token_type': 'Bearer',
    }
