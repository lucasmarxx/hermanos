from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from rotas.atendimentos import roteador_atendimentos
from rotas.autenticacao import roteador_autenticacao
from rotas.caixa import roteador_caixa
from rotas.comissoes import roteador_comissoes
from rotas.dashboard import roteador_dashboard
from rotas.produtos import roteador_produtos
from rotas.servicos import roteador_servicos



app = FastAPI(title = 'Barbearia API', version = '0.1.0')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'], # quando em produção, trocar pelo domínio do frontend
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(roteador_autenticacao)
app.include_router(roteador_servicos)
app.include_router(roteador_produtos)
app.include_router(roteador_atendimentos)
app.include_router(roteador_caixa)
app.include_router(roteador_comissoes)
app.include_router(roteador_dashboard)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    print(f'ERRO NA ROTA {request.url.path}: {exc}')
    return JSONResponse(status_code=500, content={'detail': 'Erro Interno'})

@app.get('/')
async def home():
    return {'nome': 'API da Barbearia Hermanos',
            'status': 'online',
            'docs': '/docs'
            }