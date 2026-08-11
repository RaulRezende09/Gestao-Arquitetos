/** Funções de autenticação: registro, login, logout, usuário atual. */
(function (global) {
  async function registrar(nome, email, senha) {
    return API.request('POST', '/auth/registro', { body: { nome, email, senha }, auth: false });
  }

  async function login(email, senha) {
    const corpo = new URLSearchParams({ username: email, password: senha }).toString();
    const dados = await API.request('POST', '/auth/login', { body: corpo, form: true, auth: false });
    API.setTokens(dados);
    return dados;
  }

  async function logout() {
    const refresh_token = API.getRefreshToken();
    try {
      if (refresh_token) {
        await API.request('POST', '/auth/logout', { body: { refresh_token }, auth: false });
      }
    } finally {
      API.clearTokens();
    }
  }

  async function usuarioAtual() {
    return API.request('GET', '/auth/me');
  }

  global.Auth = { registrar, login, logout, usuarioAtual };
})(window);
