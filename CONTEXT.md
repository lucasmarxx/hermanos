# CONTEXT — Barbearia Hermanos

Documento de contexto e handoff do projeto. Atualizar sempre que uma decisão relevante for tomada.

## Visão geral
Sistema de gestão para barbearia em produção, usado diariamente por gerentes e barbeiros.
- API: FastAPI + SQLAlchemy (sync) + Alembic + PostgreSQL (Neon)
- Front barbeiro: HTML + Tailwind + JS vanilla (Cloudflare Pages)
- Painel gerente: Streamlit + Pandas + Plotly (Streamlit Cloud)
- Hospedagem: Render (API), Neon (DB), Cloudflare Pages (front), Streamlit Cloud (painel)

## Como rodar
1. `python -m venv .venv`
2. `.venv\Scripts\activate` (Windows)
3. `pip install -r requirements.txt`
4. Copiar `.env.example` para `.env` e preencher
5. `alembic upgrade head`
6. `uvicorn main:app --reload`

## Estrutura
- `main.py` — app FastAPI, CORS, exception handler, include routers
- `config.py` — variáveis de ambiente
- `database.py` — engine, Base, SessionLocal
- `dependencies.py` — `pegar_session`, `verificar_token`, `verificar_admin`
- `models/` — SQLAlchemy models (Usuario, Servico, Produto, Atendimento, ItemAtendimento, Comissao, MovimentoEstoque, Despesa)
- `rotas/` — routers FastAPI
- `schemas/` — Pydantic schemas
- `migrations/` — Alembic
- `frontend/` — HTML/JS do barbeiro
- `painel_gerente/` — app Streamlit do gerente
- `tests/` — pytest

## Decisões de negócio
- Comissão incide **apenas sobre serviços** (não sobre produtos). Exceção: venda avulsa comissiona o valor total.
- Snapshot de preço: `ItemAtendimento.preco_unitario` grava o preço no momento da venda. Mudança de catálogo não altera histórico.
- Retroativo: barbeiro pode lançar até 48h atrás, horário forçado para 12:00 (Brasília). Admin lança sem limite.
- Soft delete: Serviço e Produto nunca são deletados, só `ativo=False`.
- Comissão paga (`Comissao.pago=True`) não deve ser alterada por reabertura.
- Relatórios usam **dia Brasília** (`America/Sao_Paulo`), convertido para UTC no filtro.

## Decisões técnicas
- SQLAlchemy síncrono (não async).
- JWT com `sub` = id do usuário. **Não há claim de tipo (access vs refresh)** — dívida conhecida.
- Transações atômicas em fechamento de venda + baixa de estoque.
- `allow_origins=['*']` no CORS — revisar antes de produção multi-tenant.
- `Decimal` no banco/schemas; `float` na borda de alguns endpoints de relatório — padronizar.

## Pendências conhecidas (dívida técnica)
- 🔴 Migration `df31014f4581` ("adicionado observacao em atendimentos") dropa todas as tabelas no upgrade e não adiciona `observacao`. Schema de produção divergiu das migrations. Reconciliar na Fase C.
- 🔴 `ItemAtendimento` usa `__table__args__` (nome errado) e tem erro de aspas no `CheckConstraint` — constraint não existe no banco. Corrigir em A5.
- 🔴 `preco_custo` não era salvo via API — corrigido em A4.
- 🟡 `refresh_token` não é validado como tipo distinto; `/refresh` aceita access token. Implementar claim `type`.
- 🟡 Fuso horário: relatórios filtram por dia UTC, não Brasília. Corrigir em B5.
- 🟡 `custo_estoque` usa `preco_custo` atual, não o custo da época. Considerar snapshot no `MovimentoEstoque`.
- 🟡 `requirements.txt` mistura prod/dev/painel e tem `passlib` (não usado) + dois drivers Postgres (`psycopg` e `psycopg2`). Separar.
- 🟡 Testes cobrem pouca lógica (muitos só verificam 401). Expandir.
- 🟢 `caixa/custos` não retorna `id` da despesa — adicionado em A3 para permitir delete.
- 🟢 Confirmação de delete de despesa (dois cliques) — melhoria futura.

## Pedidos do gerente (status)
- [x] A1 — Nome do cliente salvo ao abrir comanda
- [x] A2 — Forma de pagamento na comissão
- [x] A3 — Apagar despesa (hard delete, admin)
- [x] A4 — `preco_custo` salvo via API
- [x] A6 — Validar `forma_pagamento` na venda avulsa
- [ ] B1 — Editar horário da comanda (UX + endpoint)
- [ ] B2 — Adicionar serviço a comanda aberta
- [ ] B3 — Reabrir comanda finalizada (bloquear se comissão paga)
- [ ] B4 — Avulso com modal (em vez de prompt)
- [ ] B5 — Resultado real (receita - comissões - custos - despesas)

## Visão de futuro (SaaS)
- Fase 0: estabilizar barbearia (atual)
- Fase 1: multi-tenant single-niche (barbearia/salão), billing, onboarding, infra paga
- Fase 2: multi-nicho (veterinário, pet shop) — só depois de clientes pagando
- Não começar multi-tenant sem entender o padrão (tenant_id + middleware + testes de isolamento)