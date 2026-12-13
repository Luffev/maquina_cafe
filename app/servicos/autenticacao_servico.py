"""Autenticação do operador por token (RN11)."""

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.dominio.excecoes import NaoAutorizado
from app.dominio.relogio import Relogio
from app.persistencia.unidade_trabalho import FabricaUoW


def hash_token(token: str) -> str:
    """Hash SHA-256 (hex) do token, que é o que fica gravado no banco."""
    return hashlib.sha256(token.encode()).hexdigest()


def _iguais(a: str, b: str) -> bool:
    """Comparação em tempo constante, para não vazar informação por tempo de resposta."""
    return hmac.compare_digest(a.encode(), b.encode())


@dataclass(frozen=True)
class SessaoOperador:
    """Token emitido no login."""

    token: str
    expira_em: datetime


class AutenticacaoServico:
    """Emite e valida tokens de operador.

    Usuário e senha são fixos, vindos da configuração (variáveis de ambiente).
    O banco guarda só o hash do token, então um vazamento do arquivo SQLite não
    expõe tokens utilizáveis.
    """

    def __init__(
        self,
        fabrica_uow: FabricaUoW,
        relogio: Relogio,
        usuario: str,
        senha: str,
        validade: timedelta,
    ) -> None:
        self._uow = fabrica_uow
        self._relogio = relogio
        self._usuario = usuario
        self._senha = senha
        self._validade = validade

    def login(self, usuario: str, senha: str) -> SessaoOperador:
        """Confere as credenciais e devolve um novo token.

        Raises:
            NaoAutorizado: usuário ou senha incorretos.
        """
        usuario_ok = _iguais(usuario, self._usuario)
        senha_ok = _iguais(senha, self._senha)
        if not (usuario_ok and senha_ok):
            raise NaoAutorizado("Usuário ou senha inválidos.", codigo="CREDENCIAIS_INVALIDAS")
        agora = self._relogio.agora()
        token = secrets.token_urlsafe(32)
        expira_em = agora + self._validade
        with self._uow() as uow:
            uow.tokens.remover_expirados(agora)
            uow.tokens.adicionar(hash_token(token), expira_em)
        return SessaoOperador(token, expira_em)

    def validar(self, token: str | None) -> None:
        """Garante que o token exista e não tenha expirado.

        Raises:
            NaoAutorizado: token ausente, desconhecido ou expirado.
        """
        if token:
            with self._uow() as uow:
                if uow.tokens.existe_valido(hash_token(token), self._relogio.agora()):
                    return
        raise NaoAutorizado("Token ausente ou inválido.")
