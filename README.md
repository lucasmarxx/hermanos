## Projeto SaaS Barbearia _HERMANOS_

Backend REST para gestão de barbearia: atendimentos, controle de estoque, caixa, comissões e dashboard (gerente).

## Sobre

API construída com **FastAPI + SQLAlchemy** para resolver o dia a dia de uma barbearia:

- **Atendimentos** (comandas, adição de serviços e produtos, finalização)
- **Estoque** (produtos, reposição, histórico de movimentação, alerta de estoque baixo/acabando)
- **Caixa** (fechamento do dia/período)
- **Comissões** (cálculo automático por barbeiro, pagamento, histórico)
- **Dashboard** (faturamento, ranking, serviços mais vendidos) -> para análise gerencial

Esse sistema separa duas personas:
- **Admin (gerente)**: gerencia catálogo, estoque, vê relatórios e __paga__ comissões.
- **Barbeiro**: abre comandas, registra vendas e pode ver suas próprias comissões.

---
## Stack

| Camada | Tecnologia
|---|---|
| Framework | FastAPI |
| ORM | SQLAlchemy 2 |
| Banco | SQLite(produção via Volume) |
| Migrations | Alembic |
| Autenticação | JWT (python-jose) + bcrypt(pwdlib) |
| Testes | pytest + httpx2 |
| Deploy | Railway |

---


## Como rodar localmente

```bash
# 1. Clone o repositório
git clone https://github.com/seu-usuario/barbearia_hermanos.git
cd barbearia_hermanos

# 2. Crie o ambiente virtual
python -m venv .venv
source .venv/bin/activate         # Linux/Mac
# .venv\Scripts\activate          # Windows

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Configure as variáveis de ambiente
cp .env.example .env
# Edite o .env e preencha SECRET_KEY com uma string longa e aleatória

# 5. Rode as migrations
alembic upgrade head

# 6. Suba o servidor
uvicorn main:app --reload
## PRINCIPAIS ROTAS

- `POST /autenticacao/login`
- `GET /atendimentos/abertos`
- `GET /caixa/dia` (admin)