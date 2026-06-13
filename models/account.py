"""
=============================================================
  models/account.py — Abstract Account Base Class
=============================================================
  OOP CONCEPTS:
    - Abstraction: Account is an abstract class. You cannot
      instantiate it directly — only its subclasses.
    - Encapsulation: _balance is private. Access only via
      property. Modification only via deposit/withdraw methods.
    - Polymorphism: SavingsAccount and CurrentAccount both
      implement calculate_interest() differently.
    - Inheritance: Both subclasses inherit all base methods
      (get_balance, get_transactions) from Account.
    - Method Overriding: Each subclass overrides
      calculate_interest() and account_type_label().

  ACCOUNT TYPES:
    SavingsAccount  — earns interest, no overdraft
    CurrentAccount  — overdraft allowed up to a limit

  DB TABLE: ACCOUNTS
=============================================================
"""

from abc import ABC, abstractmethod
from datetime import datetime
from models.database_manager import DatabaseManager


class Account(ABC):
    """
    Abstract base class for all bank accounts.
    Cannot be instantiated directly.
    """

    def __init__(self, account_id, customer_id, account_number,
                 balance, status, branch_id, created_at=None):
        self._account_id     = account_id
        self._customer_id    = customer_id
        self._account_number = account_number
        self._balance        = float(balance)
        self._status         = status        # ACTIVE, FROZEN, CLOSED
        self._branch_id      = branch_id
        self._created_at     = created_at or datetime.now()

    # ── Abstract Methods (must be implemented by subclasses) ──
    @abstractmethod
    def calculate_interest(self) -> float:
        pass

    @abstractmethod
    def account_type_label(self) -> str:
        pass

    @abstractmethod
    def get_account_type_code(self) -> str:
        pass

    # ── Properties ────────────────────────────────────────────
    @property
    def account_id(self):     return self._account_id
    @property
    def customer_id(self):    return self._customer_id
    @property
    def account_number(self): return self._account_number
    @property
    def balance(self):        return self._balance
    @property
    def status(self):         return self._status
    @property
    def branch_id(self):      return self._branch_id
    @property
    def created_at(self):     return self._created_at

    def is_active(self) -> bool:
        return self._status == "ACTIVE"

    # ── Core Banking Operations ───────────────────────────────
    def deposit(self, amount: float, description: str = "Deposit") -> dict:
        if not self.is_active():
            raise ValueError("Cannot deposit into an inactive account.")
        if amount <= 0:
            raise ValueError("Deposit amount must be positive.")
        DatabaseManager.call_procedure("sp_deposit", [self._account_id, amount, description])
        self._balance = self._fetch_balance()
        return {"success": True, "new_balance": self._balance}

    def withdraw(self, amount: float, description: str = "Withdrawal") -> dict:
        if not self.is_active():
            raise ValueError("Cannot withdraw from an inactive account.")
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive.")
        DatabaseManager.call_procedure("sp_withdraw", [self._account_id, amount, description])
        self._balance = self._fetch_balance()
        return {"success": True, "new_balance": self._balance}

    def get_balance(self) -> float:
        self._balance = self._fetch_balance()
        return self._balance

    def _fetch_balance(self) -> float:
        row = DatabaseManager.execute_query(
            "SELECT balance FROM accounts WHERE account_id = :id",
            {"id": self._account_id}, fetch="one"
        )
        return float(row[0]) if row else self._balance

    def get_transactions(self, limit: int = 20) -> list:
        """
        Returns last `limit` transactions for this account.

        Tuple index map (matches account_detail.html):
          [0] transaction_id
          [1] account_id
          [2] transaction_type
          [3] amount
          [4] balance_after
          [5] description
          [6] transaction_date
        """
        return DatabaseManager.execute_query(
            """SELECT transaction_id, account_id, transaction_type, amount,
                      balance_after, description, transaction_date
               FROM transactions
               WHERE account_id = :id
               ORDER BY transaction_date DESC, transaction_id DESC
               FETCH FIRST :lim ROWS ONLY""",
            {"id": self._account_id, "lim": limit}
        )

    # ── Database Factory Methods ──────────────────────────────
    @classmethod
    def create_account(cls, customer_id: int, account_type: str,
                       branch_id: int, initial_deposit: float = 0):
        if initial_deposit < 0:
            raise ValueError("Initial deposit cannot be negative.")
        # account_number set to 'AUTO' — trigger generates a unique random 10-digit number
        DatabaseManager.execute_dml(
            """INSERT INTO accounts
               (customer_id, account_number, account_type,
                balance, status, branch_id, created_at)
               VALUES
               (:cid, 'AUTO', :atype, :bal, 'ACTIVE', :bid, SYSDATE)""",
            {"cid": customer_id, "atype": account_type,
             "bal": initial_deposit, "bid": branch_id}
        )
        row = DatabaseManager.execute_query(
            """SELECT account_id FROM accounts
               WHERE customer_id = :cid AND account_type = :atype
               ORDER BY created_at DESC
               FETCH FIRST 1 ROWS ONLY""",
            {"cid": customer_id, "atype": account_type}, fetch="one"
        )
        return row[0]

    @classmethod
    def get_by_id(cls, account_id: int):
        row = DatabaseManager.execute_query(
            """SELECT account_id, customer_id, account_number, account_type,
                      balance, status, branch_id, created_at
               FROM accounts WHERE account_id = :id""",
            {"id": account_id}, fetch="one"
        )
        return cls._row_to_account(row) if row else None

    @classmethod
    def get_by_customer(cls, customer_id: int) -> list:
        rows = DatabaseManager.execute_query(
            """SELECT account_id, customer_id, account_number, account_type,
                      balance, status, branch_id, created_at
               FROM accounts WHERE customer_id = :cid
               ORDER BY created_at ASC""",
            {"cid": customer_id}
        )
        return [cls._row_to_account(r) for r in rows]

    @classmethod
    def get_by_account_number(cls, acc_num: str):
        """Looks up account by account number string (e.g. VR0000000001)."""
        row = DatabaseManager.execute_query(
            """SELECT account_id, customer_id, account_number, account_type,
                      balance, status, branch_id, created_at
               FROM accounts WHERE account_number = :num""",
            {"num": acc_num.strip().upper()}, fetch="one"
        )
        return cls._row_to_account(row) if row else None

    @staticmethod
    def _row_to_account(row):
        """
        Factory: converts DB row tuple into correct subclass.
        row = (account_id, customer_id, account_number, account_type,
               balance, status, branch_id, created_at)
        """
        account_id, customer_id, account_number, account_type, \
            balance, status, branch_id, created_at = row
        args = (account_id, customer_id, account_number, balance, status, branch_id, created_at)
        if account_type == "SAV":
            return SavingsAccount(*args)
        elif account_type == "CUR":
            return CurrentAccount(*args)
        else:
            raise ValueError(f"Unknown account type: {account_type}")

    def __repr__(self):
        return (f"<{self.account_type_label()} "
                f"num={self._account_number} balance={self._balance:.2f}>")


