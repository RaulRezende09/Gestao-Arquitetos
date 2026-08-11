/** Chamadas de API para CRUD de Projetos. */
(function (global) {
  async function listar() {
    return API.request('GET', '/projetos');
  }

  async function obter(projetoId) {
    return API.request('GET', `/projetos/${projetoId}`);
  }

  async function criar(dados) {
    return API.request('POST', '/projetos', { body: dados });
  }

  async function atualizar(projetoId, dados) {
    return API.request('PUT', `/projetos/${projetoId}`, { body: dados });
  }

  async function excluir(projetoId) {
    return API.request('DELETE', `/projetos/${projetoId}`);
  }

  global.Projetos = { listar, obter, criar, atualizar, excluir };
})(window);
