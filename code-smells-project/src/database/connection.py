"""Conexões SQLite: uma por requisição, fechada ao final do contexto do Flask."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from flask import current_app, g


def conectar(caminho):
    # isolation_level=None: transações são sempre explícitas, via transacao()
    conexao = sqlite3.connect(caminho, isolation_level=None)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


def conectar_somente_leitura(caminho):
    conexao = sqlite3.connect(f"{Path(caminho).resolve().as_uri()}?mode=ro", uri=True)
    conexao.row_factory = sqlite3.Row
    conexao.set_authorizer(_autorizar_leitura)
    return conexao


def _autorizar_leitura(acao, *_detalhes):
    permitidas = (
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
        sqlite3.SQLITE_RECURSIVE,
    )
    return sqlite3.SQLITE_OK if acao in permitidas else sqlite3.SQLITE_DENY


@contextmanager
def transacao(conexao):
    """Confirma ao sair do bloco e desfaz tudo se houver exceção.

    IMMEDIATE obtém o bloqueio de escrita já no início, de modo que leituras
    feitas dentro do bloco continuam válidas até o commit.
    """
    conexao.execute("BEGIN IMMEDIATE")
    try:
        yield conexao
        conexao.execute("COMMIT")
    except BaseException:
        if conexao.in_transaction:
            conexao.execute("ROLLBACK")
        raise


def get_db():
    if "db" not in g:
        g.db = conectar(current_app.config["DATABASE"])
    return g.db


def fechar_db(_erro=None):
    conexao = g.pop("db", None)
    if conexao is not None:
        conexao.close()
