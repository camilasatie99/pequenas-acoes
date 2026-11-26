"""Criação da conta da equipe do projeto (admin), por variável de ambiente ou pelo comando `flask criar-admin`."""
import secrets

import click
from flask import Flask, current_app

from .db import transacao
from .regras import iso
from .seguranca import gerar_hash


def _criar_ou_promover(email: str, senha: str, nome: str = "Equipe Pequenas Ações") -> str:
    email = email.strip().lower()
    with transacao() as conexao:
        existente = conexao.execute("SELECT id FROM responsaveis WHERE email = ?", (email,)).fetchone()
        if existente:
            conexao.execute("UPDATE responsaveis SET papel = 'admin' WHERE id = ?", (existente["id"],))
            return "promovido"
        conexao.execute(
            "INSERT INTO responsaveis (nome, email, senha_hash, pin_hash, papel, criado_em) VALUES (?, ?, ?, ?, 'admin', ?)",
            (nome, email, gerar_hash(senha), gerar_hash(secrets.token_hex(16)), iso(current_app.config["RELOGIO"]())),
        )
        return "criado"


def garantir_admin() -> None:
    email, senha = current_app.config.get("ADMIN_EMAIL"), current_app.config.get("ADMIN_SENHA")
    if email and senha:
        _criar_ou_promover(email, senha)


def registrar_comandos(app: Flask) -> None:
    @app.cli.command("criar-admin")
    @click.argument("email")
    @click.password_option()
    def criar_admin(email: str, password: str):
        """Cria a conta da equipe do projeto, ou promove uma conta existente."""
        resultado = _criar_ou_promover(email, password)
        click.echo(f"Conta {email} {resultado} como administradora.")
