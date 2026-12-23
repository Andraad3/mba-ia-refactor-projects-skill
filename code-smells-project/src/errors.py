"""Exceções de domínio, convertidas em HTTP por middlewares/error_handler.py."""


class AppError(Exception):
    status = 500

    def __init__(self, mensagem, incluir_sucesso=False):
        super().__init__(mensagem)
        self.mensagem = mensagem
        # Parte das respostas de erro da API traz "sucesso": false; o contrato é mantido.
        self.incluir_sucesso = incluir_sucesso

    def to_dict(self):
        corpo = {"erro": self.mensagem}
        if self.incluir_sucesso:
            corpo["sucesso"] = False
        return corpo


class ValidationError(AppError):
    status = 400


class AuthenticationError(AppError):
    status = 401


class ForbiddenError(AppError):
    status = 403


class NotFoundError(AppError):
    status = 404


class DatabaseUnavailableError(AppError):
    """Usada pelo health check, que tem formato de erro próprio."""

    def to_dict(self):
        return {"status": "erro", "detalhes": self.mensagem}
