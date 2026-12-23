"""Validação de entrada compartilhada entre criação e atualização."""
import re
from datetime import datetime

from utils.constants import (
    DATE_FORMAT, MAX_PRIORITY, MAX_TITLE_LENGTH, MIN_PASSWORD_LENGTH, MIN_PRIORITY,
    MIN_TITLE_LENGTH, VALID_ROLES, VALID_STATUSES,
)
from utils.errors import ValidationError

EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')
INVALID_BODY = 'Dados inválidos'


def parse_new(body):
    """Corpo de criação: objeto JSON não vazio."""
    if not body or not isinstance(body, dict):
        raise ValidationError(INVALID_BODY)
    return body


def parse_changes(body):
    """Corpo de atualização: lista ou texto sempre foram aceitos como "nada a alterar"."""
    if isinstance(body, dict):
        return body
    if isinstance(body, (list, str)):
        return {}
    raise ValidationError(INVALID_BODY)


def parse_scalar(value, message):
    """Aceita texto, número, booleano ou nulo, que o banco sabe gravar."""
    if isinstance(value, (list, dict)):
        raise ValidationError(message)
    return value


def parse_name(value):
    if value is None:
        raise ValidationError('Nome inválido')
    return parse_scalar(value, 'Nome inválido')


def parse_integer(value, message):
    try:
        return int(value)
    except ValueError as error:
        raise ValidationError(message) from error


def parse_title(value):
    if not isinstance(value, str):
        raise ValidationError('Título inválido')
    if len(value) < MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(value) > MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')
    return value


def parse_status(value):
    if value not in VALID_STATUSES:
        raise ValidationError('Status inválido')
    return value


def parse_priority(value):
    if not isinstance(value, (int, float)):
        raise ValidationError('Prioridade inválida')
    if value < MIN_PRIORITY or value > MAX_PRIORITY:
        raise ValidationError(f'Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}')
    return value


def parse_due_date(value, message):
    if not value:
        return None
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError) as error:
        raise ValidationError(message) from error


def parse_tags(value):
    if isinstance(value, list):
        if not all(isinstance(tag, str) for tag in value):
            raise ValidationError('Tags inválidas')
        return ','.join(value)
    return parse_scalar(value, 'Tags inválidas')


def parse_email(value):
    if not isinstance(value, str) or not EMAIL_PATTERN.match(value):
        raise ValidationError('Email inválido')
    return value


def parse_password(value, too_short_message):
    if not isinstance(value, str):
        raise ValidationError('Senha inválida')
    if len(value) < MIN_PASSWORD_LENGTH:
        raise ValidationError(too_short_message)
    return value


def parse_role(value):
    if value not in VALID_ROLES:
        raise ValidationError('Role inválido')
    return value


def parse_active(value):
    if value not in (None, True, False):
        raise ValidationError('Valor de active inválido')
    return value
