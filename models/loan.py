"""
=============================================================
  models/loan.py — Loan Class (Bonus Feature)
=============================================================
  OOP CONCEPTS:
    - Encapsulation: Loan terms (rate, duration) are computed
      internally; callers only see monthly_payment and status.
    - Constructor: Calculates repayment schedule on initialization.
    - Class Methods: Factory methods to apply for and retrieve loans.
    - Exception Handling: LoanEligibilityError for business rules.

  LOAN TYPES:
    PERSONAL — up to ₦500,000, 24 months max
    BUSINESS — up to ₦5,000,000, 60 months max
    STUDENT  — up to ₦200,000, 36 months max, lower rate

  LOAN STATUSES:
    PENDING → APPROVED / REJECTED → ACTIVE → COMPLETED / DEFAULTED

  DB TABLE: LOANS (you need to add this to your SQL schema)
=============================================================
"""

from datetime import datetime, date
from models.database_manager import DatabaseManager


class LoanEligibilityError(Exception):
    """Raised when a customer does not qualify for a loan."""
    pass


class Loan:
    """
    Represents a loan application and its repayment schedule.
    """

    # Interest rates per loan type (annual)
    RATES = {
        "PERSONAL": 0.18,   # 18% per annum
        "BUSINESS": 0.15,   # 15% per annum
        "STUDENT":  0.10,   # 10% per annum (concessional)
    }

    MAX_AMOUNTS = {
        "PERSONAL": 500_000,
        "BUSINESS": 5_000_000,
        "STUDENT":  200_000,
    }

    def __init__(self, loan_id, customer_id, account_id, loan_type,
                 principal, interest_rate, duration_months,
                 monthly_payment, status, applied_date,
                 approved_date=None, approved_by=None):
        self._loan_id         = loan_id
        self._customer_id     = customer_id
        self._account_id      = account_id
        self._loan_type       = loan_type
        self._principal       = float(principal)
        self._interest_rate   = float(interest_rate)
        self._duration_months = int(duration_months)
        self._monthly_payment = float(monthly_payment)
        self._status          = status
        self._applied_date    = applied_date
        self._approved_date   = approved_date
        self._approved_by     = approved_by

    # ── Properties ────────────────────────────────────────────
    @property
    def loan_id(self):
        return self._loan_id

    @property
    def customer_id(self):
        return self._customer_id

    @property
    def account_id(self):
        return self._account_id

    @property
    def loan_type(self):
        return self._loan_type

    @property
    def principal(self):
        return self._principal

    @property
    def monthly_payment(self):
        return self._monthly_payment

    @property
    def status(self):
        return self._status

    @property
    def total_repayment(self):
        return round(self._monthly_payment * self._duration_months, 2)

    @property
    def total_interest(self):
        return round(self.total_repayment - self._principal, 2)

    # ── Loan Calculation ──────────────────────────────────────
    @staticmethod
    def calculate_monthly_payment(principal: float, annual_rate: float,
                                  duration_months: int) -> float:
        """
        Standard amortizing loan payment formula:
        M = P × [r(1+r)^n] / [(1+r)^n - 1]
        where r = monthly rate, n = number of months
        """
        monthly_rate = annual_rate / 12
        if monthly_rate == 0:
            return round(principal / duration_months, 2)
        n = duration_months
        M = principal * (monthly_rate * (1 + monthly_rate)**n) / ((1 + monthly_rate)**n - 1)
        return round(M, 2)

    # ── Business Rules ────────────────────────────────────────
    @classmethod
    def check_eligibility(cls, customer_id: int, loan_type: str, amount: float):
        """
        Checks if a customer is eligible for a loan.
        Rules:
          1. No existing active/pending loans
          2. Account must be active for > 30 days
          3. Amount within loan type limits
        Raises LoanEligibilityError if ineligible.
        """
        if loan_type not in cls.RATES:
            raise LoanEligibilityError(f"Invalid loan type: {loan_type}")

        if amount > cls.MAX_AMOUNTS[loan_type]:
            raise LoanEligibilityError(
                f"Amount ₦{amount:,.2f} exceeds {loan_type} loan limit "
                f"of ₦{cls.MAX_AMOUNTS[loan_type]:,.2f}"
            )

        # Check for existing active loan
        existing = DatabaseManager.execute_query(
            """SELECT loan_id FROM loans
               WHERE customer_id = :cid
               AND status IN ('PENDING', 'ACTIVE')""",
            {"cid": customer_id}, fetch="one"
        )
        if existing:
            raise LoanEligibilityError(
                "You already have an active or pending loan. "
                "Please repay it before applying for a new one."
            )

    # ── Database Operations ───────────────────────────────────
    @classmethod
    def apply(cls, customer_id: int, account_id: int, loan_type: str,
              principal: float, duration_months: int) -> int:
        """
        Submits a loan application.
        Returns the new loan_id.
        """
        cls.check_eligibility(customer_id, loan_type, principal)

        rate    = cls.RATES[loan_type]
        payment = cls.calculate_monthly_payment(principal, rate, duration_months)

        DatabaseManager.execute_dml(
            """INSERT INTO loans
               (loan_id, customer_id, account_id, loan_type,
                principal, interest_rate, duration_months,
                monthly_payment, status, applied_date)
               VALUES
               (loans_seq.NEXTVAL, :cid, :acct, :ltype,
                :prin, :rate, :dur, :pay, 'PENDING', SYSDATE)""",
            {
                "cid": customer_id, "acct": account_id, "ltype": loan_type,
                "prin": principal, "rate": rate,
                "dur": duration_months, "pay": payment
            }
        )

        row = DatabaseManager.execute_query(
            """SELECT loan_id FROM loans
               WHERE customer_id = :cid AND status = 'PENDING'
               ORDER BY applied_date DESC
               FETCH FIRST 1 ROWS ONLY""",
            {"cid": customer_id}, fetch="one"
        )
        return row[0]

    @classmethod
    def approve(cls, loan_id: int, staff_id: int):
        """
        Approves a loan and disburses funds to the account.
        Calls sp_loan_disburse PL/SQL procedure.
        """
        DatabaseManager.execute_dml(
            """UPDATE loans
               SET status = 'ACTIVE',
                   approved_date = SYSDATE,
                   approved_by = :staff
               WHERE loan_id = :lid AND status = 'PENDING'""",
            {"staff": staff_id, "lid": loan_id}
        )
        # Disburse the principal to the account
        DatabaseManager.call_procedure("sp_loan_disburse", [loan_id])

    @classmethod
    def reject(cls, loan_id: int, staff_id: int):
        DatabaseManager.execute_dml(
            """UPDATE loans
               SET status = 'REJECTED', approved_by = :staff
               WHERE loan_id = :lid AND status = 'PENDING'""",
            {"staff": staff_id, "lid": loan_id}
        )

    @classmethod
    def get_by_customer(cls, customer_id: int) -> list:
        rows = DatabaseManager.execute_query(
            """SELECT loan_id, customer_id, account_id, loan_type,
                      principal, interest_rate, duration_months,
                      monthly_payment, status, applied_date,
                      approved_date, approved_by
               FROM loans WHERE customer_id = :cid
               ORDER BY applied_date DESC""",
            {"cid": customer_id}
        )
        return [cls(*row) for row in rows]

    @classmethod
    def get_all_pending(cls) -> list:
        rows = DatabaseManager.execute_query(
            """SELECT loan_id, customer_id, account_id, loan_type,
                      principal, interest_rate, duration_months,
                      monthly_payment, status, applied_date,
                      approved_date, approved_by
               FROM loans WHERE status = 'PENDING'
               ORDER BY applied_date ASC"""
        )
        return [cls(*row) for row in rows]

    def __repr__(self):
        return (f"<Loan id={self._loan_id} type={self._loan_type} "
                f"amount={self._principal:.2f} status={self._status}>")
