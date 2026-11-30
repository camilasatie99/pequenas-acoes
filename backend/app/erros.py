"""Erros de negócio viram respostas JSON com status HTTP e uma mensagem pronta para mostrar na tela."""
from flask import Flask, jsonify
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException


class ErroDeNegocio(Exception):
    status = 400

    def __init__(self, mensagem: str, codigo: str = "erro"):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.codigo = codigo


class NaoAutenticado(ErroDeNegocio):
    status = 401


class Proibido(ErroDeNegocio):
    status = 403


class NaoEncontrado(ErroDeNegocio):
    status = 404


class Conflito(ErroDeNegocio):
    status = 409


class MuitasTentativas(ErroDeNegocio):
    status = 429


class Indisponivel(ErroDeNegocio):
    status = 503


def _resposta(mensagem: str, codigo: str, status: int, detalhes=None):
    corpo = {"erro": mensagem, "codigo": codigo}
    if detalhes:
        corpo["detalhes"] = detalhes
    return jsonify(corpo), status


def registrar(app: Flask) -> None:
    @app.errorhandler(ErroDeNegocio)
    def _negocio(erro: ErroDeNegocio):
        return _resposta(erro.mensagem, erro.codigo, erro.status)

    @app.errorhandler(ValidationError)
    def _validacao(erro: ValidationError):
        detalhes = [{"campo": ".".join(str(p) for p in e["loc"]), "problema": e["msg"]} for e in erro.errors()]
        primeira = detalhes[0]["problema"] if detalhes else "Dados inválidos."
        return _resposta(primeira.removeprefix("Value error, "), "dados_invalidos", 422, detalhes)

    @app.errorhandler(HTTPException)
    def _http(erro: HTTPException):
        return _resposta(erro.description or erro.name, erro.name.lower().replace(" ", "_"), erro.code or 500)
