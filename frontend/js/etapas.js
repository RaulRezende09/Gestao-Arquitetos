/** Chamadas de API para CRUD de Etapas, movimentação de status e notificações. */
(function (global) {
  function construirQuery(filtros = {}) {
    const params = new URLSearchParams();
    if (filtros.status) params.set('status', filtros.status);
    if (filtros.responsavel_id) params.set('responsavel_id', filtros.responsavel_id);
    if (filtros.busca) params.set('busca', filtros.busca);
    const qs = params.toString();
    return qs ? `?${qs}` : '';
  }

  async function listar(projetoId, filtros = {}) {
    return API.request('GET', `/projetos/${projetoId}/etapas${construirQuery(filtros)}`);
  }

  async function criar(projetoId, dados) {
    return API.request('POST', `/projetos/${projetoId}/etapas`, { body: dados });
  }

  async function atualizar(etapaId, dados) {
    return API.request('PUT', `/etapas/${etapaId}`, { body: dados });
  }

  async function moverStatus(etapaId, novoStatus) {
    return API.request('PATCH', `/etapas/${etapaId}/status`, { body: { status: novoStatus } });
  }

  async function excluir(etapaId) {
    return API.request('DELETE', `/etapas/${etapaId}`);
  }

  global.Etapas = { listar, criar, atualizar, moverStatus, excluir };

  // ---------- Notificações ----------

  async function listarNotificacoes(apenasNaoLidas = false) {
    const qs = apenasNaoLidas ? '?apenas_nao_lidas=true' : '';
    return API.request('GET', `/notificacoes${qs}`);
  }

  async function marcarNotificacaoLida(notificacaoId) {
    return API.request('PATCH', `/notificacoes/${notificacaoId}/lida`);
  }

  global.Notificacoes = { listar: listarNotificacoes, marcarLida: marcarNotificacaoLida };
})(window);
