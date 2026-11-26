const test = require('node:test');
const assert = require('node:assert/strict');
const L = require('../js/logica.js');

const SEG = new Date(2026, 10, 23, 10, 0); // 23/11/2026, 10h
const TER = new Date(2026, 10, 24, 10, 0);
const QUA = new Date(2026, 10, 25, 10, 0);

function comCrianca() {
  return L.definirPin(L.criarPerfil(L.estadoInicial(), 'Ana', '🦊', 'ana'), '1234');
}

test('cria perfil e já deixa ele ativo', () => {
  const e = L.criarPerfil(L.estadoInicial(), '  Ana ', '🦊', 'ana');
  assert.equal(e.perfis.length, 1);
  assert.equal(e.perfilAtivo, 'ana');
  assert.equal(L.perfilAtivo(e).nome, 'Ana');
});

test('recusa nome curto ou repetido', () => {
  const e = L.criarPerfil(L.estadoInicial(), 'Ana', '🦊', 'ana');
  assert.throws(() => L.criarPerfil(e, 'A', '🐼'), /2 letras/);
  assert.throws(() => L.criarPerfil(e, 'ana', '🐼'), /Já existe/);
});

test('missão concluída fica pendente e não soma pontos até o adulto confirmar', () => {
  let e = L.concluirDesafio(comCrianca(), 'leitura-magica', SEG);
  assert.equal(L.perfilAtivo(e).pontos, 0);
  assert.equal(L.statusDoDia(L.perfilAtivo(e), 'leitura-magica', SEG), 'pendente');
  assert.equal(L.pendentes(e).length, 1);
  e = L.decidir(e, 'ana', 0, '1234', true);
  assert.equal(L.perfilAtivo(e).pontos, 50);
  assert.equal(L.pendentes(e).length, 0);
});

test('cada missão vale uma vez por dia', () => {
  let e = L.concluirDesafio(comCrianca(), 'leitura-magica', SEG);
  assert.throws(() => L.concluirDesafio(e, 'leitura-magica', SEG), /já foi feita hoje/);
  e = L.concluirDesafio(e, 'leitura-magica', TER);
  assert.equal(L.perfilAtivo(e).historico.length, 2);
});

test('PIN errado não confirma e recusa não dá pontos', () => {
  let e = L.concluirDesafio(comCrianca(), 'movimento-total', SEG);
  assert.throws(() => L.decidir(e, 'ana', 0, '0000', true), /PIN incorreto/);
  e = L.decidir(e, 'ana', 0, '1234', false);
  assert.equal(L.perfilAtivo(e).pontos, 0);
  assert.equal(L.perfilAtivo(e).historico[0].status, 'recusado');
});

test('PIN precisa ter 4 números', () => {
  assert.throws(() => L.definirPin(L.estadoInicial(), '12a4'), /4 números/);
});

test('resgate desconta pontos, baixa o estoque e gera código', () => {
  let e = comCrianca();
  for (const [i, d] of ['movimento-total', 'pequeno-artista', 'leitura-magica', 'ajudante-do-dia', 'pular-corda'].entries()) {
    e = L.concluirDesafio(e, d, SEG);
    e = L.decidir(e, 'ana', i, '1234', true);
  }
  assert.equal(L.perfilAtivo(e).pontos, 280);
  assert.equal(L.podeResgatar(e, 'kit-escolar').ok, false);
  e = L.concluirDesafio(e, 'mesa-posta', SEG);
  e = L.decidir(e, 'ana', 5, '1234', true);
  const r = L.resgatar(e, 'kit-escolar', SEG, () => 0);
  assert.equal(L.perfilAtivo(r.estado).pontos, 10);
  assert.equal(r.estado.estoque['kit-escolar'], 9);
  assert.equal(r.codigo, 'PA-AAAAAA');
  assert.equal(L.impacto(r.estado).premios, 1);
});

test('prêmio esgotado não pode ser resgatado', () => {
  const e = { ...comCrianca(), estoque: { ...L.estadoInicial().estoque, livro: 0 } };
  assert.equal(L.podeResgatar(e, 'livro').motivo, 'Esgotado');
});

test('nível usa os pontos ganhos e mostra quanto falta', () => {
  assert.equal(L.nivel(0).nome, 'Iniciante');
  assert.equal(L.nivel(150).nome, 'Explorador');
  const n = L.nivel(300);
  assert.equal(n.proximo, 'Aventureiro');
  assert.equal(n.faltam, 100);
  assert.equal(L.nivel(5000).progresso, 1);
});

test('sequência conta dias seguidos com missão confirmada', () => {
  let e = comCrianca();
  [SEG, TER, QUA].forEach((dia, i) => {
    e = L.concluirDesafio(e, 'leitura-magica', dia);
    e = L.decidir(e, 'ana', i, '1234', true);
  });
  assert.equal(L.sequencia(L.perfilAtivo(e), QUA), 3);
  const sexta = new Date(2026, 10, 27, 10, 0);
  assert.equal(L.sequencia(L.perfilAtivo(e), sexta), 0);
});

test('impacto soma missões e minutos confirmados de todas as crianças', () => {
  let e = comCrianca();
  e = L.criarPerfil(e, 'Bia', '🐼', 'bia');
  e = L.concluirDesafio(e, 'movimento-total', SEG);
  e = L.decidir(e, 'bia', 0, '1234', true);
  e = { ...e, perfilAtivo: 'ana' };
  e = L.concluirDesafio(e, 'leitura-magica', SEG);
  const i = L.impacto(e);
  assert.deepEqual(i, { criancas: 2, missoes: 1, minutos: 30, premios: 0 });
});
