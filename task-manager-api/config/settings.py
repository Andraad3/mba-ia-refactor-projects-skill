import logging
import os
import secrets

logger = logging.getLogger(__name__)


class Settings:
    """Configuração da aplicação, lida das variáveis de ambiente."""

    def __init__(self, env=os.environ):
        self.is_production = env.get('APP_ENV') == 'production'
        self.debug = env.get('APP_DEBUG', 'false').lower() == 'true'
        self.host = env.get('HOST', '127.0.0.1')
        self.port = int(env.get('PORT', '5000'))
        self.database_url = env.get('DATABASE_URL') or 'sqlite:///tasks.db'
        self.cors_origins = self._parse_origins(env.get('CORS_ORIGINS') or '*')
        self.secret_key = env.get('SECRET_KEY') or self._ephemeral_secret()

    @staticmethod
    def _parse_origins(value):
        return [origin.strip() for origin in value.split(',') if origin.strip()]

    def _ephemeral_secret(self):
        if self.is_production:
            raise RuntimeError('SECRET_KEY é obrigatória em produção')
        logger.warning('SECRET_KEY não definida; usando valor aleatório nesta execução')
        return secrets.token_hex(32)
