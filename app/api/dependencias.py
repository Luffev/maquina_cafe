"""Dependências injetadas nas rotas (serviços e autenticação)."""

from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.servicos.autenticacao_servico import AutenticacaoServico
from app.servicos.cliente_servico import ClienteServico
from app.servicos.operador_servico import OperadorServico

_esquema_bearer = HTTPBearer(auto_error=False, description="Token obtido em /operador/login.")


def obter_cliente_servico(request: Request) -> ClienteServico:
    """Serviço do cliente registrado na aplicação."""
    return request.app.state.cliente_servico


def obter_operador_servico(request: Request) -> OperadorServico:
    """Serviço do operador registrado na aplicação."""
    return request.app.state.operador_servico


def obter_autenticacao_servico(request: Request) -> AutenticacaoServico:
    """Serviço de autenticação registrado na aplicação."""
    return request.app.state.autenticacao_servico


def exigir_operador(
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(_esquema_bearer)],
    autenticacao: Annotated[AutenticacaoServico, Depends(obter_autenticacao_servico)],
) -> None:
    """RN11: bloqueia a rota se não houver token Bearer válido (HTTP 401)."""
    autenticacao.validar(credenciais.credentials if credenciais else None)


ClienteDep = Annotated[ClienteServico, Depends(obter_cliente_servico)]
OperadorDep = Annotated[OperadorServico, Depends(obter_operador_servico)]
AutenticacaoDep = Annotated[AutenticacaoServico, Depends(obter_autenticacao_servico)]
