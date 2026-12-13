"""Itens de estoque, cálculo de consumo e verificação de disponibilidade."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from app.dominio.excecoes import DadosInvalidos
from app.dominio.regras import (
    COPOS_POR_BEBIDA,
    GRAMAS_POR_PORCAO_ACUCAR,
    MAX_PORCOES_ACUCAR,
    MIN_PORCOES_ACUCAR,
)


class Item(StrEnum):
    """Reservatórios da máquina."""

    AGUA = "agua"
    CAFE = "cafe"
    LEITE = "leite"
    CHOCOLATE = "chocolate"
    ACUCAR = "acucar"
    COPOS = "copos"


UNIDADES = {
    Item.AGUA: "ml",
    Item.CAFE: "g",
    Item.LEITE: "ml",
    Item.CHOCOLATE: "g",
    Item.ACUCAR: "g",
    Item.COPOS: "un",
}


@dataclass(frozen=True)
class SituacaoReservatorio:
    """Retrato de um reservatório em um instante."""

    item: Item
    atual: int
    capacidade: int
    limite_alerta: int

    @property
    def nivel_baixo(self) -> bool:
        """Alerta de nível baixo: estritamente abaixo do limite."""
        return self.atual < self.limite_alerta

    @property
    def espaco_livre(self) -> int:
        """Quanto ainda cabe no reservatório."""
        return self.capacidade - self.atual


def validar_porcoes_acucar(porcoes: int) -> None:
    """Garante que as porções de açúcar estejam entre 0 e 3.

    Raises:
        DadosInvalidos: se ``porcoes`` não for inteiro ou estiver fora da faixa.
    """
    if isinstance(porcoes, bool) or not isinstance(porcoes, int):
        raise DadosInvalidos("A quantidade de açúcar deve ser um número inteiro.")
    if not MIN_PORCOES_ACUCAR <= porcoes <= MAX_PORCOES_ACUCAR:
        raise DadosInvalidos(
            f"A quantidade de açúcar deve estar entre {MIN_PORCOES_ACUCAR} "
            f"e {MAX_PORCOES_ACUCAR} porções.",
            codigo="ACUCAR_INVALIDO",
        )


def calcular_consumo(receita: Mapping[Item, int], porcoes_acucar: int) -> dict[Item, int]:
    """Soma receita, açúcar escolhido e copo no total a descontar do estoque.

    Args:
        receita: quantidade de cada ingrediente da bebida.
        porcoes_acucar: porções de açúcar (0 a 3).

    Returns:
        Dicionário apenas com os itens de consumo positivo.
    """
    validar_porcoes_acucar(porcoes_acucar)
    consumo = {item: qtd for item, qtd in receita.items() if qtd > 0}
    acucar = porcoes_acucar * GRAMAS_POR_PORCAO_ACUCAR
    if acucar:
        consumo[Item.ACUCAR] = consumo.get(Item.ACUCAR, 0) + acucar
    consumo[Item.COPOS] = consumo.get(Item.COPOS, 0) + COPOS_POR_BEBIDA
    return consumo


def itens_faltantes(consumo: Mapping[Item, int], niveis: Mapping[Item, int]) -> list[Item]:
    """Lista os itens cujo nível atual não cobre o consumo pedido."""
    return [item for item, qtd in consumo.items() if niveis.get(item, 0) < qtd]


def bebida_disponivel(receita: Mapping[Item, int], niveis: Mapping[Item, int]) -> bool:
    """RN10: há estoque para preparar a bebida agora (sem açúcar, com copo)?"""
    return not itens_faltantes(calcular_consumo(receita, 0), niveis)
