"""
=============================================================
  models/transaction.py — Transaction & TransferService Classes
=============================================================
  OOP CONCEPTS:
    - Encapsulation: Transaction data is read-only after creation.
    - Abstraction: TransferService hides the complexity of
      ACID-compliant fund transfers behind a single method call.
    - Exception Handling: Custom exceptions for business rule
      violations (insufficient funds, invalid accounts).
    - ACID Compliance:
        Atomicity   — both debit and credit succeed or both fail
        Consistency — balances are never left in partial state
        Isolation   — handled by Oracle row-level locking
        Durability  — Oracle WAL ensures committed data survives crash

  CLASSES:
    Transaction     — immutable record of a single financial event
    TransferService — orchestrates fund transfers between accounts

  DB TABLES: TRANSACTIONS, TRANSFERS
=============================================================
"""

from datetime import datetime
from models.database_manager import DatabaseManager


# ── Custom Exceptions ─────────────────────────────────────────
class InsufficientFundsError(Exception):
    """Raised when a withdrawal or transfer exceeds available balance."""
    pass

class InvalidAccountError(Exception):
    """Raised when an account does not exist or is inactive."""
    pass

class TransactionError(Exception):
    """General transaction processing error."""
    pass


class Transaction:
    """
    Represents a single financial event (deposit, withdrawal, transfer).
    Immutable after creation — transactions are never edited, only appended.

    TRANSACTION TYPES:
        DEP  — Deposit
        WDR  — Withdrawal
        TRF  — Transfer (both debit and credit legs)
        INT  — Interest credit
        LNP  — Loan payment
    """

    VALID_TYPES = {"DEP", "WDR", "TRF", "INT", "LNP"}

    def __init__(self, transaction_id, account_id, transaction_type,
                 amount, balance_after, description, transaction_date=None):
        self._transaction_id   = transaction_id
        self._account_id       = account_id
        self._transaction_type = transaction_type
        self._amount           = float(amount)
        self._balance_after    = float(balance_after)
        self._description      = description
        self._transaction_date = transaction_date or datetime.now()

    # ── Properties ────────────────────────────────────────────
    @property
    def transaction_id(self):
        return self._transaction_id

    @property
    def account_id(self):
        return self._account_id

    @property
    def transaction_type(self):
        return self._transaction_type

    @property
    def amount(self):
        return self._amount

    @property
    def balance_after(self):
        return self._balance_after

    @property
    def description(self):
        return self._description

    @property
    def transaction_date(self):
        return self._transaction_date

    @property
    def type_label(self):
        labels = {
            "DEP": "Deposit", "WDR": "Withdrawal",
            "TRF": "Transfer", "INT": "Interest", "LNP": "Loan Payment"
        }
        return labels.get(self._transaction_type, self._transaction_type)

    @property
    def is_credit(self):
        """True if money came INTO the account (positive event)."""
        return self._transaction_type in {"DEP", "INT"}

    # ── Database Operations ───────────────────────────────────
    @classmethod
    def record(cls, account_id: int, transaction_type: str,
               amount: float, balance_after: float, description: str):
        """
        Inserts a transaction record into the TRANSACTIONS table.
        Called internally by sp_deposit / sp_withdraw PL/SQL procedures,
        but also available from Python for direct inserts.
        """
        if transaction_type not in cls.VALID_TYPES:
            raise ValueError(f"Invalid transaction type: {transaction_type}")

        DatabaseManager.execute_dml(
            """INSERT INTO transactions
               (transaction_id, account_id, transaction_type,
                amount, balance_after, description, transaction_date)
               VALUES
               (transactions_seq.NEXTVAL, :acct, :ttype,
                :amt, :bal, :desc, SYSDATE)""",
            {
                "acct": account_id, "ttype": transaction_type,
                "amt": amount, "bal": balance_after, "desc": description
            }
        )

    @classmethod
    def get_by_account(cls, account_id: int, limit: int = 50):
        """Returns recent transactions for an account."""
        rows = DatabaseManager.execute_query(
            """SELECT transaction_id, account_id, transaction_type,
                      amount, balance_after, description, transaction_date
               FROM transactions
               WHERE account_id = :id
               ORDER BY transaction_date DESC, transaction_id DESC
               FETCH FIRST :lim ROWS ONLY""",
            {"id": account_id, "lim": limit}
        )
        return [cls(*row) for row in rows]

    @classmethod
    def get_all_recent(cls, limit: int = 100):
        """Admin view — returns latest transactions across all accounts."""
        rows = DatabaseManager.execute_query(
            """SELECT t.transaction_id, t.account_id, t.transaction_type,
                      t.amount, t.balance_after, t.description, t.transaction_date
               FROM transactions t
               ORDER BY t.transaction_date DESC, t.transaction_id DESC
               FETCH FIRST :lim ROWS ONLY""",
            {"lim": limit}
        )
        return [cls(*row) for row in rows]

    def __repr__(self):
        return (f"<Transaction id={self._transaction_id} "
                f"type={self._transaction_type} amount={self._amount:.2f}>")


