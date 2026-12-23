import logging

from flask import json, jsonify
from werkzeug.exceptions import HTTPException

from utils.errors import AppError

logger = logging.getLogger(__name__)

HTTP_MESSAGES = {
    400: 'JSON inválido',
    404: 'Recurso não encontrado',
    405: 'Método não permitido',
    415: 'Content-Type deve ser application/json',
}


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        return jsonify({'error': error.message}), error.status

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        response = error.get_response()
        if response.status_code < 400:
            return response
        # Altera só o corpo, para manter cabeçalhos como o Allow do 405.
        response.data = json.dumps({'error': HTTP_MESSAGES.get(error.code, error.name)})
        response.content_type = 'application/json'
        return response

    @app.errorhandler(Exception)
    def handle_unexpected_error(_error):
        logger.exception('Erro não tratado')
        return jsonify({'error': 'Erro interno'}), 500
