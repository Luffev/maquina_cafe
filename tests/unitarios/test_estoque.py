"""Regras de consumo e nível de estoque (valores-limite)."""

import pytest

from app.dominio.estoque import (
    Item,
    SituacaoReservatorio,
    bebida_disponivel,
    calcular_consumo,
    itens_faltantes,
    validar_porcoes_acucar,
)
from app.dominio.excecoes import DadosInvalidos

CAPPUCCINO = {Item.AGUA: 40, Item.CAFE: 8, Item.LEITE: 100, Item.CHOCOLATE: 5}
CHOCOLATE_QUENTE = {Item.AGUA: 50, Item.CAFE: 0, Item.LEITE: 120, Item.CHOCOLATE: 30}


@pytest.mark.parametrize("porcoes", [0, 1, 2, 3])
def test_aceita_porcoes_de_acucar_na_faixa(porcoes):
    validar_porcoes_acucar(porcoes)


@pytest.mark.parametrize("porcoes", [-1, 4, 100, True, 1.5, "2"])
def test_rejeita_porcoes_fora_da_faixa_ou_nao_inteiras(porcoes):
    with pytest.raises(DadosInvalidos):
        validar_porcoes_acucar(porcoes)


def test_consumo_do_cappuccino_do_exemplo_do_enunciado():
    assert calcular_consumo(CAPPUCCINO, 2) == {
        Item.AGUA: 40,
        Item.CAFE: 8,
        Item.LEITE: 100,
        Item.CHOCOLATE: 5,
        Item.ACUCAR: 10,
        Item.COPOS: 1,
    }


def test_consumo_ignora_ingredientes_zerados_e_acucar_zero():
    assert calcular_consumo(CHOCOLATE_QUENTE, 0) == {
        Item.AGUA: 50,
        Item.LEITE: 120,
        Item.CHOCOLATE: 30,
        Item.COPOS: 1,
    }


def test_consumo_rejeita_acucar_invalido():
    with pytest.raises(DadosInvalidos):
        calcular_consumo(CAPPUCCINO, 4)


def test_nivel_exatamente_igual_ao_consumo_nao_falta():
    consumo = {Item.LEITE: 100, Item.COPOS: 1}
    assert itens_faltantes(consumo, {Item.LEITE: 100, Item.COPOS: 1}) == []


def test_nivel_uma_unidade_abaixo_do_consumo_falta():
    consumo = {Item.LEITE: 100, Item.COPOS: 1}
    assert itens_faltantes(consumo, {Item.LEITE: 99, Item.COPOS: 0}) == [Item.LEITE, Item.COPOS]


def test_item_ausente_nos_niveis_conta_como_zero():
    assert itens_faltantes({Item.COPOS: 1}, {}) == [Item.COPOS]


@pytest.mark.parametrize(("atual", "baixo"), [(399, True), (400, False), (0, True), (2000, False)])
def test_alerta_de_nivel_baixo_e_estritamente_abaixo_do_limite(atual, baixo):
    situacao = SituacaoReservatorio(Item.AGUA, atual, 2000, 400)
    assert situacao.nivel_baixo is baixo
    assert situacao.espaco_livre == 2000 - atual


def test_bebida_disponivel_considera_receita_e_copo():
    niveis = {Item.AGUA: 50, Item.LEITE: 120, Item.CHOCOLATE: 30, Item.COPOS: 1}
    assert bebida_disponivel(CHOCOLATE_QUENTE, niveis)
    assert not bebida_disponivel(CHOCOLATE_QUENTE, {**niveis, Item.COPOS: 0})
