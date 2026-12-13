"""Casos de uso do cliente (RN01 a RN07, RN10) contra um banco SQLite em memória."""

from datetime import timedelta

import pytest

from app.dominio.estoque import Item
from app.dominio.excecoes import (
    Conflito,
    CreditoInsuficiente,
    DadosInvalidos,
    LimiteExcedido,
    MaquinaIndisponivel,
    RecursoNaoEncontrado,
)

EXPRESSO, LONGO, COM_LEITE, CAPPUCCINO, CHOCOLATE = 1, 2, 3, 4, 5


def niveis(operador) -> dict[Item, int]:
    return {r.item: r.atual for r in operador.consultar_estoque().reservatorios}


def preparar_e_concluir(cliente, relogio, produto_id=EXPRESSO, vezes=1):
    """Insere o crédito, pede e espera o preparo terminar, ``vezes`` vezes."""
    for _ in range(vezes):
        cliente.inserir_credito(5)
        pedido = cliente.criar_pedido(produto_id, 0).pedido
        relogio.avancar((pedido.previsao_termino - pedido.criado_em).total_seconds())
        cliente.devolver_troco()


# ----------------------------------------------------------- RN10 cardápio


def test_cardapio_tem_as_cinco_bebidas_com_precos_de_fabrica(cliente):
    produtos = cliente.listar_produtos()
    assert [(p.id, p.nome, p.preco_centavos, p.tempo_preparo_s) for p in produtos] == [
        (1, "Café expresso", 400, 5),
        (2, "Café longo", 450, 8),
        (3, "Café com leite", 600, 10),
        (4, "Cappuccino", 650, 12),
        (5, "Chocolate quente", 700, 12),
    ]
    assert all(p.disponivel for p in produtos)


def test_cardapio_marca_indisponivel_bebida_sem_estoque(cliente, definir_estoque):
    definir_estoque(Item.LEITE, 99)
    disponibilidade = {p.id: p.disponivel for p in cliente.listar_produtos()}
    assert disponibilidade == {
        EXPRESSO: True,
        LONGO: True,
        COM_LEITE: False,
        CAPPUCCINO: False,
        CHOCOLATE: False,
    }


def test_sem_copos_nada_fica_disponivel(cliente, definir_estoque):
    definir_estoque(Item.COPOS, 0)
    assert not any(p.disponivel for p in cliente.listar_produtos())


# -------------------------------------------------------------- RN01 crédito


@pytest.mark.parametrize(
    ("valor", "centavos"), [(0.5, 50), (1, 100), (2, 200), (5, 500), (10, 1000), (20, 2000)]
)
def test_aceita_cada_valor_de_credito_permitido(cliente, valor, centavos):
    assert cliente.inserir_credito(valor) == centavos


@pytest.mark.parametrize("valor", [0, 0.25, 0.49, 0.51, 3, 50, 100, -1])
def test_rejeita_valores_de_credito_nao_aceitos(cliente, valor):
    with pytest.raises(DadosInvalidos) as excecao:
        cliente.inserir_credito(valor)
    assert excecao.value.codigo in {"VALOR_NAO_ACEITO", "DADOS_INVALIDOS"}
    assert cliente.consultar_status().credito_centavos == 0


def test_credito_acumula_ate_exatamente_cinquenta_reais(cliente):
    for valor in (20, 20, 5, 2, 2, 0.5):
        cliente.inserir_credito(valor)
    assert cliente.inserir_credito(0.5) == 5000


def test_credito_nao_pode_passar_de_cinquenta_reais(cliente):
    cliente.inserir_credito(20)
    cliente.inserir_credito(20)
    cliente.inserir_credito(10)
    with pytest.raises(LimiteExcedido) as excecao:
        cliente.inserir_credito(0.5)
    assert excecao.value.codigo == "LIMITE_CREDITO_EXCEDIDO"
    assert cliente.consultar_status().credito_centavos == 5000


def test_credito_recusado_enquanto_prepara(cliente):
    cliente.inserir_credito(5)
    cliente.criar_pedido(EXPRESSO, 0)
    with pytest.raises(Conflito) as excecao:
        cliente.inserir_credito(1)
    assert excecao.value.codigo == "MAQUINA_OCUPADA"


def test_credito_recusado_em_manutencao(cliente, operador):
    operador.entrar_manutencao()
    with pytest.raises(MaquinaIndisponivel):
        cliente.inserir_credito(1)


# ---------------------------------------------------------------- RN06 troco


def test_troco_devolve_todo_o_credito_e_zera(cliente):
    cliente.inserir_credito(10)
    cliente.inserir_credito(0.5)
    assert cliente.devolver_troco() == 1050
    assert cliente.consultar_status().credito_centavos == 0


