"""Composition root: monta configuração, banco, camadas e rotas."""

from contextlib import closing

from flask import Flask
from flask_cors import CORS

from src.config.settings import Settings
from src.controllers.admin import AdminController
from src.controllers.pedido import PedidoController
from src.controllers.produto import ProdutoController
from src.controllers.relatorio import RelatorioController
from src.controllers.sistema import SistemaController
from src.controllers.usuario import UsuarioController
from src.database.connection import conectar, fechar_db, get_db, transacao
from src.database.schema import criar_tabelas
from src.database.seed import popular
from src.middlewares.admin_auth import exigir_admin
from src.middlewares.error_handler import registrar_tratamento_de_erros
from src.models.admin import AdminModel
from src.models.pedido import PedidoModel
from src.models.produto import ProdutoModel
from src.models.usuario import UsuarioModel
from src.services.notificacao import NotificacaoService
from src.services.pedido import PedidoService
from src.services.relatorio import RelatorioService
from src.views import admin, pedido, produto, relatorio, sistema, usuario


def create_app(settings=None):
    settings = settings or Settings()
    app = Flask(__name__)
    app.config.update(SECRET_KEY=settings.secret_key, DATABASE=settings.database_path)
    CORS(app, origins=settings.cors_origins)

    _preparar_banco(settings)
    app.teardown_appcontext(fechar_db)
    _registrar_rotas(app, settings)
    registrar_tratamento_de_erros(app)
    return app


def _preparar_banco(settings):
    with closing(conectar(settings.database_path)) as conexao:
        criar_tabelas(conexao)
        if not settings.is_production:
            popular(conexao)


def _registrar_rotas(app, settings):
    produtos = ProdutoModel(get_db)
    usuarios = UsuarioModel(get_db)
    pedidos = PedidoModel(get_db)
    banco = AdminModel(get_db, settings.database_path)
    pedido_service = PedidoService(
        pedidos, produtos, usuarios, NotificacaoService(), lambda: transacao(get_db())
    )

    app.register_blueprint(produto.criar_rotas(ProdutoController(produtos)))
    app.register_blueprint(usuario.criar_rotas(UsuarioController(usuarios)))
    app.register_blueprint(pedido.criar_rotas(PedidoController(pedidos, pedido_service)))
    app.register_blueprint(relatorio.criar_rotas(RelatorioController(RelatorioService(pedidos))))
    app.register_blueprint(sistema.criar_rotas(SistemaController(banco, settings.ambiente)))
    app.register_blueprint(admin.criar_rotas(AdminController(banco), exigir_admin(settings.admin_token)))
