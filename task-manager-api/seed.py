"""Script para popular o banco com dados iniciais. Apaga os dados existentes."""
import sys
from datetime import timedelta

from app import create_app
from config.settings import Settings
from database import db, transaction
from models.category import Category
from models.task import Task
from models.user import User
from utils.dates import utcnow


def _new_user(name, email, password, role):
    user = User(name=name, email=email, role=role)
    user.set_password(password)
    return user


def _tasks_data(joao, maria, pedro, backend, frontend, devops, bug):
    return [
        {
            'title': 'Implementar autenticação JWT', 'description': 'Adicionar autenticação real com JWT',
            'status': 'pending', 'priority': 1, 'user': joao, 'category': backend, 'due_date': utcnow() - timedelta(days=3),
        },
        {
            'title': 'Criar tela de login', 'description': 'Tela de login responsiva',
            'status': 'in_progress', 'priority': 2, 'user': maria, 'category': frontend, 'due_date': utcnow() + timedelta(days=5),
        },
        {
            'title': 'Configurar CI/CD', 'description': 'Pipeline com GitHub Actions',
            'status': 'done', 'priority': 2, 'user': pedro, 'category': devops, 'tags': 'devops,ci,github',
        },
        {
            'title': 'Corrigir bug no filtro de busca', 'description': 'Filtro não funciona com caracteres especiais',
            'status': 'pending', 'priority': 1, 'user': joao, 'category': bug, 'due_date': utcnow() - timedelta(days=1),
        },
        {
            'title': 'Adicionar paginação na API', 'description': 'Endpoints retornam todos os registros',
            'status': 'pending', 'priority': 3, 'user': joao, 'category': backend, 'due_date': utcnow() + timedelta(days=10),
        },
        {
            'title': 'Escrever testes unitários', 'description': 'Cobertura mínima de 80%',
            'status': 'pending', 'priority': 2, 'user': maria, 'category': backend,
        },
        {
            'title': 'Documentar API com Swagger', 'description': 'Gerar documentação automática',
            'status': 'cancelled', 'priority': 4, 'user': pedro, 'category': backend,
        },
        {
            'title': 'Refatorar models', 'description': 'Melhorar organização dos models',
            'status': 'in_progress', 'priority': 3, 'user': maria, 'category': backend, 'tags': 'refactor,tech-debt',
        },
        {
            'title': 'Configurar monitoramento', 'description': 'Prometheus + Grafana',
            'status': 'pending', 'priority': 4, 'user': pedro, 'category': devops, 'due_date': utcnow() + timedelta(days=20),
        },
        {
            'title': 'Melhorar validações de input', 'description': 'Usar marshmallow ou pydantic',
            'status': 'pending', 'priority': 3, 'user': joao, 'category': backend, 'tags': 'improvement,validation',
        },
    ]


def seed_data():
    users = [
        _new_user('João Silva', 'joao@email.com', '1234', 'admin'),
        _new_user('Maria Santos', 'maria@email.com', 'abcd', 'user'),
        _new_user('Pedro Oliveira', 'pedro@email.com', 'pass', 'manager'),
    ]
    categories = [
        Category(name='Backend', description='Tarefas de backend', color='#3498db'),
        Category(name='Frontend', description='Tarefas de frontend', color='#2ecc71'),
        Category(name='DevOps', description='Tarefas de infraestrutura', color='#e74c3c'),
        Category(name='Bug', description='Correção de bugs', color='#e67e22'),
    ]
    with transaction('Erro ao popular o banco'):
        for model in (Task, User, Category):
            db.session.execute(db.delete(model))
        db.session.add_all(users + categories)
        db.session.add_all(Task(**data) for data in _tasks_data(*users, *categories))

    print('Seed concluído com sucesso!')
    print(f'  {User.count()} usuários')
    print(f'  {Category.count()} categorias')
    print(f'  {Task.count()} tasks')


if __name__ == '__main__':
    settings = Settings()
    if settings.is_production:
        sys.exit('O seed apaga todos os dados e não roda com APP_ENV=production')
    with create_app(settings).app_context():
        seed_data()
