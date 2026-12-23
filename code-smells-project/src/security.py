"""Hash e verificação de senhas."""

import hmac

from werkzeug.security import check_password_hash, generate_password_hash

PREFIXOS_HASH = ("scrypt:", "pbkdf2:")


def gerar_hash(senha):
    return generate_password_hash(senha)


def verificar_senha(armazenada, informada):
    """Retorna (válida, precisa_regravar).

    Bancos criados por versões antigas guardam a senha em texto puro.
    """
    armazenada = armazenada or ""
    if armazenada.startswith(PREFIXOS_HASH):
        return check_password_hash(armazenada, informada), False
    return hmac.compare_digest(armazenada.encode(), informada.encode()), True
