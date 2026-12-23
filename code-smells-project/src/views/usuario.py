from flask import Blueprint

from src.constants import INTEIRO_MAXIMO


def criar_rotas(controller):
    rotas = Blueprint("usuarios", __name__)
    rotas.get("/usuarios")(controller.listar)
    rotas.get(f"/usuarios/<int(max={INTEIRO_MAXIMO}):usuario_id>")(controller.obter)
    rotas.post("/usuarios")(controller.criar)
    rotas.post("/login")(controller.login)
    return rotas
