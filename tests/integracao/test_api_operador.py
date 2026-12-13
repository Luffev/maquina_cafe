"""Rotas do operador: autenticação, estoque, preço, manutenção, limpeza e relatório."""

import pytest

from tests.conftest import SENHA, USUARIO

ROTAS_PROTEGIDAS = [
    ("get", "/operador/estoque", None),
    ("post", "/operador/estoque/reabastecer", {"item": "agua", "quantidade": 1}),
    ("put", "/operador/produtos/1/preco", {"preco": 5}),
    ("post", "/operador/manutencao", {"acao": "entrar"}),
    ("post", "/operador/limpeza", None),
    ("get", "/operador/relatorio", None),
]


@pytest.mark.parametrize(("metodo", "rota", "corpo"), ROTAS_PROTEGIDAS)
@pytest.mark.parametrize(
    "cabecalho", [{}, {"Authorization": "Bearer invalido"}, {"Authorization": "Basic abc"}]
)
def test_rotas_do_operador_exigem_token_valido(api, metodo, rota, corpo, cabecalho):
    resposta = api.request(metodo, rota, json=corpo, headers=cabecalho)
    assert resposta.status_code == 401
    assert resposta.json()["erro"] == "NAO_AUTORIZADO"
    assert resposta.headers["WWW-Authenticate"] == "Bearer"


def test_login(api):
    resposta = api.post("/operador/login", json={"usuario": USUARIO, "senha": SENHA})
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["tipo"] == "Bearer"
    assert corpo["token"]
    assert corpo["expiraEm"]


def test_login_com_senha_errada_retorna_401(api):
    resposta = api.post("/operador/login", json={"usuario": USUARIO, "senha": "x"})
    assert (resposta.status_code, resposta.json()["erro"]) == (401, "CREDENCIAIS_INVALIDAS")


def test_login_sem_campos_retorna_400(api):
    assert api.post("/operador/login", json={"usuario": USUARIO}).status_code == 400


def test_token_expirado_retorna_401(api, auth, relogio):
    relogio.avancar(8 * 60 * 60)
    assert api.get("/operador/estoque", headers=auth).status_code == 401


def test_estoque_mostra_alertas(api, auth):
    corpo = api.get("/operador/estoque", headers=auth).json()
    assert corpo["alertas"] == []
    assert corpo["reservatorios"][5] == {
        "item": "copos",
        "atual": 50,
        "capacidade": 50,
        "limiteAlerta": 10,
        "nivelBaixo": False,
    }


def test_reabastecer_fluxo_completo(api, auth, relogio):
    api.post("/credito", json={"valor": 10})
    api.post("/pedidos", json={"produtoId": 4, "acucar": 2})
    relogio.avancar(12)

    fora = api.post(
        "/operador/estoque/reabastecer", json={"item": "leite", "quantidade": 100}, headers=auth
    )
    assert (fora.status_code, fora.json()["erro"]) == (409, "FORA_DE_MANUTENCAO")

    assert (
        api.post("/operador/manutencao", json={"acao": "entrar"}, headers=auth).json()["estado"]
        == "MANUTENCAO"
    )

    acima = api.post(
        "/operador/estoque/reabastecer", json={"item": "leite", "quantidade": 101}, headers=auth
    )
    assert (acima.status_code, acima.json()["erro"]) == (422, "CAPACIDADE_EXCEDIDA")

    ok = api.post(
        "/operador/estoque/reabastecer", json={"item": "leite", "quantidade": 100}, headers=auth
    )
    assert ok.status_code == 200
    assert ok.json()["atual"] == 1000

    assert (
        api.post("/operador/manutencao", json={"acao": "sair"}, headers=auth).json()["estado"]
        == "PRONTA"
    )


