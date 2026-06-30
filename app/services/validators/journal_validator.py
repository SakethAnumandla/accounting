from decimal import Decimal

from sqlalchemy.orm import Session

from app.exceptions import (
    DuplicateJournalLineException,
    InvalidJournalLineException,
    InvalidReferenceException,
    JournalMinimumLinesException,
    JournalNotBalancedException,
    ZeroAmountLineException,
)
from app.exceptions.accounting_engine import EmptyJournalException, NegativeAmountException
from app.repositories.chart_of_account_repository import ChartOfAccountRepository
from app.schemas.journal import JournalCreate, JournalLineCreate
from app.services.validators.chart_of_account_validator import ChartOfAccountValidator


class JournalValidator:

    MIN_LINES = 2

    def __init__(
        self,
        account_repository: ChartOfAccountRepository,
    ) -> None:
        self.account_validator = ChartOfAccountValidator(account_repository)

    def validate_create(
        self,
        db: Session,
        journal_data: JournalCreate,
    ) -> tuple[Decimal, Decimal]:
        self._validate_reference(journal_data.reference_number)
        return self._validate_lines(db, journal_data.journal_lines)

    def validate_lines(
        self,
        db: Session,
        lines: list[JournalLineCreate],
    ) -> tuple[Decimal, Decimal]:
        return self._validate_lines(db, lines)

    def _validate_reference(self, reference_number: str | None) -> None:
        if reference_number is not None and not reference_number.strip():
            raise InvalidReferenceException()

    def _validate_lines(
        self,
        db: Session,
        lines: list[JournalLineCreate],
    ) -> tuple[Decimal, Decimal]:
        if not lines:
            raise EmptyJournalException()

        if len(lines) < self.MIN_LINES:
            raise JournalMinimumLinesException()

        line_keys: set[tuple[int, int]] = set()
        total_debit = Decimal("0.00")
        total_credit = Decimal("0.00")

        for line in lines:
            if line.debit < 0 or line.credit < 0:
                raise NegativeAmountException(line.line_number)

            if line.debit > 0 and line.credit > 0:
                raise InvalidJournalLineException(
                    "A line cannot have both debit and credit amounts.",
                    line.line_number,
                )

            if line.debit == 0 and line.credit == 0:
                raise ZeroAmountLineException(line.line_number)

            key = (line.account_id, line.line_number)
            if key in line_keys:
                raise DuplicateJournalLineException()
            line_keys.add(key)

            self.account_validator.get_active_account(db, line.account_id)

            total_debit += Decimal(str(line.debit))
            total_credit += Decimal(str(line.credit))

        if total_debit != total_credit:
            raise JournalNotBalancedException()

        return total_debit, total_credit
