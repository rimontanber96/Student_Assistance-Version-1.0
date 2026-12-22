# session.py - remembers who is logged in (only in memory).

_current_user = None


def set_user(user):
    global _current_user
    _current_user = user


def get_user():
    return _current_user


def is_admin():
    return _current_user is not None and _current_user["role"] == "admin"


def clear():
    global _current_user
    _current_user = None
