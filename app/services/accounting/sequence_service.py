from sqlalchemy.orm import Session

from app.core.constants import SequenceModule
from app.models.system_sequence import SystemSequence
from app.repositories.system_sequence_repository import SystemSequenceRepository


class SequenceService:

    _PREFIXES = {
        SequenceModule.JOURNAL.value: "JV",
        SequenceModule.REVERSAL.value: "RV",
    }

    def __init__(self, repository: SystemSequenceRepository) -> None:
        self.repository = repository

    def next_journal_number(self, db: Session) -> str:
        return self._next(db, SequenceModule.JOURNAL.value, padding=6)

    def next_reversal_number(self, db: Session) -> str:
        return self._next(db, SequenceModule.REVERSAL.value, padding=6)

    def _next(self, db: Session, module: str, *, padding: int) -> str:
        prefix = self._PREFIXES[module]
        sequence = self.repository.get_for_update(db, module)

        if not sequence:
            sequence = SystemSequence(
                module=module,
                prefix=prefix,
                next_number=1,
            )
            db.add(sequence)
            db.flush()
            sequence = self.repository.get_for_update(db, module)

        assert sequence is not None
        current = sequence.next_number
        sequence.next_number = current + 1
        db.flush()
        return f"{prefix}{current:0{padding}d}"
