"""Fábrica da aplicação: API em /api e, na mesma porta, o site (front-end) da pasta raiz do projeto."""
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import Flask, abort, send_from_directory

from . import db as banco
from . import erros

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
FUSO_BRASILIA = timezone(timedelta(hours=-3))  # Brasil sem horário de verão desde 2019


def agora_local() -> datetime:
    return datetime.now(FUSO_BRASILIA)


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config.update(
        BANCO=os.environ.get("PA_BANCO", str(RAIZ_PROJETO / "backend" / "dados" / "pequenas-acoes.db")),
        SEGREDO_JWT=os.environ.get("PA_SEGREDO_JWT", "segredo-so-para-desenvolvimento-troque-em-producao"),
        HORAS_TOKEN=int(os.environ.get("PA_HORAS_TOKEN", "12")),
        PASTA_FRONT=str(RAIZ_PROJETO),
        RELOGIO=agora_local,
        ADMIN_EMAIL=os.environ.get("PA_ADMIN_EMAIL"),
        ADMIN_SENHA=os.environ.get("PA_ADMIN_SENHA"),
        IA_PROVEDOR=os.environ.get("PA_IA_PROVEDOR"),
        IA_CHAVE=os.environ.get("PA_IA_CHAVE"),
        IA_MODELO=os.environ.get("PA_IA_MODELO"),
        IA_LIMITE_DIA=int(os.environ.get("PA_IA_LIMITE_DIA", "20")),
        JSON_SORT_KEYS=False,
    )
    if config:
        app.config.update(config)
    app.json.ensure_ascii = False

    Path(app.config["BANCO"]).parent.mkdir(parents=True, exist_ok=True)
    banco.migrar(app.config["BANCO"])
    app.teardown_appcontext(banco.fechar)
    erros.registrar(app)

    from .rotas import admin, assistente, auth, familia, publico
    for modulo in (publico, auth, familia, admin, assistente):
        app.register_blueprint(modulo.bp)

    from .comandos import garantir_admin, registrar_comandos
    registrar_comandos(app)
    with app.app_context():
        garantir_admin()

    _servir_front(app)
    return app


def _servir_front(app: Flask) -> None:
    pasta = app.config["PASTA_FRONT"]
    permitidas = ("css/", "js/", "docs/")

    @app.get("/")
    def inicio():
        return send_from_directory(pasta, "index.html")

    @app.get("/<path:caminho>")
    def arquivos(caminho: str):
        if not caminho.startswith(permitidas):
            abort(404)
        return send_from_directory(pasta, caminho)
