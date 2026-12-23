from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import selectinload

from database import db
from utils.constants import CLOSED_STATUSES, DEFAULT_PRIORITY, STATUS_PENDING
from utils.dates import utcnow


class Task(db.Model):
    __tablename__ = 'tasks'
    not_found_message = 'Task não encontrada'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=STATUS_PENDING)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    @hybrid_property
    def is_overdue(self):
        return (
            self.due_date is not None
            and self.due_date < utcnow()
            and self.status not in CLOSED_STATUSES
        )

    @is_overdue.inplace.expression
    @classmethod
    def _is_overdue_expression(cls):
        # Em SQL, due_date nulo já não satisfaz a comparação.
        return db.and_(
            cls.due_date < utcnow(),
            db.func.coalesce(cls.status, '').not_in(CLOSED_STATUSES),
        )

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'tags': self.tags.split(',') if self.tags else [],
        }

    @classmethod
    def find_all(cls, *filters, with_relations=False):
        statement = db.select(cls).where(*filters).order_by(cls.id)
        if with_relations:
            statement = statement.options(selectinload(cls.user), selectinload(cls.category))
        return db.session.scalars(statement).all()

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        filters = []
        if text:
            pattern = f'%{text}%'
            filters.append(db.or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            filters.append(cls.status == status)
        if priority is not None:
            filters.append(cls.priority == priority)
        if user_id is not None:
            filters.append(cls.user_id == user_id)
        return cls.find_all(*filters)

    @classmethod
    def count(cls, *filters):
        return db.session.scalar(db.select(db.func.count(cls.id)).where(*filters))

    @classmethod
    def count_by(cls, column, *filters):
        """Quantidade de tasks por valor da coluna, em uma única consulta."""
        statement = db.select(column, db.func.count(cls.id)).where(*filters).group_by(column)
        return {value: total for value, total in db.session.execute(statement)}

    @classmethod
    def delete_by_user(cls, user_id):
        db.session.execute(db.delete(cls).where(cls.user_id == user_id))
