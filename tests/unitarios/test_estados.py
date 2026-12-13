"""Máquina de estados (padrão State): tabela de transições válidas e inválidas."""

import pytest

from app.dominio.estados import NomeEstado, estado_de
from app.dominio.excecoes import Conflito, MaquinaIndisponivel

P, PR, AL, M = (
    NomeEstado.PRONTA,
    NomeEstado.PREPARANDO,
    NomeEstado.AGUARDANDO_LIMPEZA,
    NomeEstado.MANUTENCAO,
)


@pytest.mark.parametrize(
    ("estado", "erro", "codigo"),
    [
        (PR, Conflito, "MAQUINA_OCUPADA"),
        (AL, MaquinaIndisponivel, "AGUARDANDO_LIMPEZA"),
        (M, MaquinaIndisponivel, "EM_MANUTENCAO"),
    ],
)
def test_pedido_e_credito_so_sao_aceitos_em_pronta(estado, erro, codigo):
    with pytest.raises(erro) as excecao:
        estado_de(estado).iniciar_preparo()
    assert excecao.value.codigo == codigo
    with pytest.raises(erro):
        estado_de(estado).validar_insercao_credito()


def test_pronta_aceita_pedido_e_vai_para_preparando():
    estado_de(P).validar_insercao_credito()
    assert estado_de(P).iniciar_preparo() == PR


@pytest.mark.parametrize(("pendente", "destino"), [(False, P), (True, AL)])
def test_fim_do_preparo_respeita_limpeza_pendente(pendente, destino):
    assert estado_de(PR).finalizar_preparo(pendente) == destino


def test_cancelar_preparo_volta_para_pronta():
    assert estado_de(PR).cancelar_preparo() == P


@pytest.mark.parametrize("estado", [P, AL, M])
def test_so_preparando_pode_finalizar_ou_cancelar(estado):
    with pytest.raises(Conflito):
        estado_de(estado).finalizar_preparo(False)
    with pytest.raises(Conflito):
        estado_de(estado).cancelar_preparo()


@pytest.mark.parametrize("estado", [P, AL])
def test_entra_em_manutencao_de_pronta_ou_aguardando_limpeza(estado):
    assert estado_de(estado).entrar_manutencao() == M


@pytest.mark.parametrize(("estado", "codigo"), [(PR, "ESTADO_INVALIDO"), (M, "JA_EM_MANUTENCAO")])
def test_nao_entra_em_manutencao_preparando_ou_ja_em_manutencao(estado, codigo):
    with pytest.raises(Conflito) as excecao:
        estado_de(estado).entrar_manutencao()
    assert excecao.value.codigo == codigo


@pytest.mark.parametrize(("pendente", "destino"), [(False, P), (True, AL)])
def test_sair_da_manutencao_respeita_limpeza_pendente(pendente, destino):
    assert estado_de(M).sair_manutencao(pendente) == destino


@pytest.mark.parametrize("estado", [P, PR, AL])
def test_nao_sai_da_manutencao_sem_estar_nela(estado):
    with pytest.raises(Conflito) as excecao:
        estado_de(estado).sair_manutencao(False)
    assert excecao.value.codigo == "FORA_DE_MANUTENCAO"


@pytest.mark.parametrize("estado", [P, PR, AL])
def test_reabastecer_e_limpar_exigem_manutencao(estado):
    with pytest.raises(Conflito):
        estado_de(estado).validar_operacao_de_manutencao("reabastecer")


def test_manutencao_permite_reabastecer_e_limpar():
    estado_de(M).validar_operacao_de_manutencao("reabastecer")


def test_estado_desconhecido_e_rejeitado():
    with pytest.raises(ValueError):
        estado_de("QUEBRADA")
