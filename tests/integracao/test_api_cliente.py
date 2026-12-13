"""Rotas do cliente: códigos HTTP e formato de erro da tabela do enunciado."""

import pytest


def erro(resposta) -> tuple[int, str]:
    corpo = resposta.json()
    assert set(corpo) >= {"erro", "mensagem"}
    return resposta.status_code, corpo["erro"]


def test_status_inicial(api):
    assert api.get("/status").json() == {
        "estado": "PRONTA",
        "credito": 0.0,
        "pedidoAtualId": None,
        "preparosDesdeLimpeza": 0,
        "ultimaLimpeza": None,
    }


@pytest.mark.parametrize(
    "corpo",
    [{"valor": 3}, {"valor": 0.25}, {"valor": "abc"}, {}, {"valor": None}],
)
def test_credito_invalido_retorna_400(api, corpo):
    assert erro(api.post("/credito", json=corpo))[0] == 400


def test_credito_nao_aceito_informa_valores_permitidos(api):
    corpo = api.post("/credito", json={"valor": 3}).json()
    assert corpo["erro"] == "VALOR_NAO_ACEITO"
    assert "R$ 0,50" in corpo["mensagem"]


def test_credito_acima_de_50_retorna_422(api):
    for _ in range(2):
        api.post("/credito", json={"valor": 20})
    api.post("/credito", json={"valor": 10})
    assert erro(api.post("/credito", json={"valor": 0.5})) == (422, "LIMITE_CREDITO_EXCEDIDO")


def test_corpo_que_nao_e_json_retorna_400(api):
    resposta = api.post("/credito", content="valor=10", headers={"Content-Type": "text/plain"})
    assert resposta.status_code == 400


def test_bebida_inexistente_retorna_404(api):
    assert erro(api.post("/pedidos", json={"produtoId": 99, "acucar": 0})) == (
        404,
        "PRODUTO_NAO_ENCONTRADO",
    )


@pytest.mark.parametrize(
    "corpo",
    [
        {"produtoId": 1, "acucar": 4},
        {"produtoId": 1, "acucar": -1},
        {"produtoId": 1, "acucar": "dois"},
        {"produtoId": 1, "acucar": 1.5},
        {"produtoId": "1", "acucar": 0},
        {"acucar": 0},
    ],
)
def test_pedido_com_dados_invalidos_retorna_400(api, corpo):
    resposta = api.post("/pedidos", json=corpo)
    assert erro(resposta) == (400, "DADOS_INVALIDOS")
    assert resposta.json()["detalhes"]


def test_acucar_e_opcional_e_vale_zero(api):
    api.post("/credito", json={"valor": 5})
    resposta = api.post("/pedidos", json={"produtoId": 1})
    assert (resposta.status_code, resposta.json()["acucar"]) == (201, 0)


def test_estoque_insuficiente_retorna_409(api, relogio):
    # 6 cafés com leite consomem 900 ml: sobram 100 ml de leite.
    api.post("/credito", json={"valor": 20})
    api.post("/credito", json={"valor": 20})
    for _ in range(6):
        assert api.post("/pedidos", json={"produtoId": 3}).status_code == 201
        relogio.avancar(10)

    disponivel = {p["id"]: p["disponivel"] for p in api.get("/produtos").json()}
    assert disponivel[3] is False  # café com leite precisa de 150 ml
    assert disponivel[4] is True  # cappuccino precisa de exatamente 100 ml
    api.post("/credito", json={"valor": 5})  # crédito 9,00 cobre o preço: o bloqueio é o estoque
    assert erro(api.post("/pedidos", json={"produtoId": 3})) == (409, "ESTOQUE_INSUFICIENTE")
    assert api.get("/status").json()["credito"] == 9.0


def test_pedido_em_manutencao_retorna_503(api, auth):
    api.post("/operador/manutencao", json={"acao": "entrar"}, headers=auth)
    assert erro(api.post("/pedidos", json={"produtoId": 1})) == (503, "EM_MANUTENCAO")
    assert erro(api.post("/credito", json={"valor": 1})) == (503, "EM_MANUTENCAO")


def test_pedido_aguardando_limpeza_retorna_503(api, relogio):
    for _ in range(30):
        api.post("/credito", json={"valor": 5})
        assert api.post("/pedidos", json={"produtoId": 1}).status_code == 201
        relogio.avancar(5)
        api.post("/troco")
    assert api.get("/status").json()["estado"] == "AGUARDANDO_LIMPEZA"
    assert erro(api.post("/pedidos", json={"produtoId": 1})) == (503, "AGUARDANDO_LIMPEZA")


def test_consultar_pedido(api, relogio):
    api.post("/credito", json={"valor": 5})
    criado = api.post("/pedidos", json={"produtoId": 1, "acucar": 1}).json()
    resposta = api.get(f"/pedidos/{criado['id']}")
    assert resposta.status_code == 200
    assert resposta.json()["status"] == "EM_PREPARO"
    assert resposta.json()["finalizadoEm"] is None


def test_consultar_pedido_inexistente_retorna_404(api):
    assert erro(api.get("/pedidos/123")) == (404, "PEDIDO_NAO_ENCONTRADO")


def test_id_de_pedido_nao_numerico_retorna_400(api):
    assert erro(api.get("/pedidos/abc"))[0] == 400


def test_cancelar_pedido(api, auth):
    api.post("/credito", json={"valor": 10})
    criado = api.post("/pedidos", json={"produtoId": 4, "acucar": 2}).json()
    resposta = api.post(f"/pedidos/{criado['id']}/cancelar")
    assert resposta.status_code == 200
    assert (resposta.json()["status"], resposta.json()["credito"]) == ("CANCELADO", 10.0)
    assert api.get("/status").json()["estado"] == "PRONTA"
    leite = api.get("/operador/estoque", headers=auth).json()["reservatorios"][2]
    assert leite["atual"] == 900


def test_cancelar_pedido_concluido_retorna_409(api, relogio):
    api.post("/credito", json={"valor": 5})
    criado = api.post("/pedidos", json={"produtoId": 1}).json()
    relogio.avancar(5)
    assert erro(api.post(f"/pedidos/{criado['id']}/cancelar")) == (409, "PEDIDO_NAO_CANCELAVEL")


def test_cancelar_pedido_inexistente_retorna_404(api):
    assert erro(api.post("/pedidos/9/cancelar"))[0] == 404


def test_rota_e_metodo_inexistentes_usam_formato_padrao(api):
    assert erro(api.get("/nao-existe")) == (404, "ROTA_NAO_ENCONTRADA")
    assert erro(api.delete("/produtos")) == (405, "METODO_NAO_PERMITIDO")


def test_documentacao_openapi_disponivel(api):
    resposta = api.get("/openapi.json")
    assert resposta.status_code == 200
    rotas = resposta.json()["paths"]
    for rota in [
        "/produtos",
        "/status",
        "/credito",
        "/troco",
        "/pedidos",
        "/pedidos/{pedido_id}",
        "/pedidos/{pedido_id}/cancelar",
        "/operador/login",
        "/operador/estoque",
        "/operador/estoque/reabastecer",
        "/operador/produtos/{produto_id}/preco",
        "/operador/manutencao",
        "/operador/limpeza",
        "/operador/relatorio",
    ]:
        assert rota in rotas
    assert api.get("/docs").status_code == 200
