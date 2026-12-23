from flask import Blueprint

from src.constants import INTEIRO_MAXIMO


def criar_rotas(controller):
    rotas = Blueprint("pedidos", __name__)
    rotas.post("/pedidos")(controller.criar)
    rotas.get("/pedidos")(controller.listar)
    rotas.get(f"/pedidos/usuario/<int(max={INTEIRO_MAXIMO}):usuario_id>")(controller.listar_por_usuario)
    rotas.put(f"/pedidos/<int(max={INTEIRO_MAXIMO}):pedido_id>/status")(controller.atualizar_status)
    return rotas
