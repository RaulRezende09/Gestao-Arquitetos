/** Aplicação Vue 3 (CDN, sem build): login, dashboard e quadro Kanban. */
(function () {
  const { createApp } = Vue;

  createApp({
    data() {
      return {
        view: 'login', // login | registro | dashboard | projeto
        usuario: null,
        erro: '',
        sucesso: '',
        carregando: false,

        loginForm: { email: '', senha: '' },
        registroForm: { nome: '', email: '', senha: '' },

        projetos: [],
        projetoAtual: null,
        etapas: [],

        filtros: { status: '', responsavel_id: '', busca: '' },

        modalProjetoAberto: false,
        projetoForm: { nome: '', descricao: '', cliente_nome: '', cliente_email: '', membros_emails_texto: '' },
        projetoEditandoId: null,

        modalEtapaAberto: false,
        etapaForm: {
          titulo: '',
          descricao: '',
          data_inicio: '',
          data_fim: '',
          responsavel_id: '',
          dependencia_etapa_id: '',
          ordem: 0,
        },
        etapaEditandoId: null,

        etapaArrastando: null,
        colunaEmHover: null,

        notificacoes: [],
        notificacoesAbertas: false,

        colunas: [
          { chave: 'a_fazer', titulo: 'A Fazer' },
          { chave: 'em_andamento', titulo: 'Em Andamento' },
          { chave: 'concluido', titulo: 'Concluído' },
          { chave: 'atrasado', titulo: 'Atrasado' },
        ],
      };
    },

    computed: {
      notificacoesNaoLidas() {
        return this.notificacoes.filter((n) => !n.lida).length;
      },
      membrosDoProjeto() {
        if (!this.projetoAtual) return [];
        const todos = [this.projetoAtual.dono, ...this.projetoAtual.membros];
        const mapa = new Map();
        todos.forEach((m) => mapa.set(m.id, m));
        return Array.from(mapa.values());
      },
      etapasDisponiveisParaDependencia() {
        if (!this.etapaEditandoId) return this.etapas;
        return this.etapas.filter((e) => e.id !== this.etapaEditandoId);
      },
    },

    methods: {
      // ---------- bootstrap ----------
      async init() {
        if (!API.estaAutenticado()) return;
        try {
          this.usuario = await Auth.usuarioAtual();
          this.view = 'dashboard';
          await this.carregarProjetos();
          await this.carregarNotificacoes();
        } catch (e) {
          API.clearTokens();
          this.view = 'login';
        }
      },

      // ---------- autenticação ----------
      async fazerLogin() {
        this.carregando = true;
        try {
          await Auth.login(this.loginForm.email, this.loginForm.senha);
          this.usuario = await Auth.usuarioAtual();
          this.loginForm = { email: '', senha: '' };
          this.view = 'dashboard';
          await this.carregarProjetos();
          await this.carregarNotificacoes();
        } catch (e) {
          this.mostrarErro(e);
        } finally {
          this.carregando = false;
        }
      },

      async fazerRegistro() {
        this.carregando = true;
        try {
          await Auth.registrar(this.registroForm.nome, this.registroForm.email, this.registroForm.senha);
          this.mostrarSucesso('Conta criada com sucesso! Faça login para continuar.');
          this.loginForm.email = this.registroForm.email;
          this.registroForm = { nome: '', email: '', senha: '' };
          this.view = 'login';
        } catch (e) {
          this.mostrarErro(e);
        } finally {
          this.carregando = false;
        }
      },

      async fazerLogout() {
        await Auth.logout();
        this.usuario = null;
        this.projetos = [];
        this.projetoAtual = null;
        this.etapas = [];
        this.notificacoes = [];
        this.view = 'login';
      },

      // ---------- projetos ----------
      async carregarProjetos() {
        this.projetos = await Projetos.listar();
      },

      abrirModalNovoProjeto() {
        this.projetoEditandoId = null;
        this.projetoForm = { nome: '', descricao: '', cliente_nome: '', cliente_email: '', membros_emails_texto: '' };
        this.modalProjetoAberto = true;
      },

      abrirModalEditarProjeto(projeto) {
        this.projetoEditandoId = projeto.id;
        this.projetoForm = {
          nome: projeto.nome,
          descricao: projeto.descricao || '',
          cliente_nome: projeto.cliente_nome || '',
          cliente_email: projeto.cliente_email || '',
          membros_emails_texto: projeto.membros.map((m) => m.email).join(', '),
        };
        this.modalProjetoAberto = true;
      },

      fecharModalProjeto() {
        this.modalProjetoAberto = false;
      },

      async salvarProjeto() {
        const membros_emails = this.projetoForm.membros_emails_texto
          .split(',')
          .map((e) => e.trim())
          .filter(Boolean);
        const dados = {
          nome: this.projetoForm.nome,
          descricao: this.projetoForm.descricao || null,
          cliente_nome: this.projetoForm.cliente_nome || null,
          cliente_email: this.projetoForm.cliente_email || null,
          membros_emails,
        };
        try {
          if (this.projetoEditandoId) {
            await Projetos.atualizar(this.projetoEditandoId, dados);
          } else {
            await Projetos.criar(dados);
          }
          this.modalProjetoAberto = false;
          await this.carregarProjetos();
        } catch (e) {
          this.mostrarErro(e);
        }
      },

      async excluirProjetoConfirma(projeto) {
        if (!confirm(`Excluir o projeto "${projeto.nome}"? Esta ação não pode ser desfeita.`)) return;
        try {
          await Projetos.excluir(projeto.id);
          await this.carregarProjetos();
        } catch (e) {
          this.mostrarErro(e);
        }
      },

      async abrirProjeto(projeto) {
        try {
          this.projetoAtual = await Projetos.obter(projeto.id);
          this.filtros = { status: '', responsavel_id: '', busca: '' };
          this.view = 'projeto';
          await this.carregarEtapas();
        } catch (e) {
          this.mostrarErro(e);
        }
      },

      voltarDashboard() {
        this.view = 'dashboard';
        this.projetoAtual = null;
        this.etapas = [];
        this.carregarProjetos();
      },

      // ---------- etapas ----------
      async carregarEtapas() {
        this.etapas = await Etapas.listar(this.projetoAtual.id, this.filtros);
      },

      etapasPorColuna(chave) {
        return this.etapas.filter((e) => e.status === chave);
      },

      abrirModalNovaEtapa() {
        this.etapaEditandoId = null;
        this.etapaForm = {
          titulo: '',
          descricao: '',
          data_inicio: '',
          data_fim: '',
          responsavel_id: '',
          dependencia_etapa_id: '',
          ordem: this.etapas.length,
        };
        this.modalEtapaAberto = true;
      },

      abrirModalEditarEtapa(etapa) {
        this.etapaEditandoId = etapa.id;
        this.etapaForm = {
          titulo: etapa.titulo,
          descricao: etapa.descricao || '',
          data_inicio: etapa.data_inicio || '',
          data_fim: etapa.data_fim || '',
          responsavel_id: etapa.responsavel ? etapa.responsavel.id : '',
          dependencia_etapa_id: etapa.dependencia_etapa_id || '',
          ordem: etapa.ordem,
        };
        this.modalEtapaAberto = true;
      },

      fecharModalEtapa() {
        this.modalEtapaAberto = false;
      },

      async salvarEtapa() {
        const dados = {
          titulo: this.etapaForm.titulo,
          descricao: this.etapaForm.descricao || null,
          data_inicio: this.etapaForm.data_inicio || null,
          data_fim: this.etapaForm.data_fim || null,
          responsavel_id: this.etapaForm.responsavel_id || null,
          dependencia_etapa_id: this.etapaForm.dependencia_etapa_id || null,
          ordem: Number(this.etapaForm.ordem) || 0,
        };
        try {
          if (this.etapaEditandoId) {
            await Etapas.atualizar(this.etapaEditandoId, dados);
          } else {
            await Etapas.criar(this.projetoAtual.id, dados);
          }
          this.modalEtapaAberto = false;
          await this.carregarEtapas();
        } catch (e) {
          this.mostrarErro(e);
        }
      },

      async excluirEtapaConfirma(etapa) {
        if (!confirm(`Excluir a etapa "${etapa.titulo}"?`)) return;
        try {
          await Etapas.excluir(etapa.id);
          await this.carregarEtapas();
        } catch (e) {
          this.mostrarErro(e);
        }
      },

      // ---------- filtros ----------
      async aplicarFiltros() {
        await this.carregarEtapas();
      },

      async limparFiltros() {
        this.filtros = { status: '', responsavel_id: '', busca: '' };
        await this.carregarEtapas();
      },

      // ---------- drag and drop (HTML5 nativo) ----------
      onDragStart(etapa) {
        this.etapaArrastando = etapa;
      },

      onDragEnterColuna(chave) {
        this.colunaEmHover = chave;
      },

      async onDrop(novaColuna) {
        this.colunaEmHover = null;
        const etapa = this.etapaArrastando;
        this.etapaArrastando = null;
        if (!etapa || etapa.status === novaColuna) return;
        try {
          await Etapas.moverStatus(etapa.id, novaColuna);
          await this.carregarEtapas();
          await this.carregarNotificacoes();
        } catch (e) {
          this.mostrarErro(e);
        }
      },

      // ---------- notificações ----------
      async carregarNotificacoes() {
        try {
          this.notificacoes = await Notificacoes.listar();
        } catch (e) {
          // silencioso: notificações não devem quebrar o restante da UI
        }
      },

      async marcarLida(notificacao) {
        if (notificacao.lida) return;
        try {
          await Notificacoes.marcarLida(notificacao.id);
          notificacao.lida = true;
        } catch (e) {
          this.mostrarErro(e);
        }
      },

      toggleNotificacoes() {
        this.notificacoesAbertas = !this.notificacoesAbertas;
      },

      // ---------- utilidades ----------
      mostrarErro(e) {
        this.erro = e && e.message ? e.message : 'Erro inesperado';
        setTimeout(() => (this.erro = ''), 5000);
      },

      mostrarSucesso(msg) {
        this.sucesso = msg;
        setTimeout(() => (this.sucesso = ''), 5000);
      },

      formatarData(d) {
        if (!d) return '—';
        const [ano, mes, dia] = d.split('-');
        return `${dia}/${mes}/${ano}`;
      },

      nomeResponsavel(etapa) {
        return etapa.responsavel ? etapa.responsavel.nome : 'Sem responsável';
      },
    },

    mounted() {
      window.addEventListener('auth:sessao-expirada', () => {
        this.usuario = null;
        this.view = 'login';
        this.mostrarErro('Sessão expirada. Faça login novamente.');
      });
      this.init();
    },
  }).mount('#app');
})();
