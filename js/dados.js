/* Catálogo de missões, prêmios e níveis do Pequenas Ações.
   Os prêmios são exemplos de doações da comunidade: troque pelos itens reais que o projeto receber. */
(function (raiz) {
  const CATEGORIAS = {
    leitura:   { nome: 'Leitura',    cor: '#2F80ED' },
    movimento: { nome: 'Movimento',  cor: '#27AE60' },
    arte:      { nome: 'Arte',       cor: '#9B51E0' },
    casa:      { nome: 'Em casa',    cor: '#F2994A' },
    natureza:  { nome: 'Natureza',   cor: '#219653' },
    aprender:  { nome: 'Aprender',   cor: '#EB5757' }
  };

  const DESAFIOS = [
    { id: 'leitura-magica',     categoria: 'leitura',   icone: '📖', titulo: 'Leitura mágica',       descricao: 'Leia 5 páginas de um livro de papel.',              pontos: 50, minutos: 15 },
    { id: 'contador-historias', categoria: 'leitura',   icone: '🗣️', titulo: 'Contador de histórias', descricao: 'Conte uma história para alguém da família.',       pontos: 40, minutos: 10 },
    { id: 'movimento-total',    categoria: 'movimento', icone: '⚽', titulo: 'Movimento total',       descricao: 'Brinque ao ar livre ou pratique um esporte por 30 minutos.', pontos: 80, minutos: 30 },
    { id: 'pular-corda',        categoria: 'movimento', icone: '🪢', titulo: 'Desafio da corda',      descricao: 'Pule corda ou dance por 10 minutos.',              pontos: 40, minutos: 10 },
    { id: 'pequeno-artista',    categoria: 'arte',      icone: '🎨', titulo: 'Pequeno artista',       descricao: 'Faça um desenho para alguém da sua família.',       pontos: 60, minutos: 20 },
    { id: 'ajudante-do-dia',    categoria: 'casa',      icone: '🧺', titulo: 'Ajudante do dia',       descricao: 'Arrume o seu quarto sem ninguém pedir.',            pontos: 50, minutos: 20 },
    { id: 'mesa-posta',         categoria: 'casa',      icone: '🍽️', titulo: 'Mesa posta',            descricao: 'Ajude a pôr ou tirar a mesa de uma refeição.',      pontos: 30, minutos: 10 },
    { id: 'guardiao-plantas',   categoria: 'natureza',  icone: '🌱', titulo: 'Guardião das plantas',  descricao: 'Regue as plantas de casa ou da escola.',            pontos: 30, minutos: 10 },
    { id: 'palavra-nova',       categoria: 'aprender',  icone: '💡', titulo: 'Palavra nova',          descricao: 'Aprenda uma palavra nova e explique o que significa.', pontos: 40, minutos: 10 }
  ];

  const PREMIOS = [
    { id: 'kit-escolar', icone: '✏️', nome: 'Kit escolar',       descricao: 'Lápis, borracha e caderno.',    custo: 300, estoqueInicial: 10, doador: 'Doação da comunidade (exemplo)' },
    { id: 'livro',       icone: '📚', nome: 'Livro infantil',    descricao: 'Um livro novo para a estante.', custo: 400, estoqueInicial: 8,  doador: 'Doação da comunidade (exemplo)' },
    { id: 'cinema',      icone: '🎟️', nome: 'Sessão de cinema',  descricao: 'Ingresso para filme infantil.', custo: 500, estoqueInicial: 5,  doador: 'Doação da comunidade (exemplo)' },
    { id: 'bola',        icone: '🏐', nome: 'Bola',              descricao: 'Para brincar no parque.',       custo: 600, estoqueInicial: 4,  doador: 'Doação da comunidade (exemplo)' },
    { id: 'tabuleiro',   icone: '🎲', nome: 'Jogo de tabuleiro', descricao: 'Diversão para a família toda.', custo: 700, estoqueInicial: 3,  doador: 'Doação da comunidade (exemplo)' },
    { id: 'lanche',      icone: '🍔', nome: 'Combo lanche',      descricao: 'Vale lanche completo.',         custo: 800, estoqueInicial: 6,  doador: 'Doação da comunidade (exemplo)' }
  ];

  const NIVEIS = [
    { nome: 'Iniciante',          minimo: 0 },
    { nome: 'Explorador',         minimo: 150 },
    { nome: 'Aventureiro',        minimo: 400 },
    { nome: 'Mestre das Ações',   minimo: 800 },
    { nome: 'Lenda de Mogi',      minimo: 1500 }
  ];

  const AVATARES = ['🦊', '🐼', '🦁', '🐸', '🐙', '🦄', '🐢', '🐝'];

  const dados = { CATEGORIAS, DESAFIOS, PREMIOS, NIVEIS, AVATARES };
  if (typeof module !== 'undefined' && module.exports) module.exports = dados;
  else raiz.PA_DADOS = dados;
})(this);
