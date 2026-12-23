import hashlib
import hmac

from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from models.task import Task
from utils.constants import DEFAULT_ROLE, STATUS_DONE
from utils.dates import utcnow

CURRENT_HASH_PREFIXES = ('scrypt:', 'pbkdf2:')


class User(db.Model):
    __tablename__ = 'users'
    not_found_message = 'Usuário não encontrado'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        """Campos públicos: o hash da senha nunca é serializado."""
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, raw_password):
        self.password = generate_password_hash(raw_password)

    def has_legacy_password(self):
        return not self.password.startswith(CURRENT_HASH_PREFIXES)

    def check_password(self, raw_password):
        if not isinstance(raw_password, str):
            return False
        if self.has_legacy_password():
            # Contas antigas foram gravadas em MD5; o login regrava com o hash atual.
            legacy_hash = hashlib.md5(raw_password.encode(), usedforsecurity=False).hexdigest()
            return hmac.compare_digest(self.password.encode(), legacy_hash.encode())
        return check_password_hash(self.password, raw_password)

    @classmethod
    def find_by_email(cls, email):
        return db.session.scalar(db.select(cls).where(cls.email == email))

    @classmethod
    def count(cls):
        return db.session.scalar(db.select(db.func.count(cls.id)))

    @classmethod
    def find_all_with_task_totals(cls):
        """Linhas (usuário, total de tasks, tasks concluídas)."""
        completed = db.func.count(db.case((Task.status == STATUS_DONE, Task.id)))
        statement = (
            db.select(cls, db.func.count(Task.id), completed)
            .outerjoin(Task, Task.user_id == cls.id)
            .group_by(cls.id)
            .order_by(cls.id)
        )
        return db.session.execute(statement).all()
