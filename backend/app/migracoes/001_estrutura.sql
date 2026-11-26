-- Estrutura inicial do Pequenas Ações.

CREATE TABLE responsaveis (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  nome        TEXT    NOT NULL,
  email       TEXT    NOT NULL UNIQUE,
  senha_hash  TEXT    NOT NULL,
  pin_hash    TEXT    NOT NULL,
  papel       TEXT    NOT NULL DEFAULT 'responsavel' CHECK (papel IN ('responsavel', 'admin')),
  criado_em   TEXT    NOT NULL
);

CREATE TABLE criancas (
  id              INTEGER PRIMARY KEY AUTOINCREMENT,
  responsavel_id  INTEGER NOT NULL REFERENCES responsaveis(id) ON DELETE CASCADE,
  nome            TEXT    NOT NULL,
  avatar          TEXT    NOT NULL,
  pontos          INTEGER NOT NULL DEFAULT 0 CHECK (pontos >= 0),
  criado_em       TEXT    NOT NULL,
  UNIQUE (responsavel_id, nome COLLATE NOCASE)
);

CREATE TABLE missoes (
  id         TEXT    PRIMARY KEY,
  categoria  TEXT    NOT NULL,
  icone      TEXT    NOT NULL,
  titulo     TEXT    NOT NULL,
  descricao  TEXT    NOT NULL,
  pontos     INTEGER NOT NULL CHECK (pontos > 0),
  minutos    INTEGER NOT NULL CHECK (minutos > 0),
  ativa      INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE premios (
  id         TEXT    PRIMARY KEY,
  icone      TEXT    NOT NULL,
  nome       TEXT    NOT NULL,
  descricao  TEXT    NOT NULL,
  custo      INTEGER NOT NULL CHECK (custo > 0),
  estoque    INTEGER NOT NULL DEFAULT 0 CHECK (estoque >= 0),
  doador     TEXT    NOT NULL,
  ativo      INTEGER NOT NULL DEFAULT 1
);

-- Cada missão vale uma vez por dia para cada criança: a restrição UNIQUE garante isso no banco.
CREATE TABLE conclusoes (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  crianca_id   INTEGER NOT NULL REFERENCES criancas(id) ON DELETE CASCADE,
  missao_id    TEXT    NOT NULL REFERENCES missoes(id),
  dia          TEXT    NOT NULL,
  status       TEXT    NOT NULL DEFAULT 'pendente' CHECK (status IN ('pendente', 'aprovado', 'recusado')),
  pontos       INTEGER NOT NULL,
  minutos      INTEGER NOT NULL,
  criado_em    TEXT    NOT NULL,
  decidido_em  TEXT,
  UNIQUE (crianca_id, missao_id, dia)
);
CREATE INDEX idx_conclusoes_status ON conclusoes (status);

CREATE TABLE resgates (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  crianca_id   INTEGER NOT NULL REFERENCES criancas(id) ON DELETE CASCADE,
  premio_id    TEXT    NOT NULL REFERENCES premios(id),
  codigo       TEXT    NOT NULL UNIQUE,
  custo        INTEGER NOT NULL,
  criado_em    TEXT    NOT NULL,
  entregue_em  TEXT
);

CREATE TABLE doacoes (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  nome_doador  TEXT    NOT NULL,
  email        TEXT    NOT NULL,
  item         TEXT    NOT NULL,
  quantidade   INTEGER NOT NULL CHECK (quantidade > 0),
  mensagem     TEXT,
  status       TEXT    NOT NULL DEFAULT 'pendente' CHECK (status IN ('pendente', 'aprovada', 'recusada')),
  premio_id    TEXT    REFERENCES premios(id),
  criado_em    TEXT    NOT NULL,
  decidido_em  TEXT
);
