from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.models.account_mapping import AccountMapping
from app.repositories.base_repository import BaseRepository


class AccountMappingRepository(BaseRepository[AccountMapping]):

    def __init__(self) -> None:
        super().__init__(AccountMapping)

    def get_by_id(
        self,
        db: Session,
        mapping_id: int,
    ) -> AccountMapping | None:
        return (
            self._base_query(
                db,
                eager_load=[
                    joinedload(AccountMapping.debit_account),
                    joinedload(AccountMapping.credit_account),
                ],
            )
            .filter(AccountMapping.id == mapping_id)
            .first()
        )

    def get_all_active(self, db: Session) -> list[AccountMapping]:
        return self.get_all(
            db,
            is_active=True,
            order_by=AccountMapping.category,
        )

    def get_exact(
        self,
        db: Session,
        *,
        source: str,
        category: str,
        sub_category: str | None = None,
        payment_mode: str | None = None,
    ) -> AccountMapping | None:
        query = self._base_query(db).filter(
            AccountMapping.source == source,
            AccountMapping.category == category,
        )
        if sub_category is None:
            query = query.filter(AccountMapping.sub_category.is_(None))
        else:
            query = query.filter(AccountMapping.sub_category == sub_category)
        if payment_mode is None:
            query = query.filter(AccountMapping.payment_mode.is_(None))
        else:
            query = query.filter(AccountMapping.payment_mode == payment_mode)
        return query.first()

    def get_by_category(
        self,
        db: Session,
        *,
        source: str,
        category: str,
        sub_category: str | None = None,
        payment_mode: str | None = None,
    ) -> AccountMapping | None:
        query = (
            self._base_query(
                db,
                eager_load=[
                    joinedload(AccountMapping.debit_account),
                    joinedload(AccountMapping.credit_account),
                ],
            )
            .filter(
                AccountMapping.source == source,
                AccountMapping.category == category,
                AccountMapping.is_active.is_(True),
            )
        )

        if sub_category:
            query = query.filter(
                or_(
                    AccountMapping.sub_category == sub_category,
                    AccountMapping.sub_category.is_(None),
                )
            )

        if payment_mode:
            exact = query.filter(AccountMapping.payment_mode == payment_mode).first()
            if exact:
                return exact

        return query.filter(AccountMapping.payment_mode.is_(None)).first()

    def get_by_payment_mode(
        self,
        db: Session,
        *,
        source: str,
        payment_mode: str,
    ) -> AccountMapping | None:
        return self.get(
            db,
            source=source,
            payment_mode=payment_mode,
            is_active=True,
        )
