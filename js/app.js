/* Tela do Pequenas Ações: lê o estado salvo, desenha as seções e chama as regras de js/logica.js. */
(function () {
  const D = window.PA_DADOS;
  const L = window.PA_LOGICA;
  const CHAVE = 'pequenas-acoes:v2';
  const $ = (sel) => document.querySelector(sel);

  let estado = carregar();
  let filtro = 'todas';
  let acaoPin = null; // o que fazer depois que o PIN for digitado

  /* ---------- Armazenamento ---------- */
  function carregar() {
    try {
      const salvo = JSON.parse(localStorage.getItem(CHAVE));
      if (salvo && salvo.versao === 2) return { ...L.estadoInicial(), ...salvo };
    } catch (e) { /* sem armazenamento: começa do zero */ }
    return L.estadoInicial();
  }
  function salvar() {
    try { localStorage.setItem(CHAVE, JSON.stringify(estado)); } catch (e) { /* segue sem salvar */ }
  }
  function mudar(novo) { estado = novo; salvar(); desenhar(); }

  /* ---------- Utilidades ---------- */
  const esc = (t) => String(t).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const formatar = (n) => n.toLocaleString('pt-BR');
  let timerAviso;
  function aviso(texto) {
    const el = $('#aviso');
    el.textContent = texto;
    el.classList.add('ver');
    clearTimeout(timerAviso);
    timerAviso = setTimeout(() => el.classList.remove('ver'), 2600);
  }
  function abrir(id) { const d = document.getElementById(id); if (!d.open) d.showModal(); }
  function fechar(id) { const d = document.getElementById(id); if (d.open) d.close(); }

  /* ---------- Desenho ---------- */
  function desenhar() {
    desenharTopo();
    desenharCartao();
    desenharFiltros();
    desenharMissoes();
    desenharPendentes();
    desenharPremios();
    desenharImpacto();
  }

  function desenharTopo() {
    const p = L.perfilAtivo(estado);
    $('#topo-avatar').textContent = p ? p.avatar : '👤';
    $('#topo-nome').textContent = p ? p.nome : 'Entrar';
    $('#btn-perfil').setAttribute('aria-label', p ? `Perfil de ${p.nome}. Trocar perfil` : 'Escolher ou criar perfil');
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
    const p = L.perfilAtivo(estado);
    if (!p) {
      el.innerHTML = `<div class="vazio-perfil"><div class="grande" aria-hidden="true">🚀</div>
        <h2>Vamos começar?</h2><p>Crie o perfil da criança para guardar os pontos dela.</p>
        <button class="btn btn-azul" type="button" data-acao="abrir-perfil">Criar perfil</button></div>`;
      return;
    }
    const ganhos = L.pontosGanhos(p);
    const n = L.nivel(ganhos);
    const seq = L.sequencia(p, new Date());
    const hojeFeitas = p.historico.filter((h) => h.dia === L.diaDe(new Date()) && h.status !== 'recusado').length;
    const meta = n.proximo ? `Faltam ${formatar(n.faltam)} pontos para virar ${esc(n.proximo)}.` : 'Nível máximo! Que orgulho.';
    el.innerHTML = `<div class="linha"><span class="avatar" aria-hidden="true">${esc(p.avatar)}</span>
        <div><h2>${esc(p.nome)}</h2><p class="nivel">${esc(n.nome)}</p></div></div>
      <div class="barra" role="progressbar" aria-label="Progresso até o próximo nível" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(n.progresso * 100)}"><span style="width:${Math.round(n.progresso * 100)}%"></span></div>
      <p class="meta">${meta}</p>
      <div class="numeros">
        <div><b>${formatar(p.pontos)}</b><small>pontos</small></div>
        <div><b>${seq}</b><small>${seq === 1 ? 'dia seguido' : 'dias seguidos'}</small></div>
        <div><b>${hojeFeitas}</b><small>missões hoje</small></div>
      </div>`;
  }

  function desenharFiltros() {
    const el = $('#filtros');
    const usadas = [...new Set(D.DESAFIOS.map((d) => d.categoria))];
    const opcoes = [['todas', 'Todas'], ...usadas.map((c) => [c, D.CATEGORIAS[c].nome])];
    el.innerHTML = opcoes.map(([id, nome]) =>
      `<button class="filtro" type="button" data-filtro="${id}" aria-pressed="${filtro === id}">${esc(nome)}</button>`).join('');
  }

  function desenharMissoes() {
    const p = L.perfilAtivo(estado);
    const agora = new Date();
    const lista = D.DESAFIOS.filter((d) => filtro === 'todas' || d.categoria === filtro);
    $('#grade-missoes').innerHTML = lista.map((d) => {
      const cat = D.CATEGORIAS[d.categoria];
      const status = p ? L.statusDoDia(p, d.id, agora) : 'livre';
      let rodape;
      if (status === 'pendente') rodape = '<div class="estado pendente">Esperando um adulto confirmar</div>';
      else if (status === 'aprovado') rodape = '<div class="estado aprovado">Feita hoje! Volte amanhã</div>';
      else if (status === 'recusado') rodape = '<div class="estado recusado">Não confirmada hoje</div>';
      else rodape = `<button class="btn btn-fazer" type="button" data-fazer="${d.id}">Fiz esta missão!</button>`;
      return `<article class="missao" style="--cor:${cat.cor}">
        <div class="icone" aria-hidden="true">${d.icone}</div>
        <h3>${esc(d.titulo)}</h3>
        <p>${esc(d.descricao)}</p>
        <div class="info"><span class="tag">${esc(cat.nome)} · ${d.minutos} min</span><span class="pts">+${d.pontos} pontos</span></div>
        ${rodape}
      </article>`;
    }).join('');
  }

  function desenharPendentes() {
    const el = $('#lista-pendentes');
    const lista = L.pendentes(estado);
    if (!estado.pin) {
      el.innerHTML = `<div class="caixa"><p><b>Primeiro passo:</b> crie um PIN de 4 números. Só quem sabe o PIN confirma as missões e libera os pontos.</p>
        <p style="margin-top:12px"><button class="btn btn-azul" type="button" data-acao="criar-pin">Criar PIN do responsável</button></p></div>`;
      return;
    }
    if (!lista.length) {
      el.innerHTML = '<div class="caixa"><p>Nenhuma missão esperando confirmação agora.</p></div>';
      return;
    }
    el.innerHTML = `<div class="caixa">${lista.map((item) => {
      const d = D.DESAFIOS.find((x) => x.id === item.registro.desafioId);
      const hora = new Date(item.registro.quando).toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
      return `<div class="pendente-item">
        <span class="avatar" aria-hidden="true">${esc(item.perfil.avatar)}</span>
        <div class="quem"><b>${esc(item.perfil.nome)} · ${esc(d ? d.titulo : 'Missão')}</b><small>${hora} · +${item.registro.pontos} pontos</small></div>
        <div class="botoes">
          <button class="btn btn-sim" type="button" data-decidir="sim" data-perfil="${item.perfilId}" data-indice="${item.indice}">Confirmar</button>
          <button class="btn btn-nao" type="button" data-decidir="nao" data-perfil="${item.perfilId}" data-indice="${item.indice}">Não fez</button>
        </div></div>`;
    }).join('')}</div>`;
  }

  function desenharPremios() {
    const p = L.perfilAtivo(estado);
    $('#grade-premios').innerHTML = D.PREMIOS.map((pr) => {
      const restam = estado.estoque[pr.id] || 0;
      const check = L.podeResgatar(estado, pr.id);
      const botao = check.ok
        ? `<button class="btn btn-resgatar" type="button" data-resgatar="${pr.id}">Resgatar agora</button>`
        : `<div class="estado bloqueado">${esc(p ? check.motivo : 'Crie um perfil para resgatar')}</div>`;
      return `<article class="premio ${check.ok ? 'liberado' : ''}">
        <div class="cabeca"><span class="grande" aria-hidden="true">${pr.icone}</span><span class="custo">${formatar(pr.custo)} pts</span></div>
        <h3>${esc(pr.nome)}</h3><p>${esc(pr.descricao)}</p>
        <div class="rodape-premio"><span>${esc(pr.doador)}</span><span>${restam > 0 ? `Restam ${restam}` : 'Esgotado'}</span></div>
        ${botao}
      </article>`;
    }).join('');
    const meus = $('#meus-premios');
    if (p && p.resgates.length) {
      meus.innerHTML = `<div class="meus"><h3>Meus prêmios</h3><ul>${p.resgates.slice().reverse().map((r) => {
        const pr = D.PREMIOS.find((x) => x.id === r.premioId);
        const data = new Date(r.quando).toLocaleDateString('pt-BR');
        return `<li><span>${pr ? pr.icone + ' ' + esc(pr.nome) : 'Prêmio'} · ${data}</span><code>${esc(r.codigo)}</code></li>`;
      }).join('')}</ul></div>`;
    } else meus.innerHTML = '';
  }

  function desenharImpacto() {
    const i = L.impacto(estado);
    const horas = i.minutos >= 60 ? `${formatar(Math.floor(i.minutos / 60))}h${String(i.minutos % 60).padStart(2, '0')}` : `${i.minutos} min`;
    $('#impacto').innerHTML = `
      <li><b>${formatar(i.criancas)}</b><span>${i.criancas === 1 ? 'criança participando' : 'crianças participando'}</span></li>
      <li><b>${formatar(i.missoes)}</b><span>missões confirmadas</span></li>
      <li><b>${horas}</b><span>longe das telas</span></li>
      <li><b>${formatar(i.premios)}</b><span>prêmios entregues</span></li>`;
  }

  /* ---------- Perfis ---------- */
  function abrirPerfis() {
    $('#lista-perfis').innerHTML = estado.perfis.map((p) =>
      `<li><button type="button" data-perfil-escolher="${p.id}" aria-current="${p.id === estado.perfilAtivo}">
        <span class="avatar" aria-hidden="true">${esc(p.avatar)}</span>${esc(p.nome)}<small>${formatar(p.pontos)} pts</small></button></li>`).join('');
    $('#avatares').innerHTML = D.AVATARES.map((a, i) =>
      `<label><input type="radio" name="avatar" value="${a}" ${i === 0 ? 'checked' : ''}><span>${a}</span></label>`).join('');
    $('#erro-perfil').textContent = '';
    $('#form-perfil').reset();
    abrir('dlg-perfil');
  }

  $('#form-perfil').addEventListener('submit', (ev) => {
    ev.preventDefault();
    const dados = new FormData(ev.target);
    try {
      mudar(L.criarPerfil(estado, dados.get('nome'), dados.get('avatar') || D.AVATARES[0]));
      fechar('dlg-perfil');
      aviso(`Perfil de ${L.perfilAtivo(estado).nome} criado!`);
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

  $('#form-pin').addEventListener('submit', (ev) => {
    ev.preventDefault();
    const pin = $('#pin').value.trim();
    try {
      acaoPin(pin);
      fechar('dlg-pin');
    } catch (e) { $('#erro-pin').textContent = e.message; }
  });

  /* ---------- Cliques ---------- */
  document.addEventListener('click', (ev) => {
    const alvo = ev.target.closest('button, [data-acao]');
    if (!alvo) return;
    const ds = alvo.dataset;

    if (alvo.id === 'btn-perfil' || ds.acao === 'abrir-perfil') return abrirPerfis();

    if (ds.perfilEscolher) {
      mudar({ ...estado, perfilAtivo: ds.perfilEscolher });
      fechar('dlg-perfil');
      return aviso(`Olá, ${L.perfilAtivo(estado).nome}!`);
    }

    if (ds.filtro) { filtro = ds.filtro; desenharFiltros(); return desenharMissoes(); }

    if (ds.fazer) {
      if (!L.perfilAtivo(estado)) return abrirPerfis();
      try {
        mudar(L.concluirDesafio(estado, ds.fazer, new Date()));
        const d = D.DESAFIOS.find((x) => x.id === ds.fazer);
        $('#sucesso-texto').textContent = `Você fez "${d.titulo}". Agora peça para um adulto confirmar e ganhe +${d.pontos} pontos.`;
        return abrir('dlg-sucesso');
      } catch (e) { return aviso(e.message); }
    }

    if (ds.acao === 'criar-pin') {
      return pedirPin('Escolha 4 números fáceis para você lembrar e difíceis para a criança adivinhar.', 'Salvar PIN', (pin) => {
        mudar(L.definirPin(estado, pin));
        aviso('PIN criado. Agora você pode confirmar missões.');
      });
    }

    if (ds.decidir) {
      const aprovar = ds.decidir === 'sim';
      return pedirPin(aprovar ? 'Digite o PIN para confirmar a missão e liberar os pontos.' : 'Digite o PIN para marcar que a missão não foi feita.',
        aprovar ? 'Confirmar missão' : 'Marcar como não feita', (pin) => {
          mudar(L.decidir(estado, ds.perfil, Number(ds.indice), pin, aprovar));
          aviso(aprovar ? 'Pontos liberados!' : 'Missão marcada como não feita.');
        });
    }

    if (ds.resgatar) {
      try {
        const r = L.resgatar(estado, ds.resgatar, new Date());
        mudar(r.estado);
        $('#cupom-premio').textContent = D.PREMIOS.find((x) => x.id === ds.resgatar).nome;
        $('#cupom-codigo').textContent = r.codigo;
        return abrir('dlg-cupom');
      } catch (e) { return aviso(e.message); }
    }

    if (alvo.id === 'copiar-email') {
      const email = $('#email-projeto').textContent;
      const ok = () => aviso('E-mail copiado!');
      if (navigator.clipboard) navigator.clipboard.writeText(email).then(ok, () => selecionar('#email-projeto'));
      else selecionar('#email-projeto');
      return;
    }

    if (alvo.id === 'btn-reset') return abrir('dlg-reset');
    if (alvo.id === 'confirmar-reset') {
      fechar('dlg-reset');
      mudar(L.estadoInicial());
      return aviso('Dados apagados.');
    }
  });

  function selecionar(sel) {
    const r = document.createRange(); r.selectNodeContents($(sel));
    const s = window.getSelection(); s.removeAllRanges(); s.addRange(r);
    aviso('E-mail selecionado. Copie com Ctrl+C.');
  }

  desenhar();
})();