def test_troco_sem_credito_devolve_zero(cliente):
    assert cliente.devolver_troco() == 0


def test_troco_funciona_durante_o_preparo(cliente):
    cliente.inserir_credito(10)
    cliente.criar_pedido(EXPRESSO, 0)
    assert cliente.devolver_troco() == 600


# --------------------------------------------------- RN02 e RN03 pedido


def test_pedido_debita_credito_e_estoque_do_exemplo(cliente, operador, relogio):
    cliente.inserir_credito(10)
    resultado = cliente.criar_pedido(CAPPUCCINO, 2)

    assert resultado.credito_centavos == 350
    assert resultado.pedido.status == "EM_PREPARO"
    assert resultado.pedido.preco_centavos == 650
    assert resultado.pedido.previsao_termino == relogio.agora() + timedelta(seconds=12)
    assert niveis(operador) == {
        Item.AGUA: 1960,
        Item.CAFE: 492,
        Item.LEITE: 900,
        Item.CHOCOLATE: 395,
        Item.ACUCAR: 290,
        Item.COPOS: 49,
    }
    assert cliente.consultar_status().estado == "PREPARANDO"


def test_credito_exatamente_igual_ao_preco_e_aceito(cliente):
    cliente.inserir_credito(2)
    cliente.inserir_credito(2)
    assert cliente.criar_pedido(EXPRESSO, 0).credito_centavos == 0


def test_credito_insuficiente(cliente):
    cliente.inserir_credito(2)
    cliente.inserir_credito(1)
    cliente.inserir_credito(0.5)
    with pytest.raises(CreditoInsuficiente) as excecao:
        cliente.criar_pedido(EXPRESSO, 0)
    assert excecao.value.mensagem == "Crédito de R$ 3,50 não cobre o preço de R$ 4,00."


def test_bebida_inexistente(cliente):
    with pytest.raises(RecursoNaoEncontrado) as excecao:
        cliente.criar_pedido(99, 0)
    assert excecao.value.codigo == "PRODUTO_NAO_ENCONTRADO"


@pytest.mark.parametrize("acucar", [-1, 4])
def test_acucar_fora_da_faixa(cliente, acucar):
    cliente.inserir_credito(5)
    with pytest.raises(DadosInvalidos):
        cliente.criar_pedido(EXPRESSO, acucar)


def test_estoque_insuficiente_nao_cobra_nem_consome(cliente, operador, definir_estoque):
    definir_estoque(Item.COPOS, 0)
    cliente.inserir_credito(5)
    antes = niveis(operador)
    with pytest.raises(Conflito) as excecao:
        cliente.criar_pedido(EXPRESSO, 0)
    assert excecao.value.codigo == "ESTOQUE_INSUFICIENTE"
    assert "copos" in excecao.value.mensagem
    assert cliente.consultar_status().credito_centavos == 500
    assert niveis(operador) == antes
    assert cliente.consultar_status().estado == "PRONTA"


@pytest.mark.parametrize(
    ("acucar_disponivel", "porcoes", "aceito"), [(15, 3, True), (14, 3, False), (14, 2, True)]
)
def test_acucar_escolhido_precisa_haver_no_estoque(
    cliente, definir_estoque, acucar_disponivel, porcoes, aceito
):
    definir_estoque(Item.ACUCAR, acucar_disponivel)
    cliente.inserir_credito(5)
    if aceito:
        cliente.criar_pedido(EXPRESSO, porcoes)
    else:
        with pytest.raises(Conflito):
            cliente.criar_pedido(EXPRESSO, porcoes)


def test_segundo_pedido_durante_preparo_e_recusado(cliente):
    cliente.inserir_credito(10)
    cliente.criar_pedido(EXPRESSO, 0)
    with pytest.raises(Conflito) as excecao:
        cliente.criar_pedido(EXPRESSO, 0)
    assert excecao.value.codigo == "MAQUINA_OCUPADA"


def test_maquina_ocupada_tem_precedencia_sobre_credito_insuficiente(cliente):
    cliente.inserir_credito(5)
    cliente.criar_pedido(EXPRESSO, 0)
    with pytest.raises(Conflito):
        cliente.criar_pedido(CHOCOLATE, 0)


def test_pedido_recusado_em_manutencao(cliente, operador):
    cliente.inserir_credito(5)
    operador.entrar_manutencao()
    with pytest.raises(MaquinaIndisponivel) as excecao:
        cliente.criar_pedido(EXPRESSO, 0)
    assert excecao.value.codigo == "EM_MANUTENCAO"


# ------------------------------------------------------------ RN04 preparo


