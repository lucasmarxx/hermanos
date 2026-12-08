# 💈 Hermanos - Sistema de Gestão para Barbearia

![Python](https://img.shields.io/badge/Python-3.12-blue?style=for-the-badge&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?style=for-the-badge&logo=fastapi)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?style=for-the-badge&logo=postgresql)
![React](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit)

Um sistema Full Stack completo desenvolvido do zero para resolver os problemas reais de gestão de uma barbearia. O projeto está **em produção** e é utilizado diariamente por gerentes e barbeiros.

🔗 **Links do Projeto:**
- [App do Barbeiro (Produção)](https://hermanos.servico-app.workers.dev/)
- [Painel do Gerente (Produção)](https://hermanos-painel.streamlit.app/) *(coloque o link real do seu Streamlit aqui)*
- [Documentação da API (Swagger)](https://hermanos-api.onrender.com/docs)

---

## O Desafio
A barbearia gerenciava seus atendimentos, comissões e estoque de bebidas de forma manual (caderno e WhatsApp). O objetivo era criar um sistema rápido, seguro e que funcionasse tanto no celular do barbeiro (com as mãos ocupadas) quanto no PC do gerente (para análise de dados).

## 🛠️ Arquitetura e Stack
O sistema foi construído visando **custo zero de hospedagem** e alta disponibilidade.

| Camada | Tecnologia | Hospedagem |
| :--- | :--- | :--- |
| **Backend (API)** | Python, FastAPI, SQLAlchemy, Alembic | Render |
| **Banco de Dados** | PostgreSQL | Neon (Serverless) |
| **Frontend** | HTML5, Tailwind CSS, JavaScript (Vanilla) | Cloudflare Pages |
| **Dashboard** | Python, Streamlit, Pandas, Plotly | Streamlit Cloud |

---

## ⚙️ Funcionalidades Principais

### 📱 Para o Barbeiro
- **Comanda Rápida:** Abertura de comanda e lançamento de serviços/produtos em poucos cliques.
- **Controle de Estoque em Tempo Real:** Baixa automática de bebidas ao adicionar na comanda.
- **Lançamento Retroativo:** Correção de atendimentos esquecidos (com limite de segurança de 48h).
- **Fechamento e Comissões:** Interface simples para finalizar a conta (PIX, Dinheiro, etc.).

### 💻 Para o Gerente
- **Dashboard Financeiro:** Faturamento diário/mensal, lucro e comissões.
- **Gestão de Catálogo:** Cadastro de serviços (cortes) e produtos (bebidas) sem precisar de suporte técnico.
- **Controle de Custos:** Relatório de gastos com reposição de estoque.
- **Lançamento Manual:** Possibilidade de o gerente lançar atendimentos retroativos sem limites de data.
- **Auditoria:** Histórico detalhado com rastreio de todas as ações.

---

## Decisões Técnicas

- **Transações Atômicas:** O fechamento de uma venda de produto e a baixa no estoque ocorrem em uma única transação. Se algo falhar, nada é salvo.
- **Snapshot de Preços:** O preço do serviço é gravado no momento da venda. Se o gerente mudar a tabela de preços amanhã, o histórico financeiro de ontem não será alterado.
- **Segurança e RBAC:** Autenticação via JWT com controle de permissões (Role-Based Access Control). O barbeiro não acessa o painel do gerente.
- **Otimização de Performance:** Uso de `@st.cache_data` no Streamlit e tratamento complexo de fusos horários (UTC x Brasília).

---

## Como rodar o projeto localmente

1. Clone o repositório
2. Crie o ambiente virtual: `python -m venv .venv`
3. Ative o ambiente: `.venv\Scripts\activate` (Windows)
4. Instale as dependências: `pip install -r requirements.txt`
5. Configure o `.env` baseado no `.env.example`
6. Rode as migrações: `alembic upgrade head`
7. Inicie a API: `uvicorn main:app --reload`

---
*Desenvolvido por [Lucas do Vale Marques](https://github.com/lucasmarxx)*
uvicorn main:app --reload
## PRINCIPAIS ROTAS

- `POST /autenticacao/login`
- `GET /atendimentos/abertos`
- `GET /caixa/dia` (admin)
