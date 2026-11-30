/* Duas fontes de dados com a mesma interface:
   - local: demonstração sem servidor (GitHub Pages ou arquivo aberto direto), salva no navegador;
   - api: conversa com o back-end em Flask, com contas de responsável e dados no banco.
   A tela (app.js) só conhece esta interface. */
(function () {
  const D = window.PA_DADOS;
  const L = window.PA_LOGICA;

  /* ---------- Fonte local ---------- */
  function criarFonteLocal() {
    const CHAVE = 'pequenas-acoes:v2';
    let estado = ler();

    function ler() {
      try {
        const salvo = JSON.parse(localStorage.getItem(CHAVE));
        if (salvo && salvo.versao === 2) return { ...L.estadoInicial(), ...salvo };
      } catch (e) { /* sem armazenamento: começa do zero */ }
      return L.estadoInicial();
    }
    function gravar(novo) {
      estado = novo;
      try { localStorage.setItem(CHAVE, JSON.stringify(estado)); } catch (e) { /* segue sem salvar */ }
    }

    return {
      modo: 'local',
      async carregar() {
        const agora = new Date();
        const p = L.perfilAtivo(estado);
        let perfil = null;
        if (p) {
          const statusHoje = {};
          D.DESAFIOS.forEach((d) => { const s = L.statusDoDia(p, d.id, agora); if (s !== 'livre') statusHoje[d.id] = s; });
          const ganhos = L.pontosGanhos(p);
          perfil = {
            id: p.id, nome: p.nome, avatar: p.avatar, pontos: p.pontos, pontosGanhos: ganhos,
            nivel: L.nivel(ganhos), sequencia: L.sequencia(p, agora),
            feitasHoje: p.historico.filter((h) => h.dia === L.diaDe(agora) && h.status !== 'recusado').length,
            statusHoje, resgates: p.resgates.slice().reverse()
          };
        }
        const impacto = L.impacto(estado);
        return {
          modo: 'local', conta: null, temPin: !!estado.pin, perfil, assistente: false,
          perfis: estado.perfis.map(({ id, nome, avatar, pontos }) => ({ id, nome, avatar, pontos })),
          missoes: D.DESAFIOS,
          premios: D.PREMIOS.map((pr) => ({ ...pr, estoque: estado.estoque[pr.id] || 0 })),
          pendentes: L.pendentes(estado).map((x) => {
            const d = D.DESAFIOS.find((m) => m.id === x.registro.desafioId);
            return { id: `${x.perfilId}:${x.indice}`, nome: x.perfil.nome, avatar: x.perfil.avatar, titulo: d ? d.titulo : 'Missão', quando: x.registro.quando, pontos: x.registro.pontos };
          }),
          impacto: { criancas: impacto.criancas, missoes: impacto.missoes, minutos: impacto.minutos, premios: impacto.premios }
        };
      },
      async criarPerfil(nome, avatar) { gravar(L.criarPerfil(estado, nome, avatar)); },
      async escolherPerfil(id) { gravar({ ...estado, perfilAtivo: id }); },
      async concluir(missaoId) { gravar(L.concluirDesafio(estado, missaoId, new Date())); },
      async definirPin(pin) { gravar(L.definirPin(estado, pin)); },
      async decidir(id, pin, aprovar) {
        const [perfilId, indice] = id.split(':');
        gravar(L.decidir(estado, perfilId, Number(indice), pin, aprovar));
      },
      async resgatar(premioId) {
        const r = L.resgatar(estado, premioId, new Date());
        gravar(r.estado);
        return r.codigo;
      },
      async apagarTudo() { gravar(L.estadoInicial()); }
    };
  }

  /* ---------- Fonte API ---------- */
  function criarFonteApi(base) {
    const CHAVE_TOKEN = 'pequenas-acoes:token';
    const CHAVE_PERFIL = 'pequenas-acoes:perfil';
    const guardado = (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } };
    const guardar = (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch (e) { /* ignora */ } };
    let token = guardado(CHAVE_TOKEN);
    let perfilAtivo = guardado(CHAVE_PERFIL);

    async function pedir(metodo, caminho, corpo) {
      const cabecalhos = { 'Content-Type': 'application/json' };
      if (token) cabecalhos.Authorization = `Bearer ${token}`;
      const resposta = await fetch(base + caminho, { method: metodo, headers: cabecalhos, body: corpo ? JSON.stringify(corpo) : undefined });
      const dados = await resposta.json().catch(() => ({}));
      if (resposta.status === 401 && token) { token = null; guardar(CHAVE_TOKEN, null); }
      if (!resposta.ok) throw new Error(dados.erro || 'Não foi possível falar com o servidor.');
      return dados;
    }
    function entrouCom(dados) { token = dados.token; guardar(CHAVE_TOKEN, token); }

    return {
      modo: 'api',
      async carregar() {
        const [m, p, i, ia] = await Promise.all([pedir('GET', '/missoes'), pedir('GET', '/premios'), pedir('GET', '/impacto'),
          pedir('GET', '/assistente/status').catch(() => ({ ligado: false }))]);
        const vm = { modo: 'api', conta: null, temPin: true, perfil: null, perfis: [], missoes: m.missoes, premios: p.premios, pendentes: [], impacto: i, assistente: !!ia.ligado };
        if (!token) return vm;
        try {
          const [eu, cr, pe] = await Promise.all([pedir('GET', '/eu'), pedir('GET', '/criancas'), pedir('GET', '/conclusoes/pendentes')]);
          vm.conta = eu.conta;
          vm.perfis = cr.criancas;
          vm.pendentes = pe.pendentes;
          if (!vm.perfis.some((c) => String(c.id) === String(perfilAtivo))) perfilAtivo = vm.perfis.length ? String(vm.perfis[0].id) : null;
          guardar(CHAVE_PERFIL, perfilAtivo);
          if (perfilAtivo) vm.perfil = await pedir('GET', `/criancas/${perfilAtivo}`);
        } catch (e) {
          if (!token) return vm; // sessão expirou: volta a pedir login
          throw e;
        }
        return vm;
      },
      async entrar(email, senha) { entrouCom(await pedir('POST', '/auth/login', { email, senha })); },
      async cadastrar(dados) { entrouCom(await pedir('POST', '/auth/cadastro', dados)); },
      async sair() { token = null; perfilAtivo = null; guardar(CHAVE_TOKEN, null); guardar(CHAVE_PERFIL, null); },
      async criarPerfil(nome, avatar) {
        const c = await pedir('POST', '/criancas', { nome, avatar });
        perfilAtivo = String(c.id); guardar(CHAVE_PERFIL, perfilAtivo);
      },
      async escolherPerfil(id) { perfilAtivo = String(id); guardar(CHAVE_PERFIL, perfilAtivo); },
      async concluir(missaoId) { await pedir('POST', `/criancas/${perfilAtivo}/conclusoes`, { missaoId }); },
      async decidir(id, pin, aprovar) { await pedir('POST', `/conclusoes/${id}/decisao`, { pin, aprovar }); },
      async resgatar(premioId) { return (await pedir('POST', `/criancas/${perfilAtivo}/resgates`, { premioId })).codigo; },
      async doar(dados) { return pedir('POST', '/doacoes', dados); },
      async perguntarAssistente(pergunta) { return pedir('POST', '/assistente', { pergunta }); }
    };
  }

  /** Usa a API quando ela responde no mesmo endereço do site; senão, cai no modo de demonstração. */
  async function escolherFonte() {
    if (location.protocol === 'file:') return criarFonteLocal();
    const controle = new AbortController();
    const tempo = setTimeout(() => controle.abort(), 1500);
    try {
      const r = await fetch('api/saude', { cache: 'no-store', signal: controle.signal });
      const dados = r.ok ? await r.json() : null;
      if (dados && dados.status === 'ok') return criarFonteApi('api');
    } catch (e) { /* sem servidor */ } finally { clearTimeout(tempo); }
    return criarFonteLocal();
  }

  window.PA_FONTES = { escolherFonte, criarFonteLocal, criarFonteApi };
})();
