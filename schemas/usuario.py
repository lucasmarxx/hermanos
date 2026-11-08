from pydantic import BaseModel, EmailStr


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

    class Config:
        from_attributes = True