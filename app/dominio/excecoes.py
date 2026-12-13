"""Exceções de domínio.

Cada classe representa uma categoria de erro de negócio. A camada de API
traduz cada categoria para um código HTTP (ver ``app/api/erros.py``); o
domínio não conhece HTTP.
"""


class ErroDominio(Exception):
    """Base de todos os erros de negócio.

    Attributes:
        codigo: identificador estável do erro (ex.: ``CREDITO_INSUFICIENTE``).
        mensagem: texto legível para o usuário.
    """

    codigo_padrao = "ERRO_DOMINIO"

    def __init__(self, mensagem: str, codigo: str | None = None) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.codigo = codigo or self.codigo_padrao


class RecursoNaoEncontrado(ErroDominio):
    """Bebida ou pedido inexistente (HTTP 404)."""

    codigo_padrao = "NAO_ENCONTRADO"


class DadosInvalidos(ErroDominio):
    """Entrada fora do domínio aceito, ex.: açúcar fora de 0 a 3 (HTTP 400)."""

    codigo_padrao = "DADOS_INVALIDOS"


class CreditoInsuficiente(ErroDominio):
    """Crédito não cobre o preço da bebida (HTTP 402)."""

    codigo_padrao = "CREDITO_INSUFICIENTE"


class Conflito(ErroDominio):
    """Operação conflita com o estado atual: estoque, máquina ocupada etc. (HTTP 409)."""

    codigo_padrao = "CONFLITO"


class MaquinaIndisponivel(ErroDominio):
    """Máquina em manutenção ou aguardando limpeza (HTTP 503)."""

    codigo_padrao = "MAQUINA_INDISPONIVEL"


class NaoAutorizado(ErroDominio):
    """Operador sem token válido ou credenciais erradas (HTTP 401)."""

    codigo_padrao = "NAO_AUTORIZADO"


class LimiteExcedido(ErroDominio):
    """Valor ultrapassa um limite físico ou de negócio (HTTP 422)."""

    codigo_padrao = "LIMITE_EXCEDIDO"
