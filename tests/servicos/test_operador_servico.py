"""Casos de uso do operador (RN07 a RN10, RN12)."""

from datetime import date

import pytest

from app.dominio.estoque import Item
from app.dominio.excecoes import (
    Conflito,
    DadosInvalidos,
    LimiteExcedido,
    RecursoNaoEncontrado,
)

EXPRESSO, CAPPUCCINO, CHOCOLATE = 1, 4, 5


def comprar(cliente, relogio, produto_id, concluir=True):
    cliente.inserir_credito(10)
    pedido = cliente.criar_pedido(produto_id, 0).pedido
    if concluir:
        relogio.avancar(15)
    cliente.devolver_troco()
    return pedido


# ------------------------------------------------------------------ estoque


def test_estoque_inicial_cheio_e_sem_alertas(operador):
    estoque = operador.consultar_estoque()
    assert [(r.item, r.atual, r.capacidade, r.limite_alerta) for r in estoque.reservatorios] == [
        (Item.AGUA, 2000, 2000, 400),
        (Item.CAFE, 500, 500, 100),
        (Item.LEITE, 1000, 1000, 200),
        (Item.CHOCOLATE, 400, 400, 80),
        (Item.ACUCAR, 300, 300, 60),
        (Item.COPOS, 50, 50, 10),
    ]
    assert estoque.alertas == []


def test_estoque_aponta_alerta_abaixo_do_limite(operador, definir_estoque):
    definir_estoque(Item.COPOS, 9)
    definir_estoque(Item.CAFE, 100)
    assert operador.consultar_estoque().alertas == [Item.COPOS]


# ------------------------------------------------------ RN09 reabastecimento


def test_reabastecer_fora_de_manutencao_e_recusado(operador, definir_estoque):
    definir_estoque(Item.LEITE, 500)
    with pytest.raises(Conflito) as excecao:
        operador.reabastecer("leite", 100)
    assert excecao.value.codigo == "FORA_DE_MANUTENCAO"


def test_reabastecer_ate_exatamente_a_capacidade(operador, definir_estoque):
    definir_estoque(Item.LEITE, 500)
    operador.entrar_manutencao()
    situacao = operador.reabastecer("leite", 500)
    assert (situacao.atual, situacao.nivel_baixo) == (1000, False)


def test_reabastecer_acima_da_capacidade_e_recusado(operador, definir_estoque):
    definir_estoque(Item.LEITE, 500)
    operador.entrar_manutencao()
    with pytest.raises(LimiteExcedido) as excecao:
        operador.reabastecer(Item.LEITE, 501)
    assert excecao.value.codigo == "CAPACIDADE_EXCEDIDA"
    assert "Cabem no máximo 500 ml" in excecao.value.mensagem
    assert operador.consultar_estoque().reservatorios[2].atual == 500


@pytest.mark.parametrize(
    ("item", "quantidade"), [("cha", 10), ("leite", 0), ("leite", -5), ("leite", True)]
)
def test_reabastecer_com_dados_invalidos(operador, item, quantidade):
    operador.entrar_manutencao()
    with pytest.raises(DadosInvalidos):
        operador.reabastecer(item, quantidade)


# ------------------------------------------------------------- RN10 preços


def test_novo_preco_vale_para_novos_pedidos(cliente, operador, relogio):
    antigo = comprar(cliente, relogio, EXPRESSO)
    produto = operador.alterar_preco(EXPRESSO, "3.50")
    assert (produto.preco_centavos, produto.disponivel) == (350, True)

    cliente.inserir_credito(5)
    novo = cliente.criar_pedido(EXPRESSO, 0)
    assert novo.credito_centavos == 150
    assert cliente.consultar_pedido(antigo.id).preco_centavos == 400


@pytest.mark.parametrize("preco", [0, -1, "0.001", "abc"])
def test_preco_precisa_ser_positivo_com_duas_casas(operador, preco):
    with pytest.raises(DadosInvalidos):
        operador.alterar_preco(EXPRESSO, preco)


def test_preco_de_bebida_inexistente(operador):
    with pytest.raises(RecursoNaoEncontrado):
        operador.alterar_preco(99, 5)


# ---------------------------------------------- RN07 e RN08 manutenção/limpeza


def test_ciclo_entrar_e_sair_da_manutencao(operador):
    assert operador.entrar_manutencao().estado == "MANUTENCAO"
    assert operador.sair_manutencao().estado == "PRONTA"


def test_nao_entra_em_manutencao_durante_preparo(cliente, operador):
    cliente.inserir_credito(5)
    cliente.criar_pedido(EXPRESSO, 0)
    with pytest.raises(Conflito):
        operador.entrar_manutencao()


