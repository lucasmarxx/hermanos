from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from jose import jwt
from datetime import datetime, timedelta, timezone
from fastapi.security import OAuth2PasswordRequestForm

from dependencies import pegar_session, bcrypt_context, verificar_token
from models import Usuario
from schemas.usuario import UsuarioSchema, LoginSchema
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