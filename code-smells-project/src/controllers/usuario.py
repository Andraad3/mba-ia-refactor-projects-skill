import logging

from flask import jsonify, request

from src.errors import AuthenticationError, NotFoundError
from src.validators.usuario import validar_login, validar_usuario

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, usuarios):
        self._usuarios = usuarios

    def listar(self):
        return jsonify({"dados": self._usuarios.listar(), "sucesso": True}), 200

    def obter(self, usuario_id):
        usuario = self._usuarios.obter(usuario_id)
        if usuario is None:
            raise NotFoundError("Usuário não encontrado")
        return jsonify({"dados": usuario, "sucesso": True}), 200

    def criar(self):
        nome, email, senha = validar_usuario(request.get_json(silent=True))
        usuario_id = self._usuarios.criar(nome, email, senha)
        logger.info("Usuário criado: id %s", usuario_id)
        return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201

    def login(self):
        email, senha = validar_login(request.get_json(silent=True))
        usuario = self._usuarios.autenticar(email, senha)
        if usuario is None:
            logger.warning("Login recusado")
            raise AuthenticationError("Email ou senha inválidos", incluir_sucesso=True)
        logger.info("Login bem-sucedido: usuário %s", usuario["id"])
        return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200
