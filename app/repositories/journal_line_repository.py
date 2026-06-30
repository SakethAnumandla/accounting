from sqlalchemy.orm import Session

from app.models.journal_line import JournalLine
from app.repositories.base_repository import BaseRepository


class JournalLineRepository(BaseRepository[JournalLine]):

    def __init__(self) -> None:
        super().__init__(JournalLine)
