import streamlit as st
import requests

from datetime import datetime, date

### CONFIG

st.set_page_config(
    page_title = 'Painel Gerente - Barbearia Hermanos',
    page_icon = "💈",
    layout = 'wide',
)

### URL DA API - trocar para railway quando for p/ producao
API_URL = st.secrets.get('API_URL', 'http://localhost:8000')

### SESSAO (LOGIN)

if 'token' not in st.session_state:
    st.session_state.token = None
if 'usuario' not in st.session_state:
    st.session_state.usuario = None


def headers_autenticados():
    return {'Authorization': f'Bearer {st.session_state.token}'}

def fazer_login(email: str, senha: str):
    try:
        r = requests.post(
            f'{API_URL}/autenticacao/login',
            json = {'email': email, 'senha': senha},
            timeout = 10,
        )
        if r.status_code == 200:
            dados = r.json()
            st.session_state.token = dados['access_token']
            st.session_state.usuario = email
            return True, 'Login realizado com sucesso'
        else:
            return False, r.json().get('detail', 'Credenciais inválidas.')

    except requests.exceptions.ConnectionError:
        return False, f'Não foi possível conectar à API em {API_URL}.'
    except Exception as e:
        return False, f'Erro inesperado: {e}'

def fazer_logout():
    st.session_state.token = None
    st.session_state.usuario = None

### TELA DE LOGIN

def tela_login():
    st.title('💈 Barbearia Hermanos')
    st.subheader('Painel do Gerente')
    st.divider()

    col1, col2, col3 = st.columns([1, 2, 3])
    with col2:
        with st.form('form_login'):
            email = st.text_input('Email', placeholder='admin@barbearia.com')
            senha = st.text_input('Senha', type = 'password', placeholder='********')
            submitted = st.form_submit_button('Entrar', use_container_width=True)

            if submitted:
                sucesso, mensagem = fazer_login(email, senha)
                if sucesso:
                    st.success(mensagem)
                    st.rerun()
                else:
                    st.error(mensagem)

        st.caption(f'API: {API_URL}')


### TELA: RESUMO DO DIA

def tela_resumo():
    st.title('Resumo do dia')
    st.caption(f'Data: {date.today().strftime('%d/%m/%Y')}')

    ### DASHBOARD RESUMO
    r = requests.get(f'{API_URL}/dashboard/resumo', headers=headers_autenticados(), timeout=10)

    if r.status_code != 200:
        st.error(f'Erro ao carregar resumo: {r.json().get('detail', r.status_code)}')
        return

    dados = r.json()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric('Faturamento Hoje', f'R$ {dados['faturamento_hoje']:.2f}')
    col2.metric('Faturamento Mês', f'R$ {dados['faturamento_mes']:.2f}')
    col3.metric('Atendimentos Hoje', dados['atendimentos_hoje'])
    col4.metric('Comandas Abertas', dados['comandas_abertas'])

    st.divider()

    ## CAIXA DO DIA

    st.subheader('Caixa do Dia')
    r = requests.get(f'{API_URL}/caixa/dia', headers=headers_autenticados(), timeout=10)
    if r.status_code != 200:
        st.error(f'Erro ao carregar caixa: {r.json().get('detail', r.status_code)}')
        return

    caixa = r.json()

    col1, col2 = st.columns(2)
    with col1:
        st.metric('Total Recebido', f'R$ {caixa['total_recebido']:.2f}')
        st.metric('Comissões a pagar', f'R$ {caixa['total_comissoes']:.2f}')

    with col2:
        st.metric('Lucro da Loja', f'R$ {caixa['lucro_loja']:.2f}')
        st.metric('Atendimentos Finalizados', caixa['qtd_atendimentos'])

    st.subheader('Por Forma de Pagamento')
    formas = caixa.get('por_forma_pagamento', {})

    if formas:
        cols = st.columns(len(formas))
        for col, (forma, valor) in zip(cols, formas.items()):
            col.metric(forma.capitalize(), f'R$ {valor:.2f}')

### TELA RANKING DE BARBEIROS

def tela_ranking():
    st.title('Ranking de Barbeiros')
    st.caption('Faturamento do mês atual')

    r = requests.get(
        f'{API_URL}/dashboard/ranking-barbeiros',
        headers=headers_autenticados(),
        timeout=10,
    )

    if r.status_code != 200:
        st.error(f'Erro ao carregar ranking: {r.json().get('detail', r.status_code)}')
        return

    ranking = r.json()

    if not ranking:
        st.info('Nenhum atendimento finalizado no mês ainda.')
        return

    ### TABELA

    for i, item in enumerate(ranking, start=1):
        medalha = '🥇' if i == 1 else '🥈' if i == 2 else '🥉' if i == 3 else f'{i}º'
        col1, col2, col3, col4 = st.columns([1, 3, 2, 2])
        col1.markdown(f'### {medalha}')
        col2.markdown(f'**{item['barbeiro_nome']}**')
        col3.metric('Atendimentos', item['qtd_atendimentos'])
        col4.metric('Faturado', f'R${item['total_faturado']:.2f}')
        st.divider()