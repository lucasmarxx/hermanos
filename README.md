## Projeto SaaS barbearia -> INTEIRO

## Stack
FastAPI - SQLAlchemy - SQLite - Alembic - JWT

## Como rodar

1. `python -m venv .venv && source .venv/bin/activate`
2. `pip install -r requirements.txt`
3. Copie `.env.example` para `.env` e preencha `SECRET_KEY`
4. `alembic upgrade head`
5. `uvicorn main:app --reload`

Acesse: `http://localhost:8000/docs`.

## ROLES
- `admin`: gerente que vê tudo
- `barbeiro`: registra atendimentos, vê as próprias comissões e histórico

## PRINCIPAIS ROTAS

- `POST /autenticacao/login`
- `GET /atendimentos/abertos`
- `POST /caixa/dia` (admin)