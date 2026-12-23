import logging
from contextlib import contextmanager

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import SQLAlchemyError

from utils.errors import NotFoundError, PersistenceError

logger = logging.getLogger(__name__)

db = SQLAlchemy()


@contextmanager
def transaction(error_message):
    """Confirma tudo o que foi feito no bloco ou desfaz tudo."""
    try:
        yield
        db.session.commit()
    except SQLAlchemyError as error:
        db.session.rollback()
        logger.exception('Falha de persistência')
        raise PersistenceError(error_message) from error


def find_or_fail(model, record_id):
    record = db.session.get(model, record_id)
    if record is None:
        raise NotFoundError(model.not_found_message)
    return record
