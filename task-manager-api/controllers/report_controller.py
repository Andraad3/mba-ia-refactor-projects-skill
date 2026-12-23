from flask import jsonify

from database import find_or_fail
from models.user import User
from services import report_service


def get_summary():
    return jsonify(report_service.summary())


def get_user_report(user_id):
    return jsonify(report_service.user_report(find_or_fail(User, user_id)))
