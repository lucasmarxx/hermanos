import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import zoneinfo
import datetime
import time

### CONFIG

st.set_page_config(
    page_title = 'Painel Gerente - Barbearia Hermanos',
    page_icon = "💈",
    layout = 'wide',
)
st.markdown(
    """
    <style>
        div[data-testid="stStatusWidget"] {
            visibility: hidden;
            height: 0%;
            position: fixed;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

### URL DA API - trocar para railway quando for p/ producao
API_URL = st.secrets.get('API_URL', 'http://localhost:8000')

try:
    requests.get(API_URL, timeout=60)
except:
    pass
### SESSAO (LOGIN)

if 'token' not in st.session_state:
    st.session_state.token = None
if 'usuario' not in st.session_state:
    st.session_state.usuario = None


def headers_autenticados():
    return {'Authorization': f'Bearer {st.session_state.token}'}

def fazer_login(email: str, senha: str):
    t0 = time.time()
    try:
        r = requests.post(
            f'{API_URL}/autenticacao/login',
            json = {'email': email, 'senha': senha},
            timeout = 60,
        )
        if r.status_code == 200:
            dados = r.json()
            st.session_state.token = dados['access_token']
            st.session_state.usuario = email
            print(f"[DEBUG] Login API levou {time.time() - t0:.2f}s")
            return True, 'Login realizado com sucesso'
        else:
            print(f"[DEBUG] Login falhou em {time.time() - t0:.2f}s")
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
    t0 = time.time()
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

    print(f"[DEBUG] tela_login levou {time.time() - t0:.2f}s")
        # st.caption(f'API: {API_URL}')  ## não necessário.

### funções de busca com cache (para o painel ser mais agil)
@st.cache_data(ttl=60)
def buscar_resultado(inicio_str, fim_str):
    r = requests.get(
        f'{API_URL}/caixa/resultado?inicio={inicio_str}&fim={fim_str}',
        headers=headers_autenticados(),
        timeout=60,
    )
    if r.status_code == 200:
        return r.json()
    return None

@st.cache_data(ttl=60)
def buscar_resumo_e_caixa(inicio_str, fim_str):
    # buscar dados do periodo
    r_periodo = requests.get(f'{API_URL}/caixa/periodo?inicio={inicio_str}&fim={fim_str}', headers=headers_autenticados(), timeout=60)

    # buscar dados do grafico
    r_grafico = requests.get(f'{API_URL}/caixa/grafico?inicio={inicio_str}&fim={fim_str}', headers=headers_autenticados(), timeout=60)

    # buscar estoque completo
    r_estoque = requests.get(f'{API_URL}/produtos/', headers=headers_autenticados(), timeout=60)

    return {
        'caixa': r_periodo.json() if r_periodo.status_code == 200 else None,
        'grafico': r_grafico.json() if r_grafico.status_code == 200 else None,
        'estoque': r_estoque.json() if r_estoque.status_code == 200 else None
    }

@st.cache_data(ttl=60)
def buscar_custos(inicio_str, fim_str):
    r = requests.get(f"{API_URL}/caixa/custos?inicio={inicio_str}&fim={fim_str}", headers=headers_autenticados())
    if r.status_code == 200:
        return r.json()
    return None

@st.cache_data(ttl=60)
def buscar_historico():
    r = requests.get(f'{API_URL}/atendimentos/historico', headers=headers_autenticados(), timeout=60)
    if r.status_code == 200:
        return r.json()
    return None

### TELA: HISTORICO
def tela_historico():
    t0 = time.time()
    st.title('Histórico de Atendimentos')

    atendimentos = buscar_historico()
    
    if atendimentos is None:
        st.error(f'Erro ao carregar histórico.')
        return

    if not atendimentos:
        st.info('Nenhum atendimento encontrado.')
        return

    agrupado_por_mes = {}

    fuso_brasilia = zoneinfo.ZoneInfo('America/Sao_Paulo')
    meses_pt = ['', 'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto',
                'Setembro', 'Outubro', 'Novembro', 'Dezembro']

    # 1. PRIMEIRO LAÇO: Apenas agrupa os dados (sem desenhar na tela)
    for a in atendimentos:
        dt_utc = datetime.datetime.fromisoformat(a['data_fechamento'].replace('Z', '+00:00'))
        if dt_utc.tzinfo is None:
            dt_utc = dt_utc.replace(tzinfo=datetime.timezone.utc)

        dt_local = dt_utc.astimezone(fuso_brasilia)
        chave_ordenacao = f'{dt_local.year}-{dt_local.month:02d}'

        if chave_ordenacao not in agrupado_por_mes:
            agrupado_por_mes[chave_ordenacao] = []

        agrupado_por_mes[chave_ordenacao].append(a)

    # 2. SEGUNDO LAÇO: Desenha as caixas (FORA do laço de cima)
    chaves_ordenadas = sorted(agrupado_por_mes.keys(), reverse=True)
    
    for chave in chaves_ordenadas:
        lista_atendimentos = agrupado_por_mes[chave]

        # Conversão da chave de volta para nome bonito, (2026-12) => dezembro/2026
        ano, mes = chave.split('-')
        nome_mes_bonito = f'{meses_pt[int(mes)]}/{ano}'

        total_mes = sum(float(atend['total']) for atend in lista_atendimentos)

        with st.expander(f'🗓️ {nome_mes_bonito} (Faturamento: R$ {total_mes:.2f} | {len(lista_atendimentos)} atendimentos)', expanded=False):
            
            for a in lista_atendimentos:
                dt_utc_atend = datetime.datetime.fromisoformat(a['data_fechamento'].replace('Z', '+00:00'))

                if dt_utc_atend.tzinfo is None:
                    dt_utc_atend = dt_utc_atend.replace(tzinfo=datetime.timezone.utc)
                    
                dt_local_atend = dt_utc_atend.astimezone(fuso_brasilia)
                dt_formatada = dt_local_atend.strftime('%d/%m/%Y às %H:%M')

                tem_servico = any(item['tipo'] == 'SERVICO' for item in a['itens'])
                icone = "✂️" if tem_servico else "🥤"

                obs = a.get('observacao') or ''
                is_retroativo = '[RETROATIVO]' in obs
                is_admin = '[ADMIN]' in obs

                alerta = ' ⚠️' if is_retroativo else (' 👑' if is_admin else '')
                titulo = f'{icone}{alerta} {dt_formatada} - {a.get("cliente_nome") or "Cliente Avulso"}'

                with st.expander(titulo):
                    st.write(f'**Barbeiro ID:** {a["barbeiro_id"]}')
                    st.write(f'**Total:** R${float(a["total"]):.2f}')
                    st.write(f'**Forma de Pagamento:** {a["forma_pagamento"]}')

                    if obs:
                        texto_limpo = obs.replace('[RETROATIVO]', '').replace('[ADMIN]', '').strip()
                        st.warning(f'Justificativa: {texto_limpo}')

                    st.markdown('**Itens:**')
                    for item in a['itens']:
                        nome_item = item.get('nome') or ('Serviço' if item['tipo'] == 'SERVICO' else 'Produto')
                        st.write(f'- {item["quantidade"]}x {nome_item} (R$ {float(item["preco_unitario"]):.2f})')
    print(f"[DEBUG] tela_historico levou {time.time() - t0:.2f}s")

### TELA: RESUMO DO DIA

def tela_resumo():
    t0 = time.time()
    st.title("📊 Resumo Financeiro")
    
    col1, col2 = st.columns(2)
    with col1:
        inicio = st.date_input("Data Inicial", datetime.date.today() - datetime.timedelta(days=7))
    with col2:
        fim = st.date_input("Data Final", datetime.date.today())

    if inicio > fim:
        st.error("A data inicial deve ser anterior à final.")
        return

    inicio_str = inicio.strftime("%Y-%m-%d")
    fim_str = fim.strftime("%Y-%m-%d")

    # 👇 Usando a função com cache (muito mais rápido!)
    dados = buscar_resumo_e_caixa(inicio_str, fim_str)
    
    if not dados["caixa"]:
        st.error("Erro ao carregar dados do período.")
        return

    caixa = dados["caixa"]
    
    resultado = buscar_resultado(inicio_str, fim_str)

    if resultado:
        atual = resultado['atual']
        anterior = resultado['anterior']
        var_rec = resultado['variacao_receita_pct']
        var_res = resultado['variacao_resultado_pct']

        st.subheader("💵 Resultado Real do Período")

        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric(
            "Receita Bruta",
            f"R$ {atual['receita_bruta']:.2f}",
            delta=f"{var_rec:+.1f}% vs. anterior" if var_rec is not None else None,
        )
        col2.metric("Comissões", f"R$ {atual['comissoes']:.2f}")
        col3.metric("Custo Estoque", f"R$ {atual['custo_estoque']:.2f}")
        col4.metric("Despesas", f"R$ {atual['despesas_operacionais']:.2f}")
        col5.metric(
            "Resultado Líquido",
            f"R$ {atual['resultado_liquido']:.2f}",
            delta=f"{var_res:+.1f}% vs. anterior" if var_res is not None else None,
        )

        # Leitura automática (regras simples)
        leituras = []
        if var_rec is not None:
            if var_rec >= 5:
                leituras.append(f"📈 A receita subiu {var_rec:.1f}% em relação ao período anterior.")
            elif var_rec <= -5:
                leituras.append(f"📉 A receita caiu {abs(var_rec):.1f}% em relação ao período anterior.")
            else:
                leituras.append("➡️ A receita ficou estável em relação ao período anterior.")
        if resultado['break_even'] is not None:
            be = resultado['break_even']
            if atual['receita_bruta'] >= be:
                leituras.append(f"✅ A receita cobriu o ponto de equilíbrio (R$ {be:.2f}).")
            else:
                leituras.append(f"⚠️ A receita ficou abaixo do ponto de equilíbrio (R$ {be:.2f}). Faltaram R$ {be - atual['receita_bruta']:.2f}.")
        if atual['resultado_liquido'] < 0:
            leituras.append("🔴 O período fechou no prejuízo.")
        elif atual['resultado_liquido'] > 0:
            leituras.append("🟢 O período fechou com lucro.")

        for l in leituras:
            st.write(l)

        with st.expander("Ver comparativo com período anterior"):
            st.write(f"Período anterior: {resultado['periodo']['anterior_inicio']} a {resultado['periodo']['anterior_fim']}")
            st.table([
            {"Métrica": "Receita Bruta", "Atual": f"R$ {atual['receita_bruta']:.2f}", "Anterior": f"R$ {anterior['receita_bruta']:.2f}"},
            {"Métrica": "Comissões", "Atual": f"R$ {atual['comissoes']:.2f}", "Anterior": f"R$ {anterior['comissoes']:.2f}"},
            {"Métrica": "Custo Estoque", "Atual": f"R$ {atual['custo_estoque']:.2f}", "Anterior": f"R$ {anterior['custo_estoque']:.2f}"},
            {"Métrica": "Despesas", "Atual": f"R$ {atual['despesas_operacionais']:.2f}", "Anterior": f"R$ {anterior['despesas_operacionais']:.2f}"},
            {"Métrica": "Resultado Líquido", "Atual": f"R$ {atual['resultado_liquido']:.2f}", "Anterior": f"R$ {anterior['resultado_liquido']:.2f}"},
        ])
    
    # Gráfico
    st.subheader("📈 Faturamento por Dia")
    if dados["grafico"] and len(dados["grafico"]) > 0:
        df = pd.DataFrame(dados["grafico"])
        df['total'] = df['total'].astype(float)
        fig = px.bar(df, x='data', y='total', text='total', labels={'data': 'Data', 'total': 'Faturamento (R$)'}, color_discrete_sequence=['#EAB308'])
        fig.update_xaxes(type='category')
        fig.update_traces(texttemplate='R$ %{text:.2f}', textposition='outside')
        fig.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', font_color='white')
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Nenhum faturamento no período selecionado.")

    # Formas de pagamento
    st.subheader("Por Forma de Pagamento")
    formas = caixa.get("por_forma_pagamento", {})
    if formas:
        st.table([{"Forma": k.capitalize(), "Valor": f"R$ {float(v):.2f}"} for k, v in formas.items()])
        
    # Estoque Completo
    st.divider()
    st.subheader("📦 Estoque Atual (Todos os Produtos)")
    if dados["estoque"]:
        st.dataframe(
            [{"Produto": p["nome"], "Estoque": p["estoque_atual"], "Mínimo": p["estoque_minimo"], "Preço Venda": f"R$ {float(p['preco_venda']):.2f}"} for p in dados["estoque"]],
            use_container_width=True
        )
    print(f"[DEBUG] tela_resumo levou {time.time() - t0:.2f}s")


### TELA LANÇAMENTO MANUAL
def tela_lancamento_manual():
    t0 = time.time()
    st.title('📝 Lançamento Manual (Gerente)')
    st.info('Use esta tela para lançar atendimentos esquecidos ou corrigir erros.')

    #1- busca barbeiro
    r_usuarios = requests.get(f'{API_URL}/usuarios/', headers=headers_autenticados())
    if r_usuarios.status_code != 200:
        st.error('Erro ao carregar lista de barbeiros.')
        return

    barbeiros = r_usuarios.json()
    mapa_barbeiros = {b['nome']: b['id'] for b in barbeiros}

    #2- formulario principal
    with st.form('form_lancamento_admin'):
        col1, col2, col3 = st.columns(3)
        with col1:
            barbeiro_nome = st.selectbox('Barbeiro', list(mapa_barbeiros.keys()))
        with col2:
            data_lanc = st.date_input('Data do Atendimento')
        with col3:
            hora_lanc = st.time_input('Hora do Atendimento')

        forma_pagamento = st.selectbox('Forma de Pagamento', ['DINHEIRO', 'PIX', 'DEBITO', 'CREDITO'])
        observacao = st.text_input('Observação (Justificativa)', value='Correção de lançamento')

        st.subheader('Itens do Atendimento')

        ## Para simplificar, é permitido lançar 1 serviço e 1 produto por vez
        ## se precisar de mais, pode lançar de novo
        col_serv, col_prod = st.columns(2)

        with col_serv:
            r_servicos = requests.get(f'{API_URL}/servicos/', headers=headers_autenticados())
            servicos = r_servicos.json() if r_servicos.status_code == 200 else []
            servico_selecionado = st.selectbox('Serviço (opcional)', ['Nenhum'] + [s['nome'] for s in servicos])

        with col_prod:
            r_produtos = requests.get(f'{API_URL}/produtos/', headers=headers_autenticados())
            produtos = r_produtos.json() if r_produtos.status_code == 200 else []
            produto_selecionado = st.selectbox('Produto (opcional)', ['Nenhum'] + [p['nome'] for p in produtos])

        submit = st.form_submit_button('Salvar Lançamento', use_container_width=True)

    if submit:
        itens = []

        if servico_selecionado != 'Nenhum':
            servico_id = next(s['id'] for s in servicos if s['nome'] == servico_selecionado)
            itens.append({'tipo': 'SERVICO', 'item_id': servico_id, 'quantidade': 1})

        if produto_selecionado != 'Nenhum':
            produto_id = next(p['id'] for p in produtos if p['nome'] == produto_selecionado)
            itens.append({'tipo': 'PRODUTO', 'item_id': produto_id, 'quantidade': 1})

        if not itens:
            st.warning('Selecione pelo menos um serviço ou produto.')
            return

        ## monta data completa
        data_hora_str = f'{data_lanc.strftime("%d/%m/%Y")} {hora_lanc.strftime("%H:%M")}'

        payload = {
            'barbeiro_id': mapa_barbeiros[barbeiro_nome],
            'data_hora': data_hora_str,
            'forma_pagamento': forma_pagamento,
            'observacao': observacao,
            'itens': itens
        }

        resposta = requests.post(
            f'{API_URL}/atendimentos/admin-lancamento',
            json = payload,
            headers=headers_autenticados()
        )

        if resposta.status_code == 200:
            st.success('✅ Lançamento realizado com sucesso!')
            st.cache_data.clear()

        else:
            st.error(f'Erro: {resposta.json().get("detail")}')
    print(f"[DEBUG] tela_lancamento_manual levou {time.time() - t0:.2f}s")

### TELA CUSTOS
def tela_custos():
    t0 = time.time()
    st.title("Relatório de Custos e Despesas")

    col1, col2 = st.columns(2)
    with col1:
        inicio = st.date_input('Data Inicial', datetime.date.today().replace(day=1))
    with col2:
        fim = st.date_input('Data Final', datetime.date.today())

    if inicio > fim:
        st.error('Data inicial maior que a data final.')
        return

    inicio_str = inicio.strftime('%Y-%m-%d')
    fim_str = fim.strftime('%Y-%m-%d')

    dados = buscar_custos(inicio_str, fim_str)

    if dados is None:
        st.error('Erro ao carregar custos. Verifique a conexão com a API.')
        return

    # ==========================================
    # CARDS DE RESUMO
    # ==========================================
    col1, col2, col3 = st.columns(3)
    col1.metric('Custo de Estoque (Reposição)', f'R$ {dados["total_custo_estoque"]:.2f}')
    col2.metric('Despesas Operacionais', f'R$ {dados["total_despesas_operacionais"]:.2f}')
    col3.metric('Custo Total (Saída de Caixa)', f'R$ {dados["total_geral"]:.2f}', delta_color="inverse")

    st.divider()

    # ==========================================
    # FORMULÁRIO DE NOVA DESPESA
    # ==========================================
    with st.expander("➕ Lançar Nova Despesa Operacional (Material, Luz, Aluguel, etc)"):
        with st.form("form_despesa"):
            desc = st.text_input("Descrição (Ex: Compra de tesouras)")
            cat = st.selectbox("Categoria", ["Material", "Aluguel", "Luz/Água", "Manutenção", "Marketing", "Outros"])
            valor = st.number_input("Valor (R$)", min_value=1.0, step=10.0, format="%.2f")
            data_desp = st.date_input("Data da despesa")
            
            if st.form_submit_button("Salvar Despesa"):
                payload = {
                    "descricao": desc, 
                    "categoria": cat, 
                    "valor": valor,
                    "data_despesa": data_desp.isoformat() + "T12:00:00" # Meio-dia para evitar fuso
                }
                r = requests.post(f"{API_URL}/caixa/despesas", json=payload, headers=headers_autenticados())
                if r.status_code == 200:
                    st.success("Despesa lançada com sucesso!")
                    st.cache_data.clear()
                    st.rerun()
                else:
                    st.error(f"Erro: {r.json().get('detail')}")

    st.divider()

    # ==========================================
    # HISTÓRICO (Duas abas: Estoque e Despesas)
    # ==========================================
    st.subheader("Histórico Detalhado")
    
    tab1, tab2 = st.tabs(["📦 Reposições de Estoque", "🧾 Despesas Operacionais"])
    
    with tab1:
        if dados['detalhes_estoque']:
            st.table([
                {
                    'Data': d['data'],
                    'Produto': d['produto'],
                    'Qtd': d['quantidade'],
                    'Custo Unitário': f'R$ {d["custo_unitario"]:.2f}',
                    'Custo Total': f'R$ {d["custo_total"]:.2f}'
                } for d in dados['detalhes_estoque']
            ])
        else:
            st.info('Nenhuma reposição de estoque no período.')

    with tab2:
        if dados['detalhes_despesas']:
            for d in dados['detalhes_despesas']:
                col1, col2, col3, col4, col5 = st.columns([2, 3, 2, 2, 1])
                col1.write(d['data'])
                col2.write(d['descricao'])
                col3.write(d['categoria'])
                col4.write(f'R$ {d["valor"]:.2f}')
                if col5.button('🗑️', key=f'del_desp_{d["id"]}'):
                    r = requests.delete(f'{API_URL}/caixa/despesas/{d["id"]}', headers=headers_autenticados())

                    if r.status_code == 200:
                        st.success('Despesa apagada.')
                        st.cache_data.clear()
                        st.rerun()
                    else:
                        st.error(f'Erro: {r.json().get("detail")}')
        else:
            st.info('Nenhuma despesa operacional registrada no período.')
    print(f"[DEBUG] tela_custos levou {time.time() - t0:.2f}s")
### TELA RANKING DE BARBEIROS

def tela_ranking():
    t0 = time.time()
    st.title('Ranking de Barbeiros')
    st.caption('Faturamento do mês atual')

    r = requests.get(
        f'{API_URL}/dashboard/ranking-barbeiros',
        headers=headers_autenticados(),
        timeout=60,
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

    print(f"[DEBUG] tela_ranking levou {time.time() - t0:.2f}s")
### TELA ALERTAS DE ESTOQUE

def tela_estoque():
    t0 = time.time()
    st.title("💈 Estoque & Serviços")
    
    # 1. Pega as datas de hoje
    hoje = datetime.date.today()
    inicio_str = hoje.strftime("%Y-%m-%d")
    fim_str = hoje.strftime("%Y-%m-%d")
    
    # 2. Busca os dados usando a função com cache
    dados = buscar_resumo_e_caixa(inicio_str, fim_str)
    
    # Pega a lista de produtos (se não houver, vira uma lista vazia)
    produtos = dados.get("estoque") if dados else []
    if not produtos:
        produtos = []
    
    # 3. Tabela de produtos (só mostra a tabela se tiver produtos)
    if len(produtos) > 0:
        st.subheader("Produtos Cadastrados")
        st.dataframe(
            [{"Produto": p["nome"], "Estoque": p["estoque_atual"], "Mínimo": p["estoque_minimo"], "Preço Venda": f"R$ {float(p['preco_venda']):.2f}"} for p in produtos],
            use_container_width=True
        )
    else:
        st.info("Nenhum produto cadastrado no sistema. Use o formulário abaixo para adicionar o primeiro!")

    st.divider()
    st.header("⚙️ Gerenciamento")
    # Formulário de Cadastrar SERVIÇO
    st.subheader("✂️ Cadastrar Serviço")
    with st.form("form_novo_servico"):
        nome_servico = st.text_input("Nome do Serviço (Ex: Corte Degradê)")
        preco_servico = st.number_input("Preço (R$)", min_value=1.0, step=1.0, format="%.2f")
        submit_servico = st.form_submit_button("Adicionar Serviço", use_container_width=True)

        if submit_servico and nome_servico:
            resposta = requests.post(
                f"{API_URL}/servicos/",
                json={"nome": nome_servico, "preco": preco_servico},
                headers=headers_autenticados(),
                timeout=60
            )
            if resposta.status_code == 200:
                st.success("Serviço cadastrado com sucesso!")
                st.cache_data.clear()
                st.rerun()
            else:
                st.error(f"Erro: {resposta.json().get('detail')}")
    
    st.divider() # Linha separadora entre serviço e produto
    # 4. Formulário de Cadastrar Produto (que você recortou do Resumo)
    st.subheader("🥤 Cadastrar Produto")
    with st.form("form_novo_produto"):
        nome_produto = st.text_input("Nome do Produto (Ex: Coca-Cola Lata)")
        
        c1, c2 = st.columns(2)
        with c1:
            preco_custo = st.number_input("Custo (R$)", min_value=0.0, step=1.0, format="%.2f")
        with c2:
            preco_venda = st.number_input("Venda (R$)", min_value=1.0, step=1.0, format="%.2f")
        
        c3, c4 = st.columns(2)
        with c3:
            estoque_inicial = st.number_input("Estoque Inicial", min_value=0, step=1)
        with c4:
            estoque_minimo = st.number_input("Estoque Mínimo", min_value=1, step=1, value=3)
        
        submit_produto = st.form_submit_button("Adicionar Produto", use_container_width=True)

        if submit_produto and nome_produto:
            resposta = requests.post(
                f"{API_URL}/produtos/",
                json={
                    "nome": nome_produto, 
                    "preco_custo": preco_custo, 
                    "preco_venda": preco_venda, 
                    "estoque_atual": estoque_inicial,
                    "estoque_minimo": estoque_minimo
                },
                headers=headers_autenticados(),
                timeout=60
            )
            if resposta.status_code == 200:
                st.success("Produto cadastrado com sucesso!")
                st.cache_data.clear()
                st.rerun()
            else:
                st.error(f"Erro: {resposta.json().get('detail')}")

    # 5. Formulário de Repor Estoque (que você recortou do Resumo)
    st.divider()
    st.subheader("📦 Repor Estoque de Produto Existente")
    
    opcoes_produtos = {p["nome"]: p["id"] for p in produtos}
    
    c5, c6, c7 = st.columns([2, 1, 1])
    with c5:
        produto_selecionado = st.selectbox("Selecione o produto:", list(opcoes_produtos.keys()))
    with c6:
        quantidade_repor = st.number_input("Qtd:", min_value=1, step=1)
    with c7:
        st.write("") 
        st.write("")
        if st.button("Repor", use_container_width=True):
            produto_id = opcoes_produtos[produto_selecionado]
            resposta = requests.post(
                f"{API_URL}/produtos/{produto_id}/repor",
                json={"quantidade": quantidade_repor, "motivo": "REPOSICAO_PAINEL"},
                headers=headers_autenticados(),
                timeout=60
            )
            if resposta.status_code == 200:
                st.success("Estoque atualizado!")
                st.cache_data.clear()
                st.rerun()
            else:
                st.error("Erro ao repor.")

    print(f"[DEBUG] tela_estoque levou {time.time() - t0:.2f}s")
### TELA COMISSÕES

def tela_comissoes():
    t0 = time.time()
    st.title('Comissões')
    st.caption('Pagamento de comissões por barbeiro')

    #lista de barbeiros
    r = requests.get(
        f'{API_URL}/dashboard/ranking-barbeiros',
        headers=headers_autenticados(),
        timeout=60,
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
                timeout=60,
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
                        timeout=60,
                    )
                    if r_pagar.status_code == 200:
                        st.success(f'{r_pagar.json()['qtd_paga']} comissões pagas!')
                        st.rerun()
                    else:
                        st.error(f'Erro ao pagar: {r_pagar.json().get('detail', r_pagar.status_code)}')
            
            else:
                st.success('Todas as comissões já foram pagas.')
            if dados['comissoes']:
                st.dataframe([
                    {
                        'Data': c['data_criacao'],
                        'Atendimento': c['atendimento_id'],
                        'Valor': f"R$ {c['valor']:.2f}",
                        'Forma Pagamento': c.get('forma_pagamento') or '-',
                        'Pago': 'Sim' if c['pago'] else 'Não',
                    } for c in dados['comissoes']
                ], use_container_width=True)

    print(f"[DEBUG] tela_comissoes levou {time.time() - t0:.2f}s")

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
            ['Resumo Financeiro', 'Histórico', 'Lançamento Manual', 'Custos', 'Ranking', 'Estoque & Serviços', 'Comissões'],
            label_visibility='collapsed',
        )

        st.divider()
        if st.button('Sair', use_container_width=True):
            fazer_logout()
            st.rerun()

        if st.button("🔄 Atualizar Dados", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

    if pagina == 'Resumo Financeiro':
        tela_resumo()
    elif pagina == 'Histórico':
        tela_historico()
    elif pagina == 'Ranking':
        tela_ranking()
    elif pagina == 'Estoque & Serviços':
        tela_estoque()
    elif pagina == 'Comissões':
        tela_comissoes()
    elif pagina == "Custos":
        tela_custos()
    elif pagina == 'Lançamento Manual':
        tela_lancamento_manual()