from flask import Blueprint

from src.constants import INTEIRO_MAXIMO

ROTA_PRODUTO = f"/produtos/<int(max={INTEIRO_MAXIMO}):produto_id>"


def criar_rotas(controller):
    rotas = Blueprint("produtos", __name__)
    rotas.get("/produtos")(controller.listar)
    rotas.get("/produtos/busca")(controller.buscar)
    rotas.get(ROTA_PRODUTO)(controller.obter)
    rotas.post("/produtos")(controller.criar)
    rotas.put(ROTA_PRODUTO)(controller.atualizar)
    rotas.delete(ROTA_PRODUTO)(controller.excluir)
    return rotas
