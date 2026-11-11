from pydantic import BaseModel, EmailStr, ConfigDict


class UsuarioSchema(BaseModel):
    nome: str
    email: EmailStr
    senha: str

class LoginSchema(BaseModel):
    email: EmailStr
    senha: str

class UsuarioResponseSchema(BaseModel):
    id: int
    nome: str
    email: EmailStr
    ativo: bool
    role: str

    model_config = ConfigDict(from_attributes = True)