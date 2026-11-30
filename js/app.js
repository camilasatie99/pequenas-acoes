/* Tela do Pequenas Ações. Desenha as seções a partir de um "retrato" (vm) que vem da fonte de dados:
   a local (demonstração) ou a API (back-end em Flask). */
(function () {
  const D = window.PA_DADOS;
  const $ = (sel) => document.querySelector(sel);

  let fonte = null;
  let vm = null;
  let filtro = 'todas';
  let acaoPin = null;

  /* ---------- Utilidades ---------- */
  const esc = (t) => String(t).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const formatar = (n) => Number(n).toLocaleString('pt-BR');
  let timerAviso;
  function aviso(texto) {
    const el = $('#aviso');
    el.textContent = texto;
    el.classList.add('ver');
    clearTimeout(timerAviso);
    timerAviso = setTimeout(() => el.classList.remove('ver'), 2800);
  }
  const abrir = (id) => { const d = document.getElementById(id); if (!d.open) d.showModal(); };
  const fechar = (id) => { const d = document.getElementById(id); if (d.open) d.close(); };
  const logado = () => vm.modo === 'local' || !!vm.conta;
  const categoria = (id) => D.CATEGORIAS[id] || { nome: id, cor: '#2F80ED' };

  async function atualizar() {
    try {
      vm = await fonte.carregar();
      desenhar();
    } catch (e) {
      aviso(e.message || 'Não foi possível carregar os dados.');
    }
  }

  /** Executa uma ação, atualiza a tela e mostra o erro, se houver. */
  async function executar(acao, depois) {
    try {
      const resultado = await acao();
      await atualizar();
      if (depois) depois(resultado);
      return true;
    } catch (e) {
      aviso(e.message);
      return false;
    }
  }

  /* ---------- Desenho ---------- */
  function desenhar() {
    desenharTopo();
    desenharCartao();
    desenharFiltros();
    desenharMissoes();
    desenharPendentes();
    desenharAssistente();
    desenharPremios();
    desenharImpacto();
    desenharDoacao();
    desenharRodape();
  }

  function desenharTopo() {
    const p = vm.perfil;
    let nome = 'Entrar';
    if (p) nome = p.nome;
    else if (logado() && vm.modo === 'api') nome = vm.conta.nome.split(' ')[0];
    else if (vm.modo === 'local') nome = 'Perfis';
    $('#topo-avatar').textContent = p ? p.avatar : '👤';
    $('#topo-nome').textContent = nome;
    $('#btn-perfil').setAttribute('aria-label', p ? `Perfil de ${p.nome}. Trocar perfil` : 'Entrar ou escolher perfil');
    const placar = $('#placar-pontos');
    const novo = p ? formatar(p.pontos) : '0';
    if (placar.textContent !== novo) {
      placar.textContent = novo;
      const caixa = placar.parentElement;
      caixa.classList.remove('pulo'); void caixa.offsetWidth; caixa.classList.add('pulo');
    }
  }

  function desenharCartao() {
    const el = $('#cartao-perfil');
    const p = vm.perfil;
    if (!logado()) {
      el.innerHTML = `<div class="vazio-perfil"><div class="grande" aria-hidden="true">🔐</div>
        <h2>Olá, responsável!</h2><p>Entre ou crie sua conta para cadastrar as crianças e confirmar as missões.</p>
        <button class="btn btn-azul" type="button" data-acao="abrir-conta">Entrar ou criar conta</button></div>`;
      return;
    }
    if (!p) {
      el.innerHTML = `<div class="vazio-perfil"><div class="grande" aria-hidden="true">🚀</div>
        <h2>Vamos começar?</h2><p>Crie o perfil da criança para guardar os pontos dela.</p>
        <button class="btn btn-azul" type="button" data-acao="abrir-perfil">Criar perfil</button></div>`;
      return;
    }
    const n = p.nivel;
    const pct = Math.round(n.progresso * 100);
    const meta = n.proximo ? `Faltam ${formatar(n.faltam)} pontos para virar ${esc(n.proximo)}.` : 'Nível máximo! Que orgulho.';
    el.innerHTML = `<div class="linha"><span class="avatar" aria-hidden="true">${esc(p.avatar)}</span>
        <div><h2>${esc(p.nome)}</h2><p class="nivel">${esc(n.nome)}</p></div></div>
      <div class="barra" role="progressbar" aria-label="Progresso até o próximo nível" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}"><span style="width:${pct}%"></span></div>
      <p class="meta">${meta}</p>
      <div class="numeros">
        <div><b>${formatar(p.pontos)}</b><small>pontos</small></div>
        <div><b>${p.sequencia}</b><small>${p.sequencia === 1 ? 'dia seguido' : 'dias seguidos'}</small></div>
        <div><b>${p.feitasHoje}</b><small>missões hoje</small></div>
      </div>`;
  }

  function desenharFiltros() {
    const usadas = [...new Set(vm.missoes.map((d) => d.categoria))];
    const opcoes = [['todas', 'Todas'], ...usadas.map((c) => [c, categoria(c).nome])];
    $('#filtros').innerHTML = opcoes.map(([id, nome]) =>
      `<button class="filtro" type="button" data-filtro="${esc(id)}" aria-pressed="${filtro === id}">${esc(nome)}</button>`).join('');
  }

  function desenharMissoes() {
    const p = vm.perfil;
    const lista = vm.missoes.filter((d) => filtro === 'todas' || d.categoria === filtro);
    $('#grade-missoes').innerHTML = lista.map((d) => {
      const cat = categoria(d.categoria);
      const status = (p && p.statusHoje[d.id]) || 'livre';
      let rodape;
      if (status === 'pendente') rodape = '<div class="estado pendente">Esperando um adulto confirmar</div>';
      else if (status === 'aprovado') rodape = '<div class="estado aprovado">Feita hoje! Volte amanhã</div>';
      else if (status === 'recusado') rodape = '<div class="estado recusado">Não confirmada hoje</div>';
      else rodape = `<button class="btn btn-fazer" type="button" data-fazer="${esc(d.id)}">Fiz esta missão!</button>`;
      return `<article class="missao" style="--cor:${cat.cor}">
        <div class="icone" aria-hidden="true">${esc(d.icone)}</div>
        <h3>${esc(d.titulo)}</h3>
        <p>${esc(d.descricao)}</p>
        <div class="info"><span class="tag">${esc(cat.nome)} · ${d.minutos} min</span><span class="pts">+${d.pontos} pontos</span></div>
        ${rodape}
      </article>`;
    }).join('');
  }

  function desenharPendentes() {
    const el = $('#lista-pendentes');
    if (!logado()) {
      el.innerHTML = `<div class="caixa"><p>Entre na sua conta para confirmar as missões das crianças.</p>
        <p style="margin-top:12px"><button class="btn btn-azul" type="button" data-acao="abrir-conta">Entrar</button></p></div>`;
      return;
    }
    if (!vm.temPin) {
      el.innerHTML = `<div class="caixa"><p><b>Primeiro passo:</b> crie um PIN de 4 números. Só quem sabe o PIN confirma as missões e libera os pontos.</p>
        <p style="margin-top:12px"><button class="btn btn-azul" type="button" data-acao="criar-pin">Criar PIN do responsável</button></p></div>`;
      return;
    }
    if (!vm.pendentes.length) {
      el.innerHTML = '<div class="caixa"><p>Nenhuma missão esperando confirmação agora.</p></div>';
      return;
    }
    el.innerHTML = `<div class="caixa">${vm.pendentes.map((item) => {
      const hora = new Date(item.quando).toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
      return `<div class="pendente-item">
        <span class="avatar" aria-hidden="true">${esc(item.avatar)}</span>
        <div class="quem"><b>${esc(item.nome)} · ${esc(item.titulo)}</b><small>${hora} · +${item.pontos} pontos</small></div>
        <div class="botoes">
          <button class="btn btn-sim" type="button" data-decidir="sim" data-id="${esc(item.id)}">Confirmar</button>
          <button class="btn btn-nao" type="button" data-decidir="nao" data-id="${esc(item.id)}">Não fez</button>
        </div></div>`;
    }).join('')}</div>`;
  }

  function desenharAssistente() {
    $('#assistente').hidden = !(vm.modo === 'api' && vm.conta && vm.assistente);
  }

  function mostrarRespostaAssistente(r) {
    const cards = r.sugestoes.map((s) => `<li class="sugestao">
        <span class="avatar" aria-hidden="true">${esc(s.avatar)}</span>
        <div><b>${esc(s.icone)} ${esc(s.titulo)}</b> <small>para ${esc(s.crianca)} · +${s.pontos} pontos</small>
          <p>${esc(s.motivo)}</p></div>
        <button class="btn-mini" type="button" data-ir-crianca="${esc(s.criancaId)}" data-ir-missao="${esc(s.missaoId)}">Ver missão</button>
      </li>`).join('');
    const restantes = r.uso.perguntasRestantesHoje;
    $('#assistente-resposta').innerHTML = `<div class="resposta-ia">
        <p>${esc(r.resposta).replace(/\n/g, '<br>')}</p>
        ${cards ? `<ul class="sugestoes">${cards}</ul>` : ''}
        <small class="nota">${restantes === 1 ? 'Resta 1 pergunta hoje.' : `Restam ${restantes} perguntas hoje.`} As sugestões foram conferidas com o catálogo antes de aparecer aqui.</small>
      </div>`;
  }

  function motivoBloqueio(pr) {
    const p = vm.perfil;
    if (!logado()) return 'Entre para resgatar';
    if (!p) return 'Crie um perfil para resgatar';
    if (pr.estoque <= 0) return 'Esgotado';
    if (p.pontos < pr.custo) return `Faltam ${formatar(pr.custo - p.pontos)} pontos`;
    return null;
  }

  function desenharPremios() {
    $('#grade-premios').innerHTML = vm.premios.map((pr) => {
      const motivo = motivoBloqueio(pr);
      const botao = motivo
        ? `<div class="estado bloqueado">${esc(motivo)}</div>`
        : `<button class="btn btn-resgatar" type="button" data-resgatar="${esc(pr.id)}">Resgatar agora</button>`;
      return `<article class="premio ${motivo ? '' : 'liberado'}">
        <div class="cabeca"><span class="grande" aria-hidden="true">${esc(pr.icone)}</span><span class="custo">${formatar(pr.custo)} pts</span></div>
        <h3>${esc(pr.nome)}</h3><p>${esc(pr.descricao)}</p>
        <div class="rodape-premio"><span>${esc(pr.doador)}</span><span>${pr.estoque > 0 ? `Restam ${pr.estoque}` : 'Esgotado'}</span></div>
        ${botao}
      </article>`;
    }).join('');
    const p = vm.perfil;
    $('#meus-premios').innerHTML = p && p.resgates.length
      ? `<div class="meus"><h3>Meus prêmios</h3><ul>${p.resgates.map((r) => {
          const pr = vm.premios.find((x) => x.id === r.premioId);
          const data = new Date(r.quando).toLocaleDateString('pt-BR');
          const entregue = r.entregueEm ? ' · entregue' : '';
          return `<li><span>${pr ? esc(pr.icone + ' ' + pr.nome) : 'Prêmio'} · ${data}${entregue}</span><code>${esc(r.codigo)}</code></li>`;
        }).join('')}</ul></div>`
      : '';
  }

  function desenharImpacto() {
    const i = vm.impacto;
    const horas = i.minutos >= 60 ? `${formatar(Math.floor(i.minutos / 60))}h${String(i.minutos % 60).padStart(2, '0')}` : `${i.minutos} min`;
    $('#impacto-h').textContent = vm.modo === 'api' ? 'Impacto do projeto' : 'Impacto neste aparelho';
    $('#impacto').innerHTML = `
      <li><b>${formatar(i.criancas)}</b><span>${i.criancas === 1 ? 'criança participando' : 'crianças participando'}</span></li>
      <li><b>${formatar(i.missoes)}</b><span>missões confirmadas</span></li>
      <li><b>${horas}</b><span>longe das telas</span></li>
      <li><b>${formatar(i.premios)}</b><span>prêmios entregues</span></li>`;
  }

  function desenharDoacao() {
    $('#form-doacao').hidden = vm.modo !== 'api';
    $('#doacao-demo').hidden = vm.modo === 'api';
  }

  function desenharRodape() {
    $('#modo-texto').textContent = vm.modo === 'api'
      ? 'Conectado ao servidor do projeto.'
      : 'Modo demonstração: os dados ficam salvos só neste aparelho.';
    $('#btn-reset').hidden = vm.modo !== 'local';
    $('#btn-sair').hidden = !(vm.modo === 'api' && vm.conta);
  }

  /* ---------- Conta (modo API) ---------- */
  function abrirConta(aba) {
    mostrarAba(aba || 'entrar');
    $('#erro-conta').textContent = '';
    abrir('dlg-conta');
  }
  function mostrarAba(aba) {
    document.querySelectorAll('[data-aba]').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.aba === aba)));
    $('#form-entrar').hidden = aba !== 'entrar';
    $('#form-cadastro').hidden = aba !== 'cadastro';
  }

  $('#form-entrar').addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const f = new FormData(ev.target);
    try {
      await fonte.entrar(f.get('email'), f.get('senha'));
      fechar('dlg-conta');
      await atualizar();
      aviso(`Bem-vinda de volta, ${vm.conta.nome.split(' ')[0]}!`);
    } catch (e) { $('#erro-conta').textContent = e.message; }
  });

  $('#form-cadastro').addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const f = new FormData(ev.target);
    try {
      await fonte.cadastrar({ nome: f.get('nome'), email: f.get('email'), senha: f.get('senha'), pin: f.get('pin') });
      fechar('dlg-conta');
      await atualizar();
      aviso('Conta criada! Agora cadastre a primeira criança.');
      abrirPerfis();
    } catch (e) { $('#erro-conta').textContent = e.message; }
  });

  /* ---------- Perfis ---------- */
  function abrirPerfis() {
    if (!logado()) return abrirConta();
    $('#lista-perfis').innerHTML = vm.perfis.map((p) =>
      `<li><button type="button" data-perfil-escolher="${esc(p.id)}" aria-current="${vm.perfil && String(p.id) === String(vm.perfil.id)}">
        <span class="avatar" aria-hidden="true">${esc(p.avatar)}</span>${esc(p.nome)}<small>${formatar(p.pontos)} pts</small></button></li>`).join('');
    $('#avatares').innerHTML = D.AVATARES.map((a, i) =>
      `<label><input type="radio" name="avatar" value="${a}" ${i === 0 ? 'checked' : ''}><span>${a}</span></label>`).join('');
    $('#erro-perfil').textContent = '';
    $('#form-perfil').reset();
    $('#perfil-sair').hidden = vm.modo !== 'api';
    abrir('dlg-perfil');
  }

  $('#form-perfil').addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const f = new FormData(ev.target);
    try {
      await fonte.criarPerfil(String(f.get('nome') || '').trim(), f.get('avatar') || D.AVATARES[0]);
      fechar('dlg-perfil');
      await atualizar();
      aviso(`Perfil de ${vm.perfil.nome} criado!`);
    } catch (e) { $('#erro-perfil').textContent = e.message; }
  });

  /* ---------- PIN ---------- */
  function pedirPin(texto, rotulo, depois) {
    acaoPin = depois;
    $('#pin-texto').textContent = texto;
    $('#pin-ok').textContent = rotulo;
    $('#erro-pin').textContent = '';
    $('#form-pin').reset();
    abrir('dlg-pin');
    $('#pin').focus();
  }

  $('#form-pin').addEventListener('submit', async (ev) => {
    ev.preventDefault();
    try {
      await acaoPin($('#pin').value.trim());
      fechar('dlg-pin');
      await atualizar();
    } catch (e) { $('#erro-pin').textContent = e.message; }
  });

  /* ---------- Doação (modo API) ---------- */
  $('#form-doacao').addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const f = new FormData(ev.target);
    const dados = { nome: f.get('nome'), email: f.get('email'), item: f.get('item'), quantidade: Number(f.get('quantidade')), mensagem: f.get('mensagem') || null };
    try {
      const r = await fonte.doar(dados);
      ev.target.reset();
      $('#doacao-retorno').textContent = r.mensagem;
    } catch (e) { $('#doacao-retorno').textContent = e.message; }
  });

  /* ---------- Assistente (modo API) ---------- */
  $('#form-assistente').addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const botao = $('#btn-assistente');
    const pergunta = $('#pergunta-assistente').value.trim();
    botao.disabled = true; botao.textContent = 'Pensando...';
    $('#assistente-resposta').innerHTML = '<p class="nota">Consultando os dados das crianças...</p>';
    try {
      mostrarRespostaAssistente(await fonte.perguntarAssistente(pergunta));
    } catch (e) {
      $('#assistente-resposta').innerHTML = `<p class="erro">${esc(e.message)}</p>`;
    } finally {
      botao.disabled = false; botao.textContent = 'Perguntar';
    }
  });

  /* ---------- Cliques ---------- */
  document.addEventListener('click', async (ev) => {
    const alvo = ev.target.closest('button');
    if (!alvo || !vm) return;
    const ds = alvo.dataset;

    if (alvo.id === 'btn-perfil' || ds.acao === 'abrir-perfil') return abrirPerfis();
    if (ds.acao === 'abrir-conta') return abrirConta();
    if (ds.aba) return mostrarAba(ds.aba);

    if (ds.perfilEscolher) {
      fechar('dlg-perfil');
      return executar(() => fonte.escolherPerfil(ds.perfilEscolher), () => aviso(`Olá, ${vm.perfil.nome}!`));
    }

    if (ds.irMissao) {
      await executar(() => fonte.escolherPerfil(ds.irCrianca));
      filtro = 'todas'; desenharFiltros(); desenharMissoes();
      const botao = document.querySelector(`[data-fazer="${CSS.escape(ds.irMissao)}"]`);
      const cartao = (botao || document.getElementById('missoes')).closest('article') || document.getElementById('missoes');
      cartao.scrollIntoView({ behavior: 'smooth', block: 'center' });
      cartao.classList.add('destaque'); setTimeout(() => cartao.classList.remove('destaque'), 1800);
      return;
    }

    if (ds.filtro) { filtro = ds.filtro; desenharFiltros(); return desenharMissoes(); }

    if (ds.fazer) {
      if (!logado() || !vm.perfil) return abrirPerfis();
      const d = vm.missoes.find((x) => x.id === ds.fazer);
      return executar(() => fonte.concluir(ds.fazer), () => {
        $('#sucesso-texto').textContent = `Você fez "${d.titulo}". Agora peça para um adulto confirmar e ganhe +${d.pontos} pontos.`;
        abrir('dlg-sucesso');
      });
    }

    if (ds.acao === 'criar-pin') {
      return pedirPin('Escolha 4 números fáceis para você lembrar e difíceis para a criança adivinhar.', 'Salvar PIN',
        async (pin) => { await fonte.definirPin(pin); aviso('PIN criado. Agora você pode confirmar missões.'); });
    }

    if (ds.decidir) {
      const aprovar = ds.decidir === 'sim';
      return pedirPin(aprovar ? 'Digite o PIN para confirmar a missão e liberar os pontos.' : 'Digite o PIN para marcar que a missão não foi feita.',
        aprovar ? 'Confirmar missão' : 'Marcar como não feita',
        async (pin) => { await fonte.decidir(ds.id, pin, aprovar); aviso(aprovar ? 'Pontos liberados!' : 'Missão marcada como não feita.'); });
    }

    if (ds.resgatar) {
      const pr = vm.premios.find((x) => x.id === ds.resgatar);
      return executar(() => fonte.resgatar(ds.resgatar), (codigo) => {
        $('#cupom-premio').textContent = pr.nome;
        $('#cupom-codigo').textContent = codigo;
        abrir('dlg-cupom');
      });
    }

    if (alvo.id === 'copiar-email') {
      const email = $('#email-projeto').textContent;
      const ok = () => aviso('E-mail copiado!');
      if (navigator.clipboard) navigator.clipboard.writeText(email).then(ok, () => selecionar('#email-projeto'));
      else selecionar('#email-projeto');
      return;
    }

    if (alvo.id === 'btn-sair' || alvo.id === 'perfil-sair') {
      fechar('dlg-perfil');
      return executar(() => fonte.sair(), () => aviso('Você saiu da conta.'));
    }
    if (alvo.id === 'btn-reset') return abrir('dlg-reset');
    if (alvo.id === 'confirmar-reset') {
      fechar('dlg-reset');
      return executar(() => fonte.apagarTudo(), () => aviso('Dados apagados.'));
    }
  });

  function selecionar(sel) {
    const r = document.createRange(); r.selectNodeContents($(sel));
    const s = window.getSelection(); s.removeAllRanges(); s.addRange(r);
    aviso('E-mail selecionado. Copie com Ctrl+C.');
  }

  (async function iniciar() {
    fonte = await window.PA_FONTES.escolherFonte();
    await atualizar();
  })();
})();
