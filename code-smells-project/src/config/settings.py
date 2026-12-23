"""Configuração lida do ambiente, com padrões seguros para desenvolvimento."""

import logging
import os
import secrets

logger = logging.getLogger(__name__)


class Settings:
    def __init__(self, env=None):
        env = os.environ if env is None else env
        self.is_production = env.get("APP_ENV", "").lower() == "production"
        self.debug = env.get("APP_DEBUG", "false").lower() == "true"
        self.host = env.get("HOST") or "127.0.0.1"
        self.port = int(env.get("PORT") or 5000)
        self.database_path = env.get("DATABASE_PATH") or "loja.db"
        self.cors_origins = [
            origem.strip() for origem in (env.get("CORS_ORIGINS") or "*").split(",") if origem.strip()
        ]
        self.admin_token = env.get("ADMIN_TOKEN") or None
        self.secret_key = env.get("SECRET_KEY") or self._segredo_temporario("SECRET_KEY")

    @property
    def ambiente(self):
        return "producao" if self.is_production else "desenvolvimento"

    def _segredo_temporario(self, nome):
        if self.is_production:
            raise RuntimeError(f"{nome} é obrigatória em produção")
        logger.warning("%s não definida; usando valor aleatório nesta execução", nome)
        return secrets.token_hex(32)
