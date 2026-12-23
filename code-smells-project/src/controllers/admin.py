import logging

from flask import jsonify, request

from src.errors import ValidationError
from src.validators.comum import exigir_objeto

logger = logging.getLogger(__name__)


class AdminController:
    def __init__(self, admin):
        self._admin = admin

    def resetar_banco(self):
        self._admin.limpar_tudo()
        logger.warning("Banco de dados resetado")
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200

    def executar_query(self):
        sql = exigir_objeto(request.get_json(silent=True), permitir_vazio=True).get("sql", "")
        if not sql or not isinstance(sql, str):
            raise ValidationError("Query não informada")
        return jsonify({"dados": self._admin.consultar(sql), "sucesso": True}), 200
