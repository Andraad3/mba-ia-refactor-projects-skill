from itsdangerous import BadData, URLSafeTimedSerializer

from utils.constants import TOKEN_MAX_AGE_SECONDS

TOKEN_SALT = 'auth-token'


def issue_token(user_id, secret_key):
    return URLSafeTimedSerializer(secret_key, salt=TOKEN_SALT).dumps({'user_id': user_id})


def read_token(token, secret_key, max_age=TOKEN_MAX_AGE_SECONDS):
    """Id do usuário, ou None se o token for inválido ou expirado.

    Nenhuma rota exige o token ainda; use esta função ao adicionar autenticação.
    """
    try:
        return URLSafeTimedSerializer(secret_key, salt=TOKEN_SALT).loads(token, max_age=max_age)['user_id']
    except BadData:
        return None
