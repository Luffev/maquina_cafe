"""Configuração lida de variáveis de ambiente."""

import os
from collections.abc import Mapping
from dataclasses import dataclass


class ConfiguracaoInvalida(RuntimeError):
    """Variável de ambiente obrigatória ausente ou com valor inválido."""


@dataclass(frozen=True)
class Configuracao:
    """Parâmetros da aplicação.

    Attributes:
        operador_usuario: usuário fixo do operador (``OPERADOR_USUARIO``).
        operador_senha: senha fixa do operador (``OPERADOR_SENHA``).
        database_url: URL SQLAlchemy do banco (``DATABASE_URL``).
        token_validade_minutos: validade do token (``TOKEN_VALIDADE_MINUTOS``).
    """

    operador_usuario: str
    operador_senha: str
    database_url: str = "sqlite:///./maquina_cafe.db"
    token_validade_minutos: int = 480

    @classmethod
    def do_ambiente(cls, ambiente: Mapping[str, str] | None = None) -> "Configuracao":
        """Monta a configuração a partir das variáveis de ambiente.

        Usuário e senha do operador são obrigatórios: não há credencial padrão
        embutida no código.

        Raises:
            ConfiguracaoInvalida: se faltar credencial ou a validade for inválida.
        """
        env = os.environ if ambiente is None else ambiente
        usuario = env.get("OPERADOR_USUARIO", "").strip()
        senha = env.get("OPERADOR_SENHA", "")
        if not usuario or not senha:
            raise ConfiguracaoInvalida(
                "Defina as variáveis de ambiente OPERADOR_USUARIO e OPERADOR_SENHA."
            )
        validade_texto = env.get("TOKEN_VALIDADE_MINUTOS", str(cls.token_validade_minutos))
        try:
            validade = int(validade_texto)
        except ValueError as erro:
            raise ConfiguracaoInvalida("TOKEN_VALIDADE_MINUTOS deve ser inteiro.") from erro
        if validade <= 0:
            raise ConfiguracaoInvalida("TOKEN_VALIDADE_MINUTOS deve ser maior que zero.")
        return cls(
            operador_usuario=usuario,
            operador_senha=senha,
            database_url=env.get("DATABASE_URL", cls.database_url),
            token_validade_minutos=validade,
        )
