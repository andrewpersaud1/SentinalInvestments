class AppError(Exception):
    """Base for all domain errors that should become a structured API response.

    Route handlers never raise HTTPException directly for business errors —
    services raise these, and a single FastAPI exception handler (see main.py)
    turns them into the {"error": {code, message, request_id}} shape every
    client can rely on.
    """

    status_code: int = 400
    code: str = "app_error"

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class InvalidCredentialsError(AppError):
    status_code = 401
    code = "invalid_credentials"


class AccountLockedError(AppError):
    status_code = 423
    code = "account_locked"


class EmailAlreadyRegisteredError(AppError):
    status_code = 409
    code = "email_already_registered"


class NotAuthenticatedError(AppError):
    status_code = 401
    code = "not_authenticated"
