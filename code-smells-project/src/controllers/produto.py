import logging

from flask import jsonify, request

from src.errors import NotFoundError
from src.validators.produto import validar_filtros, validar_produto

logger = logging.getLogger(__name__)


class ProdutoController:
    def __init__(self, produtos):
        self._produtos = produtos

    def listar(self):
        return jsonify({"dados": self._produtos.listar(), "sucesso": True}), 200

    def buscar(self):
        resultados = self._produtos.buscar(**validar_filtros(request.args))
        return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200

    def obter(self, produto_id):
        produto = self._produtos.obter(produto_id)
        if produto is None:
            raise NotFoundError("Produto não encontrado", incluir_sucesso=True)
        return jsonify({"dados": produto, "sucesso": True}), 200

    def criar(self):
        produto_id = self._produtos.criar(validar_produto(request.get_json(silent=True)))
        logger.info("Produto criado com ID: %s", produto_id)
        return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201

    def atualizar(self, produto_id):
        self._exigir_existente(produto_id)
        self._produtos.atualizar(produto_id, validar_produto(request.get_json(silent=True)))
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200

    def excluir(self, produto_id):
        self._exigir_existente(produto_id)
        self._produtos.excluir(produto_id)
        logger.info("Produto %s deletado", produto_id)
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200

    def _exigir_existente(self, produto_id):
        if self._produtos.obter(produto_id) is None:
            raise NotFoundError("Produto não encontrado")