# =============================================================
#  TransferService — Fund Transfer Orchestrator
# =============================================================
class TransferService:
    """
    Handles fund transfers between two accounts.

    DESIGN:
      This is a service class (not instantiated per transfer).
      All methods are @staticmethod — no state needed.

    ACID COMPLIANCE:
      The underlying PL/SQL procedure sp_transfer handles
      atomicity. If the debit succeeds but credit fails,
      Oracle rolls back the entire transaction automatically.

    FRAUD DETECTION:
      flag_suspicious() checks transfer patterns and marks
      transfers above threshold for admin review.
    """

    FRAUD_THRESHOLD = 500_000.0   # Transfers above this get flagged
    DAILY_LIMIT     = 1_000_000.0 # Max transfer per day per account

    @staticmethod
    def transfer(from_account_id: int, to_account_number: str,
                 amount: float, description: str = "Fund Transfer") -> dict:
        """
        Executes a fund transfer via PL/SQL sp_transfer procedure.

        Args:
            from_account_id  : Source account ID (integer)
            to_account_number: Destination account number (string)
            amount           : Transfer amount
            description      : Optional note

        Returns:
            dict with transfer_id, success flag, new balance

        Raises:
            InvalidAccountError : destination account not found
            InsufficientFundsError : source has insufficient funds
            TransactionError    : any other failure
        """
        from models.account import Account

        # Validate destination account exists
        dest = Account.get_by_account_number(to_account_number)
        if not dest:
            raise InvalidAccountError(
                f"Destination account {to_account_number} not found."
            )
        if not dest.is_active():
            raise InvalidAccountError(
                f"Destination account {to_account_number} is not active."
            )

        # Validate amount
        if amount <= 0:
            raise TransactionError("Transfer amount must be positive.")

        # Check daily limit
        TransferService._check_daily_limit(from_account_id, amount)

        # Execute transfer via PL/SQL (atomic)
        try:
            transfer_ref = DatabaseManager.execute_query(
                "SELECT transfers_seq.NEXTVAL FROM dual", fetch="one"
            )[0]

            DatabaseManager.call_procedure(
                "sp_transfer",
                [from_account_id, dest.account_id, amount, description, transfer_ref]
            )

            # Check fraud threshold and flag if needed
            is_flagged = TransferService.flag_suspicious(amount, from_account_id)

            return {
                "success": True,
                "transfer_id": transfer_ref,
                "amount": amount,
                "destination": to_account_number,
                "flagged": is_flagged
            }

        except Exception as e:
            error_msg = str(e)
            if "INSUFFICIENT" in error_msg.upper():
                raise InsufficientFundsError("Insufficient funds for this transfer.")
            raise TransactionError(f"Transfer failed: {error_msg}")

    @staticmethod
    def _check_daily_limit(account_id: int, amount: float):
        """
        Checks if today's total outgoing transfers exceed the daily limit.
        Raises TransactionError if limit would be exceeded.
        """
        row = DatabaseManager.execute_query(
            """SELECT NVL(SUM(amount), 0)
               FROM transfers
               WHERE from_account_id = :id
               AND TRUNC(transfer_date) = TRUNC(SYSDATE)
               AND status = 'COMPLETED'""",
            {"id": account_id}, fetch="one"
        )
        today_total = float(row[0]) if row else 0.0

        if today_total + amount > TransferService.DAILY_LIMIT:
            raise TransactionError(
                f"Daily transfer limit of ₦{TransferService.DAILY_LIMIT:,.2f} exceeded."
            )

    @staticmethod
    def flag_suspicious(amount: float, account_id: int) -> bool:
        """
        Fraud Detection Logic (Bonus Feature).

        Flags a transfer if:
          1. Amount exceeds FRAUD_THRESHOLD (₦500,000), OR
          2. Account has made 5+ transfers in the last hour

        Flagged transfers are recorded in AUDIT_LOGS with
        action_type = 'FRAUD_ALERT' for admin review.
        """
        flagged = False
        reason = None

        # Rule 1: Large amount
        if amount >= TransferService.FRAUD_THRESHOLD:
            flagged = True
            reason = f"Large transfer: ₦{amount:,.2f} exceeds threshold"

        # Rule 2: Velocity check (5+ transfers in last hour)
        if not flagged:
            row = DatabaseManager.execute_query(
                """SELECT COUNT(*)
                   FROM transfers
                   WHERE from_account_id = :id
                   AND transfer_date >= SYSDATE - (1/24)""",
                {"id": account_id}, fetch="one"
            )
            if row and int(row[0]) >= 5:
                flagged = True
                reason = "High velocity: 5+ transfers in last hour"

        if flagged:
            DatabaseManager.execute_dml(
                """INSERT INTO audit_logs
                   (log_id, account_id, action_type, description, log_date, status)
                   VALUES
                   (audit_seq.NEXTVAL, :acct, 'FRAUD_ALERT', :reason, SYSDATE, 'PENDING')""",
                {"acct": account_id, "reason": reason}
            )

        return flagged

    @staticmethod
    def get_transfer_history(account_id: int, limit: int = 20) -> list:
        """Returns recent transfers involving this account (sent or received)."""
        return DatabaseManager.execute_query(
            """SELECT transfer_id, from_account_id, to_account_id,
                      amount, description, status, transfer_date
               FROM transfers
               WHERE from_account_id = :id OR to_account_id = :id
               ORDER BY transfer_date DESC, transfer_id DESC
               FETCH FIRST :lim ROWS ONLY""",
            {"id": account_id, "lim": limit}
        )
