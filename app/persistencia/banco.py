"""Criação do engine, das tabelas e da carga inicial."""

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.dominio.dados_iniciais import PRODUTOS_INICIAIS, RESERVATORIOS_INICIAIS
from app.dominio.estados import NomeEstado
from app.persistencia.modelos import Base, MaquinaModelo, ProdutoModelo, ReservatorioModelo

ID_MAQUINA = 1


def criar_engine(url: str) -> Engine:
    """Cria o engine SQLAlchemy.

    Para SQLite em memória (``sqlite://``) usa uma única conexão compartilhada,
    senão cada conexão veria um banco vazio diferente.
    """
    if url.startswith("sqlite"):
        argumentos: dict = {"connect_args": {"check_same_thread": False}}
        if url in ("sqlite://", "sqlite:///:memory:"):
            argumentos["poolclass"] = StaticPool
        return create_engine(url, **argumentos)
    return create_engine(url)


def criar_fabrica_sessao(engine: Engine) -> sessionmaker[Session]:
    """Fábrica de sessões ligada ao engine."""
    return sessionmaker(bind=engine)


def inicializar_banco(engine: Engine) -> None:
    """Cria as tabelas e, se o banco estiver vazio, carrega os dados de fábrica.

    A carga só acontece na primeira execução: nas seguintes o estado salvo é
    preservado (requisito de persistência).
    """
    Base.metadata.create_all(engine)
    with Session(engine) as sessao, sessao.begin():
        if sessao.get(MaquinaModelo, ID_MAQUINA) is not None:
            return
        sessao.add_all(
            ProdutoModelo(
                id=p.id,
                nome=p.nome,
                agua=p.agua,
                cafe=p.cafe,
                leite=p.leite,
                chocolate=p.chocolate,
                tempo_preparo_s=p.tempo_preparo_s,
                preco_centavos=p.preco_centavos,
            )
            for p in PRODUTOS_INICIAIS
        )
        sessao.add_all(
            ReservatorioModelo(
                item=r.item.value,
                atual=r.capacidade,
                capacidade=r.capacidade,
                limite_alerta=r.limite_alerta,
            )
            for r in RESERVATORIOS_INICIAIS
        )
        sessao.add(
            MaquinaModelo(
                id=ID_MAQUINA,
                estado=NomeEstado.PRONTA.value,
                credito_centavos=0,
                preparos_desde_limpeza=0,
            )
        )
