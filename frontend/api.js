// Centraliza todas as chamadas à API.
// Caso de URL mudar, trocar aqui
const isLocal = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1";
const API_URL = isLocal 
    ? "http://localhost:8000" 
    : "https://web-production-a02dfb55.up.railway.app";
    
// const API_URL = localStorage.getItem('api_url') || 'https://web-production-a02dfb55.up.railway.app';


// --------------- TOKEN ----------------
function salvarToken(access, refresh) {
    localStorage.setItem('access_token', access);
    if (refresh) localStorage.setItem('refresh_token', refresh);
}

function pegarToken() {
    return localStorage.getItem('access_token');
}

function limparSessao() {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('usuario');
}

function salvarUsuario(usuario) {
    localStorage.setItem('usuario', JSON.stringify(usuario));
}

function pegarUsuario() {
    const raw = localStorage.getItem('usuario');
    return raw ? JSON.parse(raw) : null;
}

// ------------------ LOGIN ------------------

async function fazerLogin(email, senha) {
    const response = await fetch(`${API_URL}/autenticacao/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, senha }),
    });

    if (!response.ok) {
        const erro = await response.json().catch(() => ({}));
        throw new Error(erro.detail || 'Credenciais inválidas.');
    }

    const dados = await response.json();
    salvarToken(dados.access_token, dados.refresh_token);

    // ---------- GUARDA O EMAIL PARA EXIBIR 'olá, fulano' DEPOIS ------
    salvarUsuario({ email });
    return dados;
}

// ----------------- REQUISIÇÕES AUTENTICADAS --------------------
async function apiFetch(caminho, opcoes = {}) {
    const token = pegarToken();
    if (!token) {
        window.location.href = '/index.html';
        return null;
    }

    const headers = {
        'Content-Type': 'application/json',
        ...(opcoes.headers || {}),
        Authorization: `Bearer ${token}`
    };

    const response = await fetch(`${API_URL}${caminho}`, {...opcoes, headers});

    // Se token expirar, voltar p login
    if (response.status === 401) {
        limparSessao();
        window.location.href = '/index.html';
        return null;
    }
    
    return response
}

// ------------------ PROTEÇÃO DE ROTAS ---------------------
function exigirLogin() {
    if (!pegarToken()) {
        window.location.href = '/index.html';
    }
}