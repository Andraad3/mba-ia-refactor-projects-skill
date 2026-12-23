from datetime import datetime, timezone


def utcnow():
    """UTC sem tzinfo: mantém compatibilidade com as colunas DateTime já gravadas."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
