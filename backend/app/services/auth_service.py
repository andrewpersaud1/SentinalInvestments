from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session as DbSession

from app.core.config import get_settings
from app.core.exceptions import (
    AccountLockedError,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
)
from app.core.security import generate_opaque_token, hash_password, hash_token, verify_password
from app.models.user import User
from app.repositories.session_repository import SessionRepository
from app.repositories.user_repository import UserRepository

MAX_FAILED_LOGIN_ATTEMPTS = 5
LOCKOUT_DURATION = timedelta(minutes=15)

settings = get_settings()


class AuthService:
    """Business rules for registration, login, and session lifecycle.

    Route handlers call this and only this — never a repository directly —
    so ownership checks, lockout rules, and password verification live in
    exactly one place regardless of how many endpoints eventually need them.
    """

    def __init__(self, db: DbSession):
        self.db = db
        self.users = UserRepository(db)
        self.sessions = SessionRepository(db)

    def register(self, *, email: str, password: str) -> User:
        if self.users.get_by_email(email) is not None:
            # Same message either way at the API layer (see routes) so this
            # exception alone never lets an attacker enumerate registered
            # emails from a network trace.
            raise EmailAlreadyRegisteredError("An account with this email already exists.")

        user = self.users.create(email=email, password_hash=hash_password(password))
        self.db.commit()
        return user

    def authenticate(
        self, *, email: str, password: str, ip_address: str | None, user_agent: str | None
    ) -> tuple[User, str]:
        """Verifies credentials and, on success, issues a new session.

        Returns the raw session token — the ONLY time it exists outside the
        client's cookie. The database only ever sees hash_token(raw_token).
        """
        user = self.users.get_by_email(email)
        if user is None:
            # Constant-shaped failure whether the email exists or the
            # password is wrong — the caller can't distinguish the two.
            raise InvalidCredentialsError("Incorrect email or password.")

        if user.locked_until is not None and user.locked_until > datetime.now(UTC):
            raise AccountLockedError("Too many failed attempts. Try again later.")

        if not verify_password(password, user.password_hash):
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= MAX_FAILED_LOGIN_ATTEMPTS:
                user.locked_until = datetime.now(UTC) + LOCKOUT_DURATION
            self.users.save(user)
            self.db.commit()
            raise InvalidCredentialsError("Incorrect email or password.")

        user.failed_login_attempts = 0
        user.locked_until = None
        self.users.save(user)

        raw_token = generate_opaque_token()
        expires_at = datetime.now(UTC) + timedelta(days=settings.session_ttl_days)
        self.sessions.create(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=expires_at,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.commit()
        return user, raw_token

    def get_current_user(self, raw_token: str) -> User | None:
        session = self.sessions.get_by_token_hash(hash_token(raw_token))
        if session is None or session.expires_at < datetime.now(UTC):
            return None

        self.sessions.touch(session)
        user = self.users.get_by_id(session.user_id)
        self.db.commit()
        return user

    def logout(self, raw_token: str) -> None:
        session = self.sessions.get_by_token_hash(hash_token(raw_token))
        if session is not None:
            self.sessions.delete(session)
            self.db.commit()
