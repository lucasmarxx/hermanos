from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from pwdlib import PasswordHash
from jose import jwt, JWTError

from database import SessionLocal
from models import Usuario
from config import SECRET_KEY, ALGORITHM


bcrypt_context = PasswordHash.recommended()
oauth2_schema = OAuth2PasswordBearer(tokenUrl='/autenticacao/login-form')

def pegar_session():
    session = SessionLocal()
    try: 
        yield session
    finally:
        session.close()

def verificar_token(
        token: str = Depends(oauth2_schema),
        session: Session = Depends(pegar_session)) -> Usuario: # typehint apontando para usuario
    try:
        dict = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        id_usuario = int(dict.get('sub'))
    except (JWTError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail='Token inválido ou expirado.')

    usuario = session.query(Usuario).filter(Usuario.id == id_usuario).first()
    if not usuario or not usuario.ativo:
        raise HTTPException(status_code=401, detail='Usuário inexistente ou inativo.')

    return usuario

def verificar_admin(usuario: Usuario = Depends(verificar_token)) -> Usuario: # typehint apontando para usuario
    if not usuario.admin:
        raise HTTPException(status_code=403, detail='Acesso restrito a administradores.')
    
    return usuario