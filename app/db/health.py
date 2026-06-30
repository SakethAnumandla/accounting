from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.database import engine


def check_database() -> tuple[bool, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "connected"
    except Exception as exc:
        return False, str(exc)


def check_database_session(db: Session) -> tuple[bool, str]:
    try:
        db.execute(text("SELECT 1"))
        return True, "connected"
    except Exception as exc:
        return False, str(exc)