def test_entra_em_manutencao_depois_que_o_preparo_termina(cliente, operador, relogio):
    comprar(cliente, relogio, EXPRESSO)
    assert operador.entrar_manutencao().estado == "MANUTENCAO"


def test_nao_entra_duas_vezes(operador):
    operador.entrar_manutencao()
    with pytest.raises(Conflito):
        operador.entrar_manutencao()


def test_nao_sai_sem_ter_entrado(operador):
    with pytest.raises(Conflito):
        operador.sair_manutencao()


def test_limpeza_fora_de_manutencao_e_recusada(operador):
    with pytest.raises(Conflito):
        operador.registrar_limpeza()


def test_sair_sem_limpar_volta_para_aguardando_limpeza(operador, definir_preparos):
    definir_preparos(30)
    operador.entrar_manutencao()
    assert operador.sair_manutencao().estado == "AGUARDANDO_LIMPEZA"


def test_fluxo_completo_de_limpeza(operador, definir_preparos, relogio):
    definir_preparos(30)
    operador.entrar_manutencao()
    status = operador.registrar_limpeza()
    assert (status.preparos_desde_limpeza, status.ultima_limpeza) == (0, relogio.agora())
    assert operador.sair_manutencao().estado == "PRONTA"


# ----------------------------------------------------------- RN12 relatório


def test_relatorio_conta_apenas_pedidos_concluidos(cliente, operador, relogio):
    comprar(cliente, relogio, EXPRESSO)
    comprar(cliente, relogio, EXPRESSO)
    comprar(cliente, relogio, CAPPUCCINO)
    cancelado = comprar(cliente, relogio, CHOCOLATE, concluir=False)
    cliente.cancelar_pedido(cancelado.id)
    comprar(cliente, relogio, CHOCOLATE, concluir=False)  # ainda em preparo

    relatorio = operador.gerar_relatorio()

    assert (relatorio.quantidade_total, relatorio.faturamento_total_centavos) == (3, 1450)
    por_bebida = {
        v.produto_id: (v.quantidade, v.faturamento_centavos) for v in relatorio.por_bebida
    }
    assert por_bebida == {1: (2, 800), 2: (0, 0), 3: (0, 0), 4: (1, 650), 5: (0, 0)}


def test_relatorio_filtra_por_periodo_inclusivo(cliente, operador, relogio):
    comprar(cliente, relogio, EXPRESSO)  # 10/03
    relogio.avancar(dias=1)
    comprar(cliente, relogio, CAPPUCCINO)  # 11/03
    relogio.avancar(dias=1)
    comprar(cliente, relogio, CHOCOLATE)  # 12/03

    dia_11 = operador.gerar_relatorio(date(2026, 3, 11), date(2026, 3, 11))
    assert (dia_11.quantidade_total, dia_11.faturamento_total_centavos) == (1, 650)

    a_partir_do_11 = operador.gerar_relatorio(inicio=date(2026, 3, 11))
    assert a_partir_do_11.quantidade_total == 2

    ate_o_11 = operador.gerar_relatorio(fim=date(2026, 3, 11))
    assert ate_o_11.faturamento_total_centavos == 1050


def test_relatorio_inclui_pedido_que_terminou_desde_a_ultima_consulta(cliente, operador, relogio):
    comprar(cliente, relogio, EXPRESSO, concluir=False)
    assert operador.gerar_relatorio().quantidade_total == 0
    relogio.avancar(5)
    assert operador.gerar_relatorio().quantidade_total == 1


def test_relatorio_com_periodo_invertido(operador):
    with pytest.raises(DadosInvalidos) as excecao:
        operador.gerar_relatorio(date(2026, 3, 12), date(2026, 3, 11))
    assert excecao.value.codigo == "PERIODO_INVALIDO"


def test_relatorio_usa_o_preco_cobrado_em_cada_pedido(cliente, operador, relogio):
    comprar(cliente, relogio, EXPRESSO)  # cobrado a R$ 4,00
    operador.alterar_preco(EXPRESSO, 3)
    comprar(cliente, relogio, EXPRESSO)  # cobrado a R$ 3,00

    expresso = operador.gerar_relatorio().por_bebida[0]

    assert (expresso.quantidade, expresso.faturamento_centavos) == (2, 700)


def test_reabastecer_copos_ate_a_capacidade(operador, definir_estoque):
    definir_estoque(Item.COPOS, 8)

    assert operador.consultar_estoque().alertas == [Item.COPOS]

    operador.entrar_manutencao()
    situacao = operador.reabastecer("copos", 42)

    assert (situacao.atual, situacao.nivel_baixo) == (50, False)

    with pytest.raises(LimiteExcedido):
        operador.reabastecer("copos", 1)