# =============================================================
#  SavingsAccount
# =============================================================
class SavingsAccount(Account):
    ANNUAL_INTEREST_RATE = 0.035
    MINIMUM_BALANCE      = 500.0

    def calculate_interest(self) -> float:
        return round(self._balance * (self.ANNUAL_INTEREST_RATE / 12), 2)

    def account_type_label(self) -> str:   return "Savings Account"
    def get_account_type_code(self) -> str: return "SAV"

    def withdraw(self, amount: float, description: str = "Withdrawal") -> dict:
        if (self._balance - amount) < self.MINIMUM_BALANCE:
            raise ValueError(
                f"Insufficient funds. Savings accounts must maintain "
                f"a minimum balance of ₦{self.MINIMUM_BALANCE:,.2f}."
            )
        return super().withdraw(amount, description)


# =============================================================
#  CurrentAccount
# =============================================================
class CurrentAccount(Account):
    ANNUAL_INTEREST_RATE = 0.015
    OVERDRAFT_LIMIT      = 50_000.0

    def calculate_interest(self) -> float:
        if self._balance <= 0:
            return 0.0
        return round(self._balance * (self.ANNUAL_INTEREST_RATE / 12), 2)

    def account_type_label(self) -> str:   return "Current Account"
    def get_account_type_code(self) -> str: return "CUR"

    def withdraw(self, amount: float, description: str = "Withdrawal") -> dict:
        if (self._balance - amount) < -self.OVERDRAFT_LIMIT:
            raise ValueError(
                f"Overdraft limit exceeded. Maximum overdraft: "
                f"₦{self.OVERDRAFT_LIMIT:,.2f}."
            )
        return super().withdraw(amount, description)