def test_pedido_continua_em_preparo_ate_um_segundo_antes(cliente, relogio):
    cliente.inserir_credito(5)
    pedido = cliente.criar_pedido(EXPRESSO, 0).pedido
    relogio.avancar(4)
    assert cliente.consultar_pedido(pedido.id).status == "EM_PREPARO"
    assert cliente.consultar_status().estado == "PREPARANDO"


def test_pedido_conclui_no_horario_previsto(cliente, relogio):
    cliente.inserir_credito(5)
    pedido = cliente.criar_pedido(EXPRESSO, 0).pedido
    relogio.avancar(5)
    concluido = cliente.consultar_pedido(pedido.id)
    assert concluido.status == "CONCLUIDO"
    assert concluido.finalizado_em == pedido.previsao_termino
    status = cliente.consultar_status()
    assert status.estado == "PRONTA"
    assert status.pedido_atual_id is None
    assert status.preparos_desde_limpeza == 1


def test_novo_pedido_e_aceito_depois_do_preparo(cliente, relogio):
    cliente.inserir_credito(10)
    cliente.criar_pedido(EXPRESSO, 0)
    relogio.avancar(5)
    assert cliente.criar_pedido(EXPRESSO, 0).credito_centavos == 200


def test_consultar_pedido_inexistente(cliente):
    with pytest.raises(RecursoNaoEncontrado) as excecao:
        cliente.consultar_pedido(42)
    assert excecao.value.codigo == "PEDIDO_NAO_ENCONTRADO"


# -------------------------------------------------------- RN05 cancelamento


def test_cancelamento_devolve_credito_mas_nao_o_estoque(cliente, operador):
    cliente.inserir_credito(10)
    pedido = cliente.criar_pedido(CAPPUCCINO, 2).pedido
    estoque_apos_pedido = niveis(operador)

    resultado = cliente.cancelar_pedido(pedido.id)

    assert resultado.pedido.status == "CANCELADO"
    assert resultado.credito_centavos == 1000
    assert niveis(operador) == estoque_apos_pedido
    status = cliente.consultar_status()
    assert status.estado == "PRONTA"
    assert status.preparos_desde_limpeza == 0


def test_nao_cancela_pedido_concluido(cliente, relogio):
    cliente.inserir_credito(5)
    pedido = cliente.criar_pedido(EXPRESSO, 0).pedido
    relogio.avancar(5)
    with pytest.raises(Conflito) as excecao:
        cliente.cancelar_pedido(pedido.id)
    assert excecao.value.codigo == "PEDIDO_NAO_CANCELAVEL"


def test_nao_cancela_duas_vezes(cliente):
    cliente.inserir_credito(5)
    pedido = cliente.criar_pedido(EXPRESSO, 0).pedido
    cliente.cancelar_pedido(pedido.id)
    with pytest.raises(Conflito):
        cliente.cancelar_pedido(pedido.id)


def test_cancelar_pedido_inexistente(cliente):
    with pytest.raises(RecursoNaoEncontrado):
        cliente.cancelar_pedido(7)


# ---------------------------------------------------- RN07 limpeza obrigatória


def test_vinte_e_nove_preparos_mantem_a_maquina_pronta(cliente, relogio):
    preparar_e_concluir(cliente, relogio, vezes=29)
    status = cliente.consultar_status()
    assert (status.estado, status.preparos_desde_limpeza) == ("PRONTA", 29)


def test_trigesimo_preparo_exige_limpeza(cliente, relogio):
    preparar_e_concluir(cliente, relogio, vezes=30)
    status = cliente.consultar_status()
    assert (status.estado, status.preparos_desde_limpeza) == ("AGUARDANDO_LIMPEZA", 30)
    with pytest.raises(MaquinaIndisponivel) as excecao:
        cliente.inserir_credito(5)
    assert excecao.value.codigo == "AGUARDANDO_LIMPEZA"


def test_pedido_cancelado_nao_conta_para_a_limpeza(cliente, definir_preparos):
    definir_preparos(29)
    cliente.inserir_credito(5)
    pedido = cliente.criar_pedido(EXPRESSO, 0).pedido
    cliente.cancelar_pedido(pedido.id)
    status = cliente.consultar_status()
    assert (status.estado, status.preparos_desde_limpeza) == ("PRONTA", 29)


def test_troco_funciona_em_manutencao(cliente, operador):
    cliente.inserir_credito(10)
    operador.entrar_manutencao()
    assert cliente.devolver_troco() == 1000
    assert cliente.consultar_status().credito_centavos == 0


def test_chocolate_quente_nao_consome_cafe(cliente, operador):
    cliente.inserir_credito(10)
    cliente.criar_pedido(CHOCOLATE, 0)
    estoque = niveis(operador)
    assert estoque[Item.CAFE] == 500
    assert estoque[Item.CHOCOLATE] == 370
    
