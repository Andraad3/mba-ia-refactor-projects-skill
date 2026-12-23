import logging

from flask import jsonify, request

from database import db, find_or_fail, transaction
from models.category import Category
from models.task import Task
from models.user import User
from services import report_service
from utils.constants import DEFAULT_PRIORITY, STATUS_PENDING
from utils.dates import utcnow
from utils.errors import ValidationError
from utils.validation import (
    INVALID_BODY, parse_changes, parse_due_date, parse_integer, parse_new, parse_priority,
    parse_scalar, parse_status, parse_tags, parse_title,
)

logger = logging.getLogger(__name__)


def _parse_reference(model, record_id):
    """Confere se o usuário ou a categoria informada existe; valor vazio significa "nenhum"."""
    parse_scalar(record_id, 'Identificador inválido')
    if record_id:
        find_or_fail(model, record_id)
    return record_id


def list_tasks():
    return jsonify([
        {
            **task.to_dict(),
            'overdue': task.is_overdue,
            'user_name': task.user.name if task.user else None,
            'category_name': task.category.name if task.category else None,
        }
        for task in Task.find_all(with_relations=True)
    ])


def get_task(task_id):
    task = find_or_fail(Task, task_id)
    return jsonify({**task.to_dict(), 'overdue': task.is_overdue})


def create_task():
    data = parse_new(request.get_json())
    if not data.get('title'):
        raise ValidationError('Título é obrigatório')

    task = Task(
        title=parse_title(data['title']),
        status=parse_status(data.get('status', STATUS_PENDING)),
        priority=parse_priority(data.get('priority', DEFAULT_PRIORITY)),
        user_id=_parse_reference(User, data.get('user_id')),
        category_id=_parse_reference(Category, data.get('category_id')),
        due_date=parse_due_date(data.get('due_date'), 'Formato de data inválido. Use YYYY-MM-DD'),
        tags=parse_tags(data.get('tags') or None),
        description=parse_scalar(data.get('description', ''), 'Descrição inválida'),
    )
    with transaction('Erro ao criar task'):
        db.session.add(task)
    logger.info('Task criada: %s', task.id)
    return jsonify(task.to_dict()), 201


UPDATE_PARSERS = {
    'title': parse_title,
    'status': parse_status,
    'priority': parse_priority,
    'user_id': lambda value: _parse_reference(User, value),
    'category_id': lambda value: _parse_reference(Category, value),
    'due_date': lambda value: parse_due_date(value, 'Formato de data inválido'),
    'tags': parse_tags,
    'description': lambda value: parse_scalar(value, 'Descrição inválida'),
}


def update_task(task_id):
    task = find_or_fail(Task, task_id)
    body = request.get_json()
    if not body:
        raise ValidationError(INVALID_BODY)
    data = parse_changes(body)

    changes = {field: parse(data[field]) for field, parse in UPDATE_PARSERS.items() if field in data}
    with transaction('Erro ao atualizar'):
        for field, value in changes.items():
            setattr(task, field, value)
        task.updated_at = utcnow()
    logger.info('Task atualizada: %s', task.id)
    return jsonify(task.to_dict())


def delete_task(task_id):
    task = find_or_fail(Task, task_id)
    with transaction('Erro ao deletar'):
        db.session.delete(task)
    logger.info('Task deletada: %s', task_id)
    return jsonify({'message': 'Task deletada com sucesso'})


def search_tasks():
    priority = request.args.get('priority')
    user_id = request.args.get('user_id')
    tasks = Task.search(
        text=request.args.get('q'),
        status=request.args.get('status'),
        priority=parse_integer(priority, 'Prioridade inválida') if priority else None,
        user_id=parse_integer(user_id, 'Usuário inválido') if user_id else None,
    )
    return jsonify([task.to_dict() for task in tasks])


def get_statistics():
    return jsonify(report_service.task_statistics())
