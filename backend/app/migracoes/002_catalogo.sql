-- Catálogo inicial. Os prêmios são exemplos de doações: a equipe ajusta pela área de administração.

INSERT INTO missoes (id, categoria, icone, titulo, descricao, pontos, minutos) VALUES
  ('leitura-magica',     'leitura',   '📖', 'Leitura mágica',        'Leia 5 páginas de um livro de papel.',                      50, 15),
  ('contador-historias', 'leitura',   '🗣️', 'Contador de histórias', 'Conte uma história para alguém da família.',                40, 10),
  ('movimento-total',    'movimento', '⚽', 'Movimento total',       'Brinque ao ar livre ou pratique um esporte por 30 minutos.', 80, 30),
  ('pular-corda',        'movimento', '🪢', 'Desafio da corda',      'Pule corda ou dance por 10 minutos.',                        40, 10),
  ('pequeno-artista',    'arte',      '🎨', 'Pequeno artista',       'Faça um desenho para alguém da sua família.',                60, 20),
  ('ajudante-do-dia',    'casa',      '🧺', 'Ajudante do dia',       'Arrume o seu quarto sem ninguém pedir.',                     50, 20),
  ('mesa-posta',         'casa',      '🍽️', 'Mesa posta',            'Ajude a pôr ou tirar a mesa de uma refeição.',               30, 10),
  ('guardiao-plantas',   'natureza',  '🌱', 'Guardião das plantas',  'Regue as plantas de casa ou da escola.',                     30, 10),
  ('palavra-nova',       'aprender',  '💡', 'Palavra nova',          'Aprenda uma palavra nova e explique o que significa.',       40, 10);

INSERT INTO premios (id, icone, nome, descricao, custo, estoque, doador) VALUES
  ('kit-escolar', '✏️', 'Kit escolar',       'Lápis, borracha e caderno.',    300, 10, 'Doação da comunidade (exemplo)'),
  ('livro',       '📚', 'Livro infantil',    'Um livro novo para a estante.', 400,  8, 'Doação da comunidade (exemplo)'),
  ('cinema',      '🎟️', 'Sessão de cinema',  'Ingresso para filme infantil.', 500,  5, 'Doação da comunidade (exemplo)'),
  ('bola',        '🏐', 'Bola',              'Para brincar no parque.',       600,  4, 'Doação da comunidade (exemplo)'),
  ('tabuleiro',   '🎲', 'Jogo de tabuleiro', 'Diversão para a família toda.', 700,  3, 'Doação da comunidade (exemplo)'),
  ('lanche',      '🍔', 'Combo lanche',      'Vale lanche completo.',         800,  6, 'Doação da comunidade (exemplo)');
