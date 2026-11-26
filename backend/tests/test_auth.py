from conftest import auth


def test_cadastro_devolve_token_e_nao_expoe_senha(cliente):
    r = cliente.post("/api/auth/cadastro", json={"nome": "Maria", "email": "Maria@Exemplo.com", "senha": "senha-forte-1", "pin": "1234"})
    assert r.status_code == 201
    corpo = r.get_json()
    assert corpo["conta"] == {"id": corpo["conta"]["id"], "nome": "Maria", "email": "maria@exemplo.com", "papel": "responsavel"}
    assert "senha" not in str(corpo) and "hash" not in str(corpo)


def test_email_repetido_da_conflito(cliente):
    dados = {"nome": "Maria", "email": "maria@exemplo.com", "senha": "senha-forte-1", "pin": "1234"}
    cliente.post("/api/auth/cadastro", json=dados)
    r = cliente.post("/api/auth/cadastro", json=dados)
    assert r.status_code == 409
    assert r.get_json()["codigo"] == "email_em_uso"


def test_validacao_de_pin_senha_e_email(cliente):
    base = {"nome": "Maria", "email": "maria@exemplo.com", "senha": "senha-forte-1", "pin": "1234"}
    r = cliente.post("/api/auth/cadastro", json={**base, "pin": "12a4"})
    assert r.status_code == 422 and r.get_json()["erro"] == "O PIN precisa ter 4 números."
    assert cliente.post("/api/auth/cadastro", json={**base, "senha": "curta"}).status_code == 422
    assert cliente.post("/api/auth/cadastro", json={**base, "email": "sem-arroba"}).status_code == 422


def test_login_com_senha_errada(cliente, familia):
    r = cliente.post("/api/auth/login", json={"email": "maria@exemplo.com", "senha": "errada-123"})
    assert r.status_code == 401
    assert r.get_json()["erro"] == "E-mail ou senha incorretos."


def test_rotas_protegidas_exigem_token(cliente):
    assert cliente.get("/api/criancas").status_code == 401
    assert cliente.get("/api/criancas", headers=auth("token-falso")).status_code == 401


def test_eu_devolve_a_conta_logada(cliente):
    r = cliente.post("/api/auth/cadastro", json={"nome": "Maria", "email": "maria@exemplo.com", "senha": "senha-forte-1", "pin": "1234"})
    eu = cliente.get("/api/eu", headers=auth(r.get_json()["token"])).get_json()
    assert eu["conta"]["nome"] == "Maria"
