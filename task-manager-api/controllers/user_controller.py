import logging

from flask import current_app, jsonify, request

from database import db, find_or_fail, transaction
from models.task import Task
from models.user import User
from services.token_service import issue_token
from utils.constants import DEFAULT_ROLE
from utils.errors import ConflictError, ForbiddenError, UnauthorizedError, ValidationError
from utils.validation import (
    INVALID_BODY, parse_active, parse_changes, parse_email, parse_name, parse_new, parse_password,
    parse_role, parse_scalar,
)

logger = logging.getLogger(__name__)

USER_TASK_FIELDS = ('id', 'title', 'description', 'status', 'priority', 'created_at', 'due_date')


def _ensure_email_available(email, owner_id=None):
    existing = User.find_by_email(email)
    if existing and existing.id != owner_id:
        raise ConflictError('Email já cadastrado')


def list_users():
    return jsonify([
        {**user.to_dict(), 'task_count': total}
        for user, total, _completed in User.find_all_with_task_totals()
    ])


def get_user(user_id):
    user = find_or_fail(User, user_id)
    tasks = Task.find_all(Task.user_id == user_id)
    return jsonify({**user.to_dict(), 'tasks': [task.to_dict() for task in tasks]})


def create_user():
    data = parse_new(request.get_json())
    if not data.get('name'):
        raise ValidationError('Nome é obrigatório')
    if not data.get('email'):
        raise ValidationError('Email é obrigatório')
    if not data.get('password'):
        raise ValidationError('Senha é obrigatória')

    email = parse_email(data['email'])
    password = parse_password(data['password'], 'Senha deve ter no mínimo 4 caracteres')
    _ensure_email_available(email)
    role = parse_role(data.get('role', DEFAULT_ROLE))

    user = User(name=parse_name(data['name']), email=email, role=role)
    user.set_password(password)
    with transaction('Erro ao criar usuário'):
        db.session.add(user)
    logger.info('Usuário criado: %s', user.id)
    return jsonify(user.to_dict()), 201


def update_user(user_id):
    user = find_or_fail(User, user_id)
    body = request.get_json()
    if not body:
        raise ValidationError(INVALID_BODY)
    data = parse_changes(body)

    changes = {}
    if 'name' in data:
        changes['name'] = parse_name(data['name'])
    if 'email' in data:
        changes['email'] = parse_email(data['email'])
        _ensure_email_available(changes['email'], owner_id=user_id)
    new_password = None
    if 'password' in data:
        new_password = parse_password(data['password'], 'Senha muito curta')
    if 'role' in data:
        changes['role'] = parse_role(data['role'])
    if 'active' in data:
        changes['active'] = parse_active(data['active'])

    with transaction('Erro ao atualizar'):
        for field, value in changes.items():
            setattr(user, field, value)
        if new_password is not None:
            user.set_password(new_password)
    logger.info('Usuário atualizado: %s', user_id)
    return jsonify(user.to_dict())


def delete_user(user_id):
    user = find_or_fail(User, user_id)
    with transaction('Erro ao deletar'):
        Task.delete_by_user(user_id)
        db.session.delete(user)
    logger.info('Usuário deletado: %s', user_id)
    return jsonify({'message': 'Usuário deletado com sucesso'})


def list_user_tasks(user_id):
    find_or_fail(User, user_id)
    result = []
    for task in Task.find_all(Task.user_id == user_id):
        data = task.to_dict()
        result.append({**{field: data[field] for field in USER_TASK_FIELDS}, 'overdue': task.is_overdue})
    return jsonify(result)


def login():
    data = parse_new(request.get_json())
    email = data.get('email')
    password = data.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')

    user = User.find_by_email(parse_scalar(email, 'Email inválido'))
    # Mesma resposta para e-mail desconhecido e senha errada: não revela quais contas existem.
    if user is None or not user.check_password(password):
        raise UnauthorizedError('Credenciais inválidas')
    if not user.active:
        raise ForbiddenError('Usuário inativo')

    if user.has_legacy_password():
        with transaction('Erro interno'):
            user.set_password(password)

    return jsonify({
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': issue_token(user.id, current_app.config['SECRET_KEY']),
    })
