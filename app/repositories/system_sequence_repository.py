from datetime import date

from sqlalchemy.orm import Session

from app.models.system_sequence import SystemSequence
from app.repositories.base_repository import BaseRepository


class SystemSequenceRepository(BaseRepository[SystemSequence]):

    def __init__(self) -> None:
        super().__init__(SystemSequence)

    def get_for_update(
        self,
        db: Session,
        module: str,
    ) -> SystemSequence | None:
        return (
            db.query(SystemSequence)
            .filter(SystemSequence.module == module)
            .with_for_update()
            .first()
        )
