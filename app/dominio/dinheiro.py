"""Conversão e formatação de valores monetários.

Internamente todos os valores são guardados em centavos (``int``) para
evitar erros de arredondamento de ponto flutuante.
"""

from decimal import Decimal, InvalidOperation

from app.dominio.excecoes import DadosInvalidos


def para_centavos(valor: object) -> int:
    """Converte um valor em reais para centavos.

    Args:
        valor: número (``int``, ``float``, ``Decimal``) ou texto numérico.

    Returns:
        O valor em centavos.

    Raises:
        DadosInvalidos: se o valor não for numérico, for infinito/NaN ou tiver
            mais de duas casas decimais.
    """
    if isinstance(valor, bool):
        raise DadosInvalidos("Valor monetário inválido.")
    try:
        decimal = Decimal(str(valor))
    except (InvalidOperation, ValueError) as erro:
        raise DadosInvalidos("Valor monetário inválido.") from erro
    if not decimal.is_finite():
        raise DadosInvalidos("Valor monetário inválido.")
    centavos = decimal * 100
    if centavos != centavos.to_integral_value():
        raise DadosInvalidos("O valor deve ter no máximo duas casas decimais.")
    return int(centavos)


def para_reais(centavos: int) -> float:
    """Converte centavos para reais (usado na serialização JSON)."""
    return centavos / 100


def formatar_reais(centavos: int) -> str:
    """Formata centavos no padrão brasileiro, ex.: ``350`` -> ``"R$ 3,50"``."""
    reais, resto = divmod(abs(centavos), 100)
    sinal = "-" if centavos < 0 else ""
    return f"{sinal}R$ {reais},{resto:02d}"
