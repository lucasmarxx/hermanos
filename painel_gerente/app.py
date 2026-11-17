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
    st.title('📊 Resumo do dia')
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
    st.title('🏆 Ranking de Barbeiros')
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

### TELA ALERTAS DE ESTOQUE

def tela_estoque():
    st.title('📦 Alertas de Estoque')
    st.caption('Produtos abaixo do estoque mínimo')

    r = requests.get(
        f'{API_URL}/produtos/alertas',
        headers=headers_autenticados(),
        timeout=10,
    )
    if r.status_code != 200:
        st.error(f'Erro ao carregar estoque: {r.json().get('detail', r.status_code)}')
        return

    produtos = r.json()

    if not produtos:
        st.success('Nenhum produto em alerta. Estoque saudável.')
        return

    st.warning(f'⚠️ {len(produtos)} produto(s) precisam de reposição.')

    for produto in produtos:
        col1, col2, col3 = st.columns([3, 2, 2])
        col1.markdown(f'**{produto['nome']}**')
        col2.metric('Estoque atual', produto['estoque_atual'])
        col3.metric('Mínimo', produto['estoque_minimo'])

### TELA COMISSÕES

def tela_comissoes():
    st.title('💰 Comissões')
    st.caption('Pagamento de comissões por barbeiro')

    #lista de barbeiros
    r = requests.get(
        f'{API_URL}/dashboard/ranking-barbeiros',
        headers=headers_autenticados(),
        timeout=10,
    )

    if r.status_code != 200:
        st.error(f'Erro ao carregar barbeiros: {r.json().get('detail', r.status_code)}')
        return

    barbeiros = r.json()

    if not barbeiros:
        st.info('Nenhum barbeiro com atendimentos no mês.')
        return

    for barbeiro in barbeiros:
        with st.expander(f'{barbeiro['barbeiro_nome']} - Faturado: R$ {barbeiro['total_faturado']:.2f}'):
            r_com = requests.get(
                f'{API_URL}/comissoes/barbeiro/{barbeiro['barbeiro_id']}',
                headers=headers_autenticados(),
                timeout=10,
            )
            if r_com.status_code != 200:
                st.error(f'Erro ao carregar comissões: {r_com.json().get('detail', r_com.status_code)}')
                continue

            dados = r_com.json()
            col1, col2, col3 = st.columns(3)
            col1.metric('Pendente', f'R$ {dados['total_pendente']:.2f}')
            col2.metric('Já Pago', f'R$ {dados['total_pago']:.2f}')
            col3.metric('Percentual', f'{dados['percentual']}%')

            if dados['total_pendente'] > 0:
                if st.button(
                    f'Pagar R$ {dados['total_pendente']:.2f} para {barbeiro['barbeiro_nome']}',
                    key=f'pagar_{barbeiro['barbeiro_id']}',
                ):
                    r_pagar = requests.post(
                        f'{API_URL}/comissoes/barbeiro/{barbeiro['barbeiro_id']}/pagar',
                        headers=headers_autenticados(),
                        timeout=10,
                    )
                    if r_pagar.status_code == 200:
                        st.success(f'{r_pagar.json()['qtd_paga']} comissões pagas!')
                        st.rerun()
                    else:
                        st.error(f'Erro ao pagar: {r_pagar.json().get('detail', r_pagar.status_code)}')
            
            else:
                st.success('Todas as comissões já foram pagas.')


### NAVEGAÇÃO

if not st.session_state.token:
    tela_login()
else:
    with st.sidebar:
        st.title('Hermanos')
        st.caption(f'{st.session_state.usuario}')
        st.divider()

        pagina = st.radio(
            'Navegação',
            ['📊 Resumo do Dia', '🏆 Ranking', '📦 Estoque', '💰 Comissões'],
            label_visibility='collapsed',
        )

        st.divider()
        if st.button('Sair', use_container_width=True):
            fazer_logout()
            st.rerun()

    if pagina == '📊 Resumo do Dia':
        tela_resumo()
    elif pagina == '🏆 Ranking':
        tela_ranking()
    elif pagina == '📦 Estoque':
        tela_estoque()
    elif pagina == '💰 Comissões':
        tela_comissoes()