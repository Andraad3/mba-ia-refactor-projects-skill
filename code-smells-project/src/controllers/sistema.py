from flask import jsonify

from src.constants import VERSAO_API


class SistemaController:
    def __init__(self, admin, ambiente):
        self._admin = admin
        self._ambiente = ambiente

    def index(self):
        return jsonify({
            "mensagem": "Bem-vindo à API da Loja",
            "versao": VERSAO_API,
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
            },
        })

    def health(self):
        return jsonify({
            "status": "ok",
            "database": "connected",
            "counts": self._admin.contar_registros(),
            "versao": VERSAO_API,
            "ambiente": self._ambiente,
        }), 200
