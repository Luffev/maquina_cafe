"""Tradução padronizada de erros para respostas HTTP."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.dominio.excecoes import (
    Conflito,
    CreditoInsuficiente,
    DadosInvalidos,
    ErroDominio,
    LimiteExcedido,
    MaquinaIndisponivel,
    NaoAutorizado,
    RecursoNaoEncontrado,
)

STATUS_POR_ERRO: dict[type[ErroDominio], int] = {
    RecursoNaoEncontrado: status.HTTP_404_NOT_FOUND,
    DadosInvalidos: status.HTTP_400_BAD_REQUEST,
    CreditoInsuficiente: status.HTTP_402_PAYMENT_REQUIRED,
    Conflito: status.HTTP_409_CONFLICT,
    MaquinaIndisponivel: status.HTTP_503_SERVICE_UNAVAILABLE,
    NaoAutorizado: status.HTTP_401_UNAUTHORIZED,
    LimiteExcedido: status.HTTP_422_UNPROCESSABLE_CONTENT,
}

_CODIGO_HTTP_GENERICO = {
    status.HTTP_404_NOT_FOUND: ("ROTA_NAO_ENCONTRADA", "Rota não encontrada."),
    status.HTTP_405_METHOD_NOT_ALLOWED: ("METODO_NAO_PERMITIDO", "Método não permitido."),
}


def status_http(erro: ErroDominio) -> int:
    """Código HTTP de um erro de domínio (500 para categorias não mapeadas)."""
    for classe in type(erro).__mro__:
        if classe in STATUS_POR_ERRO:
            return STATUS_POR_ERRO[classe]
    return status.HTTP_500_INTERNAL_SERVER_ERROR


def _corpo(erro: str, mensagem: str, detalhes: list[dict] | None = None) -> dict:
    corpo: dict = {"erro": erro, "mensagem": mensagem}
    if detalhes:
        corpo["detalhes"] = detalhes
    return corpo


async def _tratar_dominio(_: Request, erro: Exception) -> JSONResponse:
    assert isinstance(erro, ErroDominio)
    codigo_http = status_http(erro)
    nao_autorizado = codigo_http == status.HTTP_401_UNAUTHORIZED
    cabecalhos = {"WWW-Authenticate": "Bearer"} if nao_autorizado else None
    return JSONResponse(_corpo(erro.codigo, erro.mensagem), codigo_http, headers=cabecalhos)


async def _tratar_validacao(_: Request, erro: Exception) -> JSONResponse:
    assert isinstance(erro, RequestValidationError)
    detalhes = [
        {
            "campo": ".".join(str(parte) for parte in e["loc"] if parte != "body"),
            "problema": e["msg"],
        }
        for e in erro.errors()
    ]
    return JSONResponse(
        _corpo("DADOS_INVALIDOS", "A requisição contém dados inválidos.", detalhes),
        status.HTTP_400_BAD_REQUEST,
    )


async def _tratar_http(_: Request, erro: Exception) -> JSONResponse:
    assert isinstance(erro, StarletteHTTPException)
    codigo, mensagem = _CODIGO_HTTP_GENERICO.get(erro.status_code, ("ERRO_HTTP", str(erro.detail)))
    return JSONResponse(_corpo(codigo, mensagem), erro.status_code, headers=erro.headers)


def registrar_tratadores_de_erro(app: FastAPI) -> None:
    """Instala os tratadores que garantem o formato ``{"erro", "mensagem"}``."""
    app.add_exception_handler(ErroDominio, _tratar_dominio)
    app.add_exception_handler(RequestValidationError, _tratar_validacao)
    app.add_exception_handler(StarletteHTTPException, _tratar_http)
