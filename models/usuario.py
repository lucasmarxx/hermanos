from sqlalchemy import Column, Integer, String, Boolean

from database import Base

class Usuario(Base):
    __tablename__ = 'usuarios'

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    senha = Column(String, nullable=False)
    ativo = Column(Boolean, default=True, nullable=False)
    role = Column(String, default='barbeiro', nullable=False)  # admin | barbeiro

    @property
    def admin(self) -> bool:
        return self.role == 'admin'