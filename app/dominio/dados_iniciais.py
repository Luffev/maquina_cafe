"""Cardápio e reservatórios usados na primeira inicialização da máquina."""

from dataclasses import dataclass

from app.dominio.estoque import Item


@dataclass(frozen=True)
class ProdutoInicial:
    """Bebida do cardápio de fábrica."""

    id: int
    nome: str
    agua: int
    cafe: int
    leite: int
    chocolate: int
    tempo_preparo_s: int
    preco_centavos: int


@dataclass(frozen=True)
class ReservatorioInicial:
    """Reservatório de fábrica: começa cheio."""

    item: Item
    capacidade: int
    limite_alerta: int


PRODUTOS_INICIAIS = (
    ProdutoInicial(1, "Café expresso", 40, 8, 0, 0, 5, 400),
    ProdutoInicial(2, "Café longo", 120, 8, 0, 0, 8, 450),
    ProdutoInicial(3, "Café com leite", 40, 8, 150, 0, 10, 600),
    ProdutoInicial(4, "Cappuccino", 40, 8, 100, 5, 12, 650),
    ProdutoInicial(5, "Chocolate quente", 50, 0, 120, 30, 12, 700),
)

RESERVATORIOS_INICIAIS = (
    ReservatorioInicial(Item.AGUA, 2000, 400),
    ReservatorioInicial(Item.CAFE, 500, 100),
    ReservatorioInicial(Item.LEITE, 1000, 200),
    ReservatorioInicial(Item.CHOCOLATE, 400, 80),
    ReservatorioInicial(Item.ACUCAR, 300, 60),
    ReservatorioInicial(Item.COPOS, 50, 10),
)
