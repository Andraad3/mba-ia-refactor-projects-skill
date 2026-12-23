import hmac
from functools import wraps

from flask import request

from src.errors import ForbiddenError


def exigir_admin(admin_token):
    """Exige o cabeçalho X-Admin-Token. Sem ADMIN_TOKEN configurado, sempre nega."""

    def decorador(handler):
        @wraps(handler)
        def protegido(*args, **kwargs):
            enviado = request.headers.get("X-Admin-Token", "")
            if not admin_token or not hmac.compare_digest(enviado.encode(), admin_token.encode()):
                raise ForbiddenError("Acesso negado")
            return handler(*args, **kwargs)

        return protegido

    return decorador
