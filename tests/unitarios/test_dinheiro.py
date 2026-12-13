"""Conversão de valores monetários: partições válidas/inválidas e casas decimais."""

from decimal import Decimal

import pytest

from app.dominio.dinheiro import formatar_reais, para_centavos, para_reais
from app.dominio.excecoes import DadosInvalidos


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        (0.5, 50),
        (1, 100),
        ("10.00", 1000),
        (Decimal("20"), 2000),
        (Decimal("6.50"), 650),
        (0.1, 10),
        (0, 0),
    ],
)
def test_converte_valores_validos_para_centavos(entrada, esperado):
    assert para_centavos(entrada) == esperado


@pytest.mark.parametrize(
    "entrada", ["abc", "", None, True, float("nan"), float("inf"), "0.505", Decimal("1.001")]
)
def test_rejeita_valores_invalidos(entrada):
    with pytest.raises(DadosInvalidos):
        para_centavos(entrada)


@pytest.mark.parametrize(
    ("centavos", "texto"),
    [(350, "R$ 3,50"), (0, "R$ 0,00"), (5000, "R$ 50,00"), (5, "R$ 0,05"), (-50, "-R$ 0,50")],
)
def test_formata_no_padrao_brasileiro(centavos, texto):
    assert formatar_reais(centavos) == texto


def test_converte_centavos_para_reais():
    assert para_reais(650) == 6.5
