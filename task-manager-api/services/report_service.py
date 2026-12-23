from datetime import timedelta

from models.category import Category
from models.task import Task
from models.user import User
from utils.constants import (
    HIGH_PRIORITY_THRESHOLD, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, STATUS_DONE, VALID_STATUSES,
)
from utils.dates import utcnow


def completion_rate(done, total):
    return round((done / total) * 100, 2) if total > 0 else 0


def _status_statistics(*filters):
    """Total geral e quantidade por status, com zero para status sem tasks."""
    counts = Task.count_by(Task.status, *filters)
    return sum(counts.values()), {status: counts.get(status, 0) for status in VALID_STATUSES}


def task_statistics():
    total, by_status = _status_statistics()
    return {
        'total': total,
        **by_status,
        'overdue': Task.count(Task.is_overdue),
        'completion_rate': completion_rate(by_status[STATUS_DONE], total),
    }


def summary():
    now = utcnow()
    recent_since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    total_tasks, by_status = _status_statistics()
    by_priority = Task.count_by(Task.priority)
    overdue_tasks = Task.find_all(Task.is_overdue)

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': total_tasks,
            'total_users': User.count(),
            'total_categories': Category.count(),
        },
        'tasks_by_status': by_status,
        'tasks_by_priority': {
            label: by_priority.get(priority, 0) for priority, label in PRIORITY_LABELS.items()
        },
        'overdue': {
            'count': len(overdue_tasks),
            'tasks': [
                {
                    'id': task.id,
                    'title': task.title,
                    'due_date': str(task.due_date),
                    'days_overdue': (now - task.due_date).days,
                }
                for task in overdue_tasks
            ],
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.count(Task.created_at >= recent_since),
            'tasks_completed_last_7_days': Task.count(
                Task.status == STATUS_DONE, Task.updated_at >= recent_since
            ),
        },
        'user_productivity': [
            {
                'user_id': user.id,
                'user_name': user.name,
                'total_tasks': total,
                'completed_tasks': completed,
                'completion_rate': completion_rate(completed, total),
            }
            for user, total, completed in User.find_all_with_task_totals()
        ],
    }


def user_report(user):
    owned = Task.user_id == user.id
    total, by_status = _status_statistics(owned)
    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': total,
            **by_status,
            'overdue': Task.count(owned, Task.is_overdue),
            'high_priority': Task.count(owned, Task.priority <= HIGH_PRIORITY_THRESHOLD),
            'completion_rate': completion_rate(by_status[STATUS_DONE], total),
        },
    }
