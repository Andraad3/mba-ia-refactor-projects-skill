from flask import Blueprint


def criar_rotas(controller):
    rotas = Blueprint("sistema", __name__)
    rotas.get("/")(controller.index)
    rotas.get("/health")(controller.health)
    return rotas
