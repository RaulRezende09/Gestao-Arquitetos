/**
 * Cliente HTTP para a API. Guarda tokens JWT em localStorage e renova
 * automaticamente o access token expirado usando o refresh token.
 *
 * Nota de segurança: localStorage é acessível por qualquer script na página
 * (risco de XSS). Mitigação adotada nesta SPA: toda renderização de dados do
 * usuário passa pela interpolação de texto do Vue ({{ }}), que escapa HTML
 * automaticamente — nunca usamos v-html com conteúdo vindo da API/usuário.
 * Para produção com dados sensíveis, prefira cookies httpOnly + CSRF token.
 */
(function (global) {
  const API_BASE = window.API_BASE_URL || 'http://localhost:8000';

  const TOKEN_KEYS = {
    access: 'ga_access_token',
    refresh: 'ga_refresh_token',
  };

  function getAccessToken() {
    return localStorage.getItem(TOKEN_KEYS.access);
  }

  function getRefreshToken() {
    return localStorage.getItem(TOKEN_KEYS.refresh);
  }

  function setTokens({ access_token, refresh_token }) {
    localStorage.setItem(TOKEN_KEYS.access, access_token);
    if (refresh_token) {
      localStorage.setItem(TOKEN_KEYS.refresh, refresh_token);
    }
  }

  function clearTokens() {
    localStorage.removeItem(TOKEN_KEYS.access);
    localStorage.removeItem(TOKEN_KEYS.refresh);
  }

  function estaAutenticado() {
    return !!getAccessToken();
  }

  function extrairMensagemErro(corpo) {
    if (!corpo) return 'Erro inesperado na API';
    if (typeof corpo.detail === 'string') return corpo.detail;
    if (Array.isArray(corpo.detail)) {
      return corpo.detail.map((e) => e.msg || JSON.stringify(e)).join('; ');
    }
    return 'Erro inesperado na API';
  }

  let renovacaoEmAndamento = null;

  async function renovarAccessToken() {
    const refresh_token = getRefreshToken();
    if (!refresh_token) return false;

    if (!renovacaoEmAndamento) {
      renovacaoEmAndamento = fetch(`${API_BASE}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token }),
      })
        .then(async (resp) => {
          if (!resp.ok) return false;
          const dados = await resp.json();
          setTokens(dados);
          return true;
        })
        .catch(() => false)
        .finally(() => {
          renovacaoEmAndamento = null;
        });
    }
    return renovacaoEmAndamento;
  }

  /**
   * @param {string} method
   * @param {string} path - caminho relativo, ex: '/projetos'
   * @param {{body?: object, auth?: boolean, form?: boolean, _retry?: boolean}} opts
   */
  async function request(method, path, opts = {}) {
    const { body, auth = true, form = false, _retry = true } = opts;

    const headers = {};
    if (body && !form) headers['Content-Type'] = 'application/json';
    if (form) headers['Content-Type'] = 'application/x-www-form-urlencoded';
    if (auth) {
      const token = getAccessToken();
      if (token) headers['Authorization'] = `Bearer ${token}`;
    }

    const resp = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: body ? (form ? body : JSON.stringify(body)) : undefined,
    });

    if (resp.status === 401 && auth && _retry) {
      const renovou = await renovarAccessToken();
      if (renovou) {
        return request(method, path, { ...opts, _retry: false });
      }
      clearTokens();
      global.dispatchEvent(new CustomEvent('auth:sessao-expirada'));
      throw new Error('Sessão expirada. Faça login novamente.');
    }

    if (resp.status === 204) return null;

    let corpo = null;
    try {
      corpo = await resp.json();
    } catch (_) {
      corpo = null;
    }

    if (!resp.ok) {
      throw new Error(extrairMensagemErro(corpo));
    }
    return corpo;
  }

  global.API = {
    BASE: API_BASE,
    request,
    setTokens,
    clearTokens,
    getAccessToken,
    getRefreshToken,
    estaAutenticado,
  };
})(window);
