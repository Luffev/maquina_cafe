"""Fonte de tempo injetável, para que os testes controlem o relógio."""

from datetime import datetime
from typing import Protocol


class Relogio(Protocol):
    """Qualquer objeto que informe o instante atual."""

    def agora(self) -> datetime:
        """Instante atual (horário local, sem fuso)."""
        ...


class RelogioSistema:
    """Relógio real, com precisão de segundos."""

    def agora(self) -> datetime:
        """Instante atual do sistema operacional."""
        return datetime.now().replace(microsecond=0)
