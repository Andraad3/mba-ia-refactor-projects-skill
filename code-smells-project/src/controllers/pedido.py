from flask import jsonify, request

from src.validators.pedido import validar_pedido, validar_status


class PedidoController:
    def __init__(self, pedidos, pedido_service):
        self._pedidos = pedidos
        self._service = pedido_service

    def criar(self):
        usuario_id, itens = validar_pedido(request.get_json(silent=True))
        resultado = self._service.criar(usuario_id, itens)
        return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201

    def listar(self):
        return jsonify({"dados": self._pedidos.listar(), "sucesso": True}), 200

    def listar_por_usuario(self, usuario_id):
        return jsonify({"dados": self._pedidos.listar_por_usuario(usuario_id), "sucesso": True}), 200

    def atualizar_status(self, pedido_id):
        self._service.atualizar_status(pedido_id, validar_status(request.get_json(silent=True)))
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