@pytest.mark.parametrize(
    "corpo",
    [
        {"item": "cha", "quantidade": 10},
        {"item": "leite", "quantidade": 0},
        {"item": "leite", "quantidade": "10"},
    ],
)
def test_reabastecer_com_dados_invalidos_retorna_400(api, auth, corpo):
    api.post("/operador/manutencao", json={"acao": "entrar"}, headers=auth)
    assert api.post("/operador/estoque/reabastecer", json=corpo, headers=auth).status_code == 400


def test_alterar_preco(api, auth):
    resposta = api.put("/operador/produtos/1/preco", json={"preco": 3.5}, headers=auth)
    assert (resposta.status_code, resposta.json()["preco"]) == (200, 3.5)
    assert api.get("/produtos").json()[0]["preco"] == 3.5


@pytest.mark.parametrize(
    ("produto", "corpo", "codigo"),
    [
        (1, {"preco": 0}, 400),
        (1, {"preco": -2}, 400),
        (1, {"preco": 1.234}, 400),
        (99, {"preco": 5}, 404),
    ],
)
def test_alterar_preco_invalido(api, auth, produto, corpo, codigo):
    assert (
        api.put(f"/operador/produtos/{produto}/preco", json=corpo, headers=auth).status_code
        == codigo
    )


def test_acao_de_manutencao_invalida_retorna_400(api, auth):
    assert (
        api.post("/operador/manutencao", json={"acao": "pausar"}, headers=auth).status_code == 400
    )


def test_sair_da_manutencao_sem_estar_retorna_409(api, auth):
    resposta = api.post("/operador/manutencao", json={"acao": "sair"}, headers=auth)
    assert (resposta.status_code, resposta.json()["erro"]) == (409, "FORA_DE_MANUTENCAO")


def test_limpeza_obrigatoria_ponta_a_ponta(api, auth, relogio):
    for _ in range(30):
        api.post("/credito", json={"valor": 5})
        api.post("/pedidos", json={"produtoId": 1})
        relogio.avancar(5)
        api.post("/troco")
    assert api.get("/status").json()["estado"] == "AGUARDANDO_LIMPEZA"

    assert api.post("/operador/limpeza", headers=auth).status_code == 409
    api.post("/operador/manutencao", json={"acao": "entrar"}, headers=auth)
    limpeza = api.post("/operador/limpeza", headers=auth).json()
    assert (limpeza["preparosDesdeLimpeza"], limpeza["ultimaLimpeza"]) == (0, "2026-03-10T14:32:30")
    assert (
        api.post("/operador/manutencao", json={"acao": "sair"}, headers=auth).json()["estado"]
        == "PRONTA"
    )

    api.post("/credito", json={"valor": 5})
    assert api.post("/pedidos", json={"produtoId": 1}).status_code == 201


def test_relatorio(api, auth, relogio):
    api.post("/credito", json={"valor": 20})
    api.post("/pedidos", json={"produtoId": 4})
    relogio.avancar(12)
    cancelado = api.post("/pedidos", json={"produtoId": 5}).json()
    api.post(f"/pedidos/{cancelado['id']}/cancelar")

    resposta = api.get(
        "/operador/relatorio", params={"inicio": "2026-03-10", "fim": "2026-03-10"}, headers=auth
    )
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert (corpo["inicio"], corpo["fim"]) == ("2026-03-10", "2026-03-10")
    assert (corpo["quantidadeTotal"], corpo["faturamentoTotal"]) == (1, 6.5)
    assert corpo["porBebida"][3] == {
        "produtoId": 4,
        "produto": "Cappuccino",
        "quantidade": 1,
        "faturamento": 6.5,
    }

    outro_dia = api.get("/operador/relatorio", params={"inicio": "2026-03-11"}, headers=auth).json()
    assert outro_dia["quantidadeTotal"] == 0


@pytest.mark.parametrize(
    "params", [{"inicio": "ontem"}, {"inicio": "2026-03-12", "fim": "2026-03-11"}]
)
def test_relatorio_com_periodo_invalido_retorna_400(api, auth, params):
    assert api.get("/operador/relatorio", params=params, headers=auth).status_code == 400
