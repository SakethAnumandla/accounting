"""
Accounting Event Processor
"""

from __future__ import annotations

from app.integrations.bizwy.events.accounting_event import (
    AccountingEvent,
)


class AccountingEventProcessor:

    def process(
        self,
        event: AccountingEvent,
    ) -> None:
        """
        Processes an Accounting Event.

        Journal creation will be added
        in the next phase.
        """

        for entry in event.entries:

            print(
                entry.account_name,
                entry.debit,
                entry.credit,
            )
