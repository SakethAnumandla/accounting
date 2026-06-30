from collections.abc import Generator

from sqlalchemy.orm import Session

from app.core.transaction import TransactionManager
from app.db.session import SessionLocal


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    except Exception:
        TransactionManager.rollback(db)
        raise
    finally:
        db.close()
