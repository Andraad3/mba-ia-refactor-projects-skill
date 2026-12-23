import logging

from flask import jsonify, request

from database import db, find_or_fail, transaction
from models.category import Category
from utils.constants import DEFAULT_COLOR
from utils.errors import ValidationError
from utils.validation import parse_changes, parse_name, parse_new, parse_scalar

logger = logging.getLogger(__name__)

UPDATE_PARSERS = {
    'name': parse_name,
    'description': lambda value: parse_scalar(value, 'Descrição inválida'),
    'color': lambda value: parse_scalar(value, 'Cor inválida'),
}


def list_categories():
    return jsonify([
        {**category.to_dict(), 'task_count': total}
        for category, total in Category.find_all_with_task_count()
    ])


def create_category():
    data = parse_new(request.get_json())
    if not data.get('name'):
        raise ValidationError('Nome é obrigatório')

    category = Category(
        name=parse_name(data['name']),
        description=parse_scalar(data.get('description', ''), 'Descrição inválida'),
        color=parse_scalar(data.get('color', DEFAULT_COLOR), 'Cor inválida'),
    )
    with transaction('Erro ao criar categoria'):
        db.session.add(category)
    logger.info('Categoria criada: %s', category.id)
    return jsonify(category.to_dict()), 201


def update_category(category_id):
    category = find_or_fail(Category, category_id)
    data = parse_changes(request.get_json())

    changes = {field: parse(data[field]) for field, parse in UPDATE_PARSERS.items() if field in data}
    with transaction('Erro ao atualizar'):
        for field, value in changes.items():
            setattr(category, field, value)
    logger.info('Categoria atualizada: %s', category_id)
    return jsonify(category.to_dict())


def delete_category(category_id):
    category = find_or_fail(Category, category_id)
    with transaction('Erro ao deletar'):
        db.session.delete(category)
    logger.info('Categoria deletada: %s', category_id)
    return jsonify({'message': 'Categoria deletada'})
