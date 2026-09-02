from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session as DbSession

from app.models.session import Session as SessionModel


class SessionRepository:
    def __init__(self, db: DbSession):
        self.db = db

    def create(
        self,
        *,
        user_id: UUID,
        token_hash: str,
        expires_at: datetime,
        ip_address: str | None,
        user_agent: str | None,
    ) -> SessionModel:
        session = SessionModel(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            last_seen_at=datetime.now(UTC),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.add(session)
        self.db.flush()
        return session

    def get_by_token_hash(self, token_hash: str) -> SessionModel | None:
        stmt = select(SessionModel).where(SessionModel.token_hash == token_hash)
        return self.db.scalars(stmt).first()

    def touch(self, session: SessionModel) -> None:
        session.last_seen_at = datetime.now(UTC)
        self.db.add(session)
        self.db.flush()

    def delete(self, session: SessionModel) -> None:
        self.db.delete(session)
        self.db.flush()

    def delete_all_for_user(self, user_id: UUID) -> None:
        """Used on password reset — every existing session becomes untrusted."""
        self.db.execute(delete(SessionModel).where(SessionModel.user_id == user_id))
