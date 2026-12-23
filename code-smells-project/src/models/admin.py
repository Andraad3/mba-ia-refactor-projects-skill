"""Operações sobre o banco como um todo: saúde, limpeza e consulta administrativa."""

import logging
import sqlite3
from contextlib import closing

from src.database.connection import conectar_somente_leitura, transacao
from src.errors import DatabaseUnavailableError, ValidationError

logger = logging.getLogger(__name__)


class AdminModel:
    def __init__(self, get_db, caminho_banco):
        self._get_db = get_db
        self._caminho_banco = caminho_banco

    def contar_registros(self):
        try:
            linha = (
                self._get_db()
                .execute(
                    """
                    SELECT (SELECT COUNT(*) FROM produtos) AS produtos,
                           (SELECT COUNT(*) FROM usuarios) AS usuarios,
                           (SELECT COUNT(*) FROM pedidos) AS pedidos
                    """
                )
                .fetchone()
            )
        except sqlite3.Error as erro:
            logger.exception("Falha ao consultar o banco no health check")
            raise DatabaseUnavailableError("Banco de dados indisponível") from erro
        return dict(linha)

    def limpar_tudo(self):
        with transacao(self._get_db()) as db:
            db.execute("DELETE FROM itens_pedido")
            db.execute("DELETE FROM pedidos")
            db.execute("DELETE FROM produtos")
            db.execute("DELETE FROM usuarios")

    def consultar(self, sql):
        """Executa SQL recebido do administrador em uma conexão que não consegue gravar."""
        with closing(conectar_somente_leitura(self._caminho_banco)) as conexao:
            try:
                return [dict(linha) for linha in conexao.execute(sql)]
            except sqlite3.Error as erro:
                logger.warning("Consulta administrativa recusada: %s", erro)
                raise ValidationError("Query inválida ou não permitida (somente leitura)") from erro
