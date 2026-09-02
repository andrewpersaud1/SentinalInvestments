from fastapi import Depends, Request
from sqlalchemy.orm import Session as DbSession

from app.core.config import get_settings
from app.core.exceptions import NotAuthenticatedError
from app.db.session import get_db
from app.models.user import User
from app.services.auth_service import AuthService

settings = get_settings()


def get_current_user(request: Request, db: DbSession = Depends(get_db)) -> User:
    """Resolves the logged-in user from the session cookie on the request.

    This is the one place that reads `settings.session_cookie_name`. Every
    protected route depends on this instead of touching cookies itself —
    so if the auth mechanism ever changes, one function changes.
    """
    raw_token = request.cookies.get(settings.session_cookie_name)
    if raw_token is None:
        raise NotAuthenticatedError("No active session.")

    user = AuthService(db).get_current_user(raw_token)
    if user is None:
        raise NotAuthenticatedError("Session is invalid or has expired.")

    return user


CurrentUser = Depends(get_current_user)
