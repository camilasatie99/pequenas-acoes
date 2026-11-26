/* Regras do Pequenas Ações em funções puras: recebem o estado e devolvem um estado novo.
   Ficam separadas da tela para poderem ser testadas com `node --test`. */
(function (raiz) {
  const dados = (typeof module !== 'undefined' && module.exports) ? require('./dados.js') : raiz.PA_DADOS;

  /** Data no formato AAAA-MM-DD no fuso local. */
  function diaDe(data) {
    const d = new Date(data);
    const mm = String(d.getMonth() + 1).padStart(2, '0');
    const dd = String(d.getDate()).padStart(2, '0');
    return `${d.getFullYear()}-${mm}-${dd}`;
  }

  function estadoInicial() {
    const estoque = {};
    dados.PREMIOS.forEach(p => { estoque[p.id] = p.estoqueInicial; });
    return { versao: 2, perfis: [], perfilAtivo: null, pin: null, estoque, resgatesTotais: 0 };
  }

  function criarPerfil(estado, nome, avatar, id) {
    const limpo = String(nome || '').trim();
    if (limpo.length < 2) throw new Error('O nome precisa ter pelo menos 2 letras.');
    if (limpo.length > 20) throw new Error('Use um nome com até 20 letras.');
    if (estado.perfis.some(p => p.nome.toLowerCase() === limpo.toLowerCase())) {
      throw new Error('Já existe um perfil com esse nome.');
    }
    const perfil = { id: id || `p${Date.now().toString(36)}`, nome: limpo, avatar, pontos: 0, historico: [], resgates: [] };
    return { ...estado, perfis: [...estado.perfis, perfil], perfilAtivo: perfil.id };
  }

  function perfilAtivo(estado) {
    return estado.perfis.find(p => p.id === estado.perfilAtivo) || null;
  }

  function atualizarPerfil(estado, perfil) {
    return { ...estado, perfis: estado.perfis.map(p => (p.id === perfil.id ? perfil : p)) };
  }

  function nivel(pontosTotais) {
    const lista = dados.NIVEIS;
    let i = 0;
    while (i + 1 < lista.length && pontosTotais >= lista[i + 1].minimo) i++;
    const atual = lista[i];
    const proximo = lista[i + 1] || null;
    const progresso = proximo ? (pontosTotais - atual.minimo) / (proximo.minimo - atual.minimo) : 1;
    return { nome: atual.nome, proximo: proximo ? proximo.nome : null, faltam: proximo ? proximo.minimo - pontosTotais : 0, progresso };
  }

  /** Pontos ganhos desde sempre (o nível não cai quando a criança troca pontos por prêmios). */
  function pontosGanhos(perfil) {
    return perfil.historico.filter(h => h.status === 'aprovado').reduce((s, h) => s + h.pontos, 0);
  }

  /** Cada missão vale uma vez por dia para cada criança. */
  function statusDoDia(perfil, desafioId, agora) {
    const hoje = diaDe(agora);
    const registro = perfil.historico.find(h => h.desafioId === desafioId && h.dia === hoje);
    return registro ? registro.status : 'livre';
  }

  function concluirDesafio(estado, desafioId, agora) {
    const perfil = perfilAtivo(estado);
    if (!perfil) throw new Error('Escolha um perfil antes.');
    const desafio = dados.DESAFIOS.find(d => d.id === desafioId);
    if (!desafio) throw new Error('Missão não encontrada.');
    if (statusDoDia(perfil, desafioId, agora) !== 'livre') throw new Error('Essa missão já foi feita hoje.');
    const registro = { desafioId, dia: diaDe(agora), quando: new Date(agora).toISOString(), status: 'pendente', pontos: desafio.pontos, minutos: desafio.minutos };
    return atualizarPerfil(estado, { ...perfil, historico: [...perfil.historico, registro] });
  }

  function definirPin(estado, pin) {
    if (!/^\d{4}$/.test(String(pin))) throw new Error('O PIN precisa ter 4 números.');
    return { ...estado, pin: String(pin) };
  }

  function pendentes(estado) {
    const lista = [];
    estado.perfis.forEach(p => p.historico.forEach((h, indice) => {
      if (h.status === 'pendente') lista.push({ perfilId: p.id, indice, registro: h, perfil: p });
    }));
    return lista;
  }

  /** Um adulto confirma (ou recusa) a missão com o PIN. Só então os pontos entram. */
  function decidir(estado, perfilId, indice, pin, aprovar) {
    if (!estado.pin) throw new Error('Crie o PIN do responsável primeiro.');
    if (String(pin) !== estado.pin) throw new Error('PIN incorreto.');
    const perfil = estado.perfis.find(p => p.id === perfilId);
    const registro = perfil && perfil.historico[indice];
    if (!registro || registro.status !== 'pendente') throw new Error('Essa missão não está esperando confirmação.');
    const historico = perfil.historico.slice();
    historico[indice] = { ...registro, status: aprovar ? 'aprovado' : 'recusado' };
    const pontos = perfil.pontos + (aprovar ? registro.pontos : 0);
    return atualizarPerfil(estado, { ...perfil, historico, pontos });
  }

  function podeResgatar(estado, premioId) {
    const perfil = perfilAtivo(estado);
    const premio = dados.PREMIOS.find(p => p.id === premioId);
    if (!perfil || !premio) return { ok: false, motivo: 'Escolha um perfil.' };
    if ((estado.estoque[premioId] || 0) <= 0) return { ok: false, motivo: 'Esgotado' };
    if (perfil.pontos < premio.custo) return { ok: false, motivo: `Faltam ${premio.custo - perfil.pontos} pontos` };
    return { ok: true };
  }

  function gerarCodigo(aleatorio) {
    const letras = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
    let codigo = 'PA-';
    for (let i = 0; i < 6; i++) codigo += letras[Math.floor((aleatorio || Math.random)() * letras.length)];
    return codigo;
  }

  function resgatar(estado, premioId, agora, aleatorio) {
    const checagem = podeResgatar(estado, premioId);
    if (!checagem.ok) throw new Error(checagem.motivo);
    const perfil = perfilAtivo(estado);
    const premio = dados.PREMIOS.find(p => p.id === premioId);
    const codigo = gerarCodigo(aleatorio);
    const resgate = { premioId, codigo, quando: new Date(agora).toISOString() };
    const novo = atualizarPerfil(estado, { ...perfil, pontos: perfil.pontos - premio.custo, resgates: [...perfil.resgates, resgate] });
    return {
      estado: { ...novo, estoque: { ...novo.estoque, [premioId]: novo.estoque[premioId] - 1 }, resgatesTotais: (novo.resgatesTotais || 0) + 1 },
      codigo
    };
  }

  /** Dias seguidos com pelo menos uma missão confirmada, contando de hoje (ou de ontem) para trás. */
  function sequencia(perfil, agora) {
    const dias = new Set(perfil.historico.filter(h => h.status === 'aprovado').map(h => h.dia));
    const d = new Date(agora);
    if (!dias.has(diaDe(d))) d.setDate(d.getDate() - 1);
    let total = 0;
    while (dias.has(diaDe(d))) { total++; d.setDate(d.getDate() - 1); }
    return total;
  }

  function impacto(estado) {
    let missoes = 0, minutos = 0;
    estado.perfis.forEach(p => p.historico.forEach(h => {
      if (h.status === 'aprovado') { missoes++; minutos += h.minutos; }
    }));
    return { criancas: estado.perfis.length, missoes, minutos, premios: estado.resgatesTotais || 0 };
  }

  const logica = { diaDe, estadoInicial, criarPerfil, perfilAtivo, nivel, pontosGanhos, statusDoDia, concluirDesafio,
    definirPin, pendentes, decidir, podeResgatar, gerarCodigo, resgatar, sequencia, impacto };
  if (typeof module !== 'undefined' && module.exports) module.exports = logica;
  else raiz.PA_LOGICA = logica;
})(this);
