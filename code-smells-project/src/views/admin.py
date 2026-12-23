from flask import Blueprint


def criar_rotas(controller, exigir_admin):
    rotas = Blueprint("admin", __name__, url_prefix="/admin")
    rotas.post("/reset-db")(exigir_admin(controller.resetar_banco))
    rotas.post("/query")(exigir_admin(controller.executar_query))
    return rotas
