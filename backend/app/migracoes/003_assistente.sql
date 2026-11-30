-- Registro de cada pergunta ao assistente: base para limite diário, custo (tokens) e auditoria.
-- A pergunta e a resposta não são guardadas, só os números.

CREATE TABLE assistente_chamadas (
  id                 INTEGER PRIMARY KEY AUTOINCREMENT,
  responsavel_id     INTEGER NOT NULL REFERENCES responsaveis(id) ON DELETE CASCADE,
  dia                TEXT    NOT NULL,
  provedor           TEXT    NOT NULL,
  modelo             TEXT    NOT NULL,
  passos             INTEGER NOT NULL,
  tokens_entrada     INTEGER NOT NULL DEFAULT 0,
  tokens_saida       INTEGER NOT NULL DEFAULT 0,
  sugestoes_aceitas  INTEGER NOT NULL DEFAULT 0,
  sugestoes_descartadas INTEGER NOT NULL DEFAULT 0,
  status             TEXT    NOT NULL,
  milissegundos      INTEGER NOT NULL,
  criado_em          TEXT    NOT NULL
);
CREATE INDEX idx_assistente_dia ON assistente_chamadas (responsavel_id, dia);
