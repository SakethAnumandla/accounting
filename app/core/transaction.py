from sqlalchemy.orm import Session

from app.core.logger import get_logger

logger = get_logger(__name__)


class TransactionManager:
    """Central transaction boundary controlled by the service layer."""

    @staticmethod
    def commit(db: Session) -> None:
        db.commit()
        logger.debug("Transaction committed.")

    @staticmethod
    def rollback(db: Session) -> None:
        db.rollback()
        logger.debug("Transaction rolled back.")

    @staticmethod
    def flush(db: Session) -> None:
        db.flush()
