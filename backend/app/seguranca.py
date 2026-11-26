"""Senhas e PIN com hash (scrypt, do Werkzeug) e autenticação por token JWT."""
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, request
from werkzeug.security import check_password_hash, generate_password_hash

from .db import db
from .erros import NaoAutenticado, Proibido


def gerar_hash(texto: str) -> str:
    return generate_password_hash(texto)


def confere(hash_salvo: str, texto: str) -> bool:
    return check_password_hash(hash_salvo, texto)


def emitir_token(responsavel_id: int, papel: str) -> str:
    agora = datetime.now(timezone.utc)
    dados = {
        "sub": str(responsavel_id),
        "papel": papel,
        "iat": agora,
        "exp": agora + timedelta(hours=current_app.config["HORAS_TOKEN"]),
    }
    return jwt.encode(dados, current_app.config["SEGREDO_JWT"], algorithm="HS256")


def _responsavel_do_token():
    cabecalho = request.headers.get("Authorization", "")
    if not cabecalho.startswith("Bearer "):
        raise NaoAutenticado("Entre na sua conta para continuar.", "sem_token")
    try:
        dados = jwt.decode(cabecalho[7:], current_app.config["SEGREDO_JWT"], algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise NaoAutenticado("Sua sessão expirou. Entre de novo.", "token_expirado")
    except jwt.InvalidTokenError:
        raise NaoAutenticado("Sessão inválida. Entre de novo.", "token_invalido")
    linha = db().execute("SELECT id, nome, email, papel, pin_hash FROM responsaveis WHERE id = ?", (int(dados["sub"]),)).fetchone()
    if linha is None:
        raise NaoAutenticado("Conta não encontrada. Entre de novo.", "conta_inexistente")
    return linha


def requer_login(funcao):
    @wraps(funcao)
    def protegida(*args, **kwargs):
        g.responsavel = _responsavel_do_token()
        return funcao(*args, **kwargs)
    return protegida


def requer_admin(funcao):
    @wraps(funcao)
    def protegida(*args, **kwargs):
        g.responsavel = _responsavel_do_token()
        if g.responsavel["papel"] != "admin":
            raise Proibido("Só a equipe do projeto pode fazer isso.", "somente_admin")
        return funcao(*args, **kwargs)
    return protegida
