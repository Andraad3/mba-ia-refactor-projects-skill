from flask import Blueprint


def criar_rotas(controller):
    rotas = Blueprint("relatorios", __name__)
    rotas.get("/relatorios/vendas")(controller.vendas)
    return rotas
