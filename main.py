from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from rotas.autenticacao import roteador_autenticacao

app = FastAPI(title = 'Barbearia API', version = '0.1.0')
