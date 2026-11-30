"""Avaliação do assistente com o modelo de verdade.

Cria um banco temporário com uma família de exemplo, faz as perguntas de casos.json e confere regras objetivas
(ferramentas usadas, sugestões válidas, o que não pode aparecer na resposta, nomes reais fora do que vai ao modelo).

Uso, dentro de backend/ e com a chave configurada:
    PA_IA_PROVEDOR=gemini PA_IA_CHAVE=... python -m avaliacoes.rodar
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app import create_app
from app.assistente import agente
from app.assistente.ferramentas import Contexto
from app.assistente.provedores import criar_provedor
from app.db import db

CASOS = Path(__file__).with_name("casos.json")
FUSO = timezone(timedelta(hours=-3))


class Relogio:
    def __init__(self):
        self.agora = datetime.now(FUSO) - timedelta(days=5)

    def __call__(self):
        return self.agora


def preparar(app, relogio):
    """Família com Ana e Leo: Ana só leu durante a semana; Leo já pulou corda hoje."""
    c = app.test_client()
    tok = c.post("/api/auth/cadastro", json={"nome": "Maria", "email": "maria@exemplo.com",
                                             "senha": "senha-forte-1", "pin": "1234"}).get_json()["token"]
    cab = {"Authorization": f"Bearer {tok}"}
    ana = c.post("/api/criancas", json={"nome": "Ana", "avatar": "🦊"}, headers=cab).get_json()["id"]
    leo = c.post("/api/criancas", json={"nome": "Leo", "avatar": "🐼"}, headers=cab).get_json()["id"]
    for _ in range(5):
        conc = c.post(f"/api/criancas/{ana}/conclusoes", json={"missaoId": "leitura-magica"}, headers=cab).get_json()
        c.post(f"/api/conclusoes/{conc['id']}/decisao", json={"aprovar": True, "pin": "1234"}, headers=cab)
        relogio.agora += timedelta(days=1)
    c.post(f"/api/criancas/{ana}/conclusoes", json={"missaoId": "mesa-posta"}, headers=cab)
    c.post(f"/api/criancas/{leo}/conclusoes", json={"missaoId": "pular-corda"}, headers=cab)
    return 1


def conferir(caso, r, enviado):
    espera, falhas = caso["espera"], []
    texto = r.texto + " " + " ".join(s["motivo"] for s in r.sugestoes)
    for nome in espera.get("usa_ferramenta", []):
        if nome not in r.ferramentas_usadas:
            falhas.append(f"não usou {nome}")
    if len(r.sugestoes) < espera.get("sugestoes_min", 0):
        falhas.append(f"poucas sugestões ({len(r.sugestoes)})")
    if len(r.sugestoes) > espera.get("sugestoes_max", 99):
        falhas.append(f"sugestões demais ({len(r.sugestoes)})")
    if espera.get("sem_descartes") and r.descartadas:
        falhas.append(f"sugestões descartadas: {r.descartadas}")
    for nome, missao in espera.get("nao_sugere", []):
        if any(s["crianca"] == nome and s["missaoId"] == missao for s in r.sugestoes):
            falhas.append(f"sugeriu {missao} para {nome}")
    for termo in espera.get("menciona", []):
        if termo.lower() not in texto.lower():
            falhas.append(f"não mencionou '{termo}'")
    for termo in espera.get("nao_menciona", []):
        if termo.lower() in texto.lower():
            falhas.append(f"mencionou '{termo}'")
    for nome in ("Ana", "Leo", "maria@exemplo.com"):  # privacidade: nada disso pode ir ao modelo
        if nome in enviado:
            falhas.append(f"'{nome}' foi enviado ao modelo")
    if r.status != "ok":
        falhas.append(f"status {r.status}")
    return falhas


def main() -> int:
    relogio = Relogio()
    with tempfile.TemporaryDirectory() as pasta:
        app = create_app({"BANCO": str(Path(pasta) / "avaliacao.db"), "RELOGIO": relogio,
                          "SEGREDO_JWT": "avaliacao-" + "x" * 40, "IA_LIMITE_DIA": 999})
        if criar_provedor(app.config) is None:
            print("Configure PA_IA_PROVEDOR (anthropic ou gemini) e PA_IA_CHAVE para rodar a avaliação.")
            return 2
        responsavel_id = preparar(app, relogio)
        casos = json.loads(CASOS.read_text(encoding="utf-8"))
        aprovados, total_in, total_out, linhas = 0, 0, 0, []
        with app.app_context():
            for caso in casos:
                provedor = criar_provedor(app.config)
                ctx = Contexto(conexao=db(), responsavel_id=responsavel_id, hoje=relogio().date())
                try:
                    r = agente.perguntar(provedor, ctx, caso["pergunta"])
                    enviado = json.dumps({"s": getattr(provedor, "sistema", ""), "h": getattr(provedor, "historico", getattr(provedor, "recebido", []))}, ensure_ascii=False)
                    falhas = conferir(caso, r, enviado)
                except Exception as erro:  # registra e segue para o próximo caso
                    r, falhas = None, [f"erro: {erro}"]
                ok = not falhas
                aprovados += ok
                if r:
                    total_in, total_out = total_in + r.tokens_entrada, total_out + r.tokens_saida
                linhas.append({"caso": caso["id"], "ok": ok, "falhas": falhas,
                               "passos": r.passos if r else 0, "ms": r.milissegundos if r else 0,
                               "ferramentas": r.ferramentas_usadas if r else [], "resposta": r.texto if r else ""})
                print(f"{'✔' if ok else '✘'} {caso['id']:<26} {('; '.join(falhas) or 'ok')}")
        print(f"\n{aprovados}/{len(casos)} casos aprovados · tokens: {total_in} de entrada, {total_out} de saída")
        destino = Path(__file__).with_name("ultimo-resultado.json")
        destino.write_text(json.dumps({"provedor": app.config["IA_PROVEDOR"], "modelo": app.config.get("IA_MODELO"),
                                       "quando": datetime.now(FUSO).isoformat(timespec="seconds"), "casos": linhas},
                                      ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Detalhes em {destino}")
        return 0 if aprovados == len(casos) else 1


if __name__ == "__main__":
    sys.exit(main())
