from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from rotas.autenticacao import roteador_autenticacao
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

@app.get('/')
async def home():
    return {'nome': 'API da Barbearia Hermanos',
            'status': 'online',
            'docs': '/docs'
            }

