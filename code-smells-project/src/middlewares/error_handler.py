import logging

from flask import json, jsonify
from werkzeug.exceptions import HTTPException

from src.errors import AppError

logger = logging.getLogger(__name__)

MENSAGENS_HTTP = {404: "Recurso não encontrado", 405: "Método não permitido"}


def registrar_tratamento_de_erros(app):
    @app.errorhandler(AppError)
    def tratar_erro_de_dominio(erro):
        return jsonify(erro.to_dict()), erro.status

    @app.errorhandler(HTTPException)
    def tratar_erro_http(erro):
        # Parte da resposta original para manter cabeçalhos como Allow.
        resposta = erro.get_response()
        resposta.data = json.dumps({"erro": MENSAGENS_HTTP.get(erro.code, erro.description)})
        resposta.content_type = "application/json"
        return resposta

    @app.errorhandler(Exception)
    def tratar_erro_inesperado(_erro):
        logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno do servidor"}), 500
