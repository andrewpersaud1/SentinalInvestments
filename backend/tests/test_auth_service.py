import pytest
from sqlalchemy.orm import Session as DbSession

from app.core.exceptions import (
    AccountLockedError,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
)
from app.services.auth_service import MAX_FAILED_LOGIN_ATTEMPTS, AuthService

EMAIL = "trader@sentinel.dev"
PASSWORD = "a-genuinely-strong-password"


def test_register_creates_a_user_with_hashed_password(db_session: DbSession):
    user = AuthService(db_session).register(email=EMAIL, password=PASSWORD)

    assert user.email == EMAIL
    assert user.password_hash != PASSWORD  # never store the plaintext


def test_register_rejects_duplicate_email(db_session: DbSession):
    service = AuthService(db_session)
    service.register(email=EMAIL, password=PASSWORD)

    with pytest.raises(EmailAlreadyRegisteredError):
        service.register(email=EMAIL, password="a-different-password")


def test_register_normalizes_email_case(db_session: DbSession):
    service = AuthService(db_session)
    service.register(email="Trader@Sentinel.dev", password=PASSWORD)

    with pytest.raises(EmailAlreadyRegisteredError):
        service.register(email="trader@sentinel.dev", password=PASSWORD)


def test_authenticate_succeeds_with_correct_credentials(db_session: DbSession):
    service = AuthService(db_session)
    service.register(email=EMAIL, password=PASSWORD)

    user, raw_token = service.authenticate(
        email=EMAIL, password=PASSWORD, ip_address="127.0.0.1", user_agent="pytest"
    )

    assert user.email == EMAIL
    assert isinstance(raw_token, str) and len(raw_token) > 30


def test_authenticate_rejects_wrong_password(db_session: DbSession):
    service = AuthService(db_session)
    service.register(email=EMAIL, password=PASSWORD)

    with pytest.raises(InvalidCredentialsError):
        service.authenticate(
            email=EMAIL, password="wrong-password", ip_address="127.0.0.1", user_agent="pytest"
        )


def test_authenticate_unknown_email_same_error_as_wrong_password(db_session: DbSession):
    # Same exception type/message for "no such user" and "wrong password" —
    # an attacker probing the login endpoint can't use the response to
    # enumerate which emails have accounts.
    with pytest.raises(InvalidCredentialsError):
        AuthService(db_session).authenticate(
            email="nobody@sentinel.dev",
            password=PASSWORD,
            ip_address="127.0.0.1",
            user_agent="pytest",
        )


def test_account_locks_after_max_failed_attempts(db_session: DbSession):
    service = AuthService(db_session)
    service.register(email=EMAIL, password=PASSWORD)

    for _ in range(MAX_FAILED_LOGIN_ATTEMPTS):
        with pytest.raises(InvalidCredentialsError):
            service.authenticate(
                email=EMAIL, password="wrong", ip_address="127.0.0.1", user_agent="pytest"
            )

    # One more attempt, even with the CORRECT password, must now be locked.
    with pytest.raises(AccountLockedError):
        service.authenticate(
            email=EMAIL, password=PASSWORD, ip_address="127.0.0.1", user_agent="pytest"
        )


def test_successful_login_resets_failed_attempt_counter(db_session: DbSession):
    service = AuthService(db_session)
    user = service.register(email=EMAIL, password=PASSWORD)

    with pytest.raises(InvalidCredentialsError):
        service.authenticate(
            email=EMAIL, password="wrong", ip_address="127.0.0.1", user_agent="pytest"
        )

    service.authenticate(
        email=EMAIL, password=PASSWORD, ip_address="127.0.0.1", user_agent="pytest"
    )

    db_session.refresh(user)
    assert user.failed_login_attempts == 0


def test_get_current_user_returns_user_for_valid_token(db_session: DbSession):
    service = AuthService(db_session)
    service.register(email=EMAIL, password=PASSWORD)
    _, raw_token = service.authenticate(
        email=EMAIL, password=PASSWORD, ip_address="127.0.0.1", user_agent="pytest"
    )

    resolved = service.get_current_user(raw_token)

    assert resolved is not None
    assert resolved.email == EMAIL


def test_get_current_user_returns_none_for_garbage_token(db_session: DbSession):
    assert AuthService(db_session).get_current_user("not-a-real-token") is None


def test_logout_invalidates_the_session(db_session: DbSession):
    service = AuthService(db_session)
    service.register(email=EMAIL, password=PASSWORD)
    _, raw_token = service.authenticate(
        email=EMAIL, password=PASSWORD, ip_address="127.0.0.1", user_agent="pytest"
    )

    service.logout(raw_token)

    assert service.get_current_user(raw_token) is None
