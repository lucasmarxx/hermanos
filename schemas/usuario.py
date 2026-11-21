from pydantic import BaseModel, ConfigDict, EmailStr


class UsuarioSchema(BaseModel):
    nome: str
    email: EmailStr
    senha: str

class LoginSchema(BaseModel):
    email: EmailStr
    senha: str

class MensagemResponseSchema(BaseModel):
    mensagem: str

class UsuarioResponseSchema(BaseModel):
    id: int
    nome: str
    email: EmailStr
    ativo: bool
    role: str

    model_config = ConfigDict(from_attributes = True)