"""
models/bank_staff.py — BankStaff Class
OOP: Inheritance (UserMixin), Encapsulation, Role-based access
"""
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from models.database_manager import DatabaseManager


class BankStaff(UserMixin):
    VALID_ROLES = {"ADMIN", "TELLER", "AUDITOR"}

    def __init__(self, staff_id, first_name, last_name, email,
                 role, branch_id, password_hash, created_at=None):
        self._staff_id      = staff_id
        self._first_name    = first_name
        self._last_name     = last_name
        self._email         = email
        self._role          = role
        self._branch_id     = branch_id
        self._password_hash = password_hash
        self._created_at    = created_at or datetime.now()
        # Expose role directly so Flask-Login templates can access current_user.role
        self.role           = role

    # Flask-Login — prefix 'staff_' distinguishes from customer IDs
    def get_id(self):
        return f"staff_{self._staff_id}"

    @property
    def staff_id(self):    return self._staff_id
    @property
    def full_name(self):   return f"{self._first_name} {self._last_name}"
    @property
    def first_name(self):  return self._first_name
    @property
    def last_name(self):   return self._last_name
    @property
    def email(self):       return self._email
    @property
    def branch_id(self):   return self._branch_id

    # Role checks
    def is_admin(self)   -> bool: return self._role == "ADMIN"
    def is_teller(self)  -> bool: return self._role in {"ADMIN", "TELLER"}
    def is_auditor(self) -> bool: return self._role in {"ADMIN", "AUDITOR"}
    def can_freeze_accounts(self) -> bool: return self._role == "ADMIN"
    def can_approve_loans(self)   -> bool: return self._role in {"ADMIN", "TELLER"}

    def verify_password(self, raw_password: str) -> bool:
        return check_password_hash(self._password_hash, raw_password)

    @staticmethod
    def hash_password(raw: str) -> str:
        return generate_password_hash(raw)

    @classmethod
    def register_staff(cls, first_name, last_name, email, role, branch_id, raw_password):
        if role not in cls.VALID_ROLES:
            raise ValueError(f"Invalid role: {role}")
        existing = DatabaseManager.execute_query(
            "SELECT staff_id FROM bankstaff WHERE email = :e", {"e": email}, fetch="one"
        )
        if existing:
            raise ValueError(f"Email {email} already registered.")

        # FIX: bind variable renamed from :ph to :hashed_pw
        # Werkzeug hashes contain "pbkdf2:sha256:..." — older oracledb versions
        # incorrectly re-parse colon-containing values as bind variable references,
        # causing ORA-01745. A distinct, unambiguous bind name avoids this.
        # Permanent fix: uv add oracledb --upgrade
        hashed_pw = cls.hash_password(raw_password)
        DatabaseManager.execute_dml(
            """INSERT INTO bankstaff
               (first_name, last_name, email, role, branch_id, password_hash, created_at)
               VALUES (:fn, :ln, :em, :role, :bid, :hashed_pw, SYSDATE)""",
            {"fn": first_name, "ln": last_name, "em": email,
             "role": role, "bid": branch_id, "hashed_pw": hashed_pw}
        )

    @classmethod
    def get_by_email(cls, email: str):
        row = DatabaseManager.execute_query(
            """SELECT staff_id, first_name, last_name, email,
                      role, branch_id, password_hash, created_at
               FROM bankstaff WHERE email = :e""",
            {"e": email}, fetch="one"
        )
        return cls(*row) if row else None

    @classmethod
    def get_by_id(cls, user_id):
        if not str(user_id).startswith("staff_"):
            return None
        sid = str(user_id).replace("staff_", "")
        row = DatabaseManager.execute_query(
            """SELECT staff_id, first_name, last_name, email,
                      role, branch_id, password_hash, created_at
               FROM bankstaff WHERE staff_id = :id""",
            {"id": sid}, fetch="one"
        )
        return cls(*row) if row else None

    @classmethod
    def get_all(cls):
        rows = DatabaseManager.execute_query(
            """SELECT staff_id, first_name, last_name, email,
                      role, branch_id, password_hash, created_at
               FROM bankstaff ORDER BY role, last_name"""
        )
        return [cls(*row) for row in rows]

    def __repr__(self):
        return f"<BankStaff id={self._staff_id} role={self._role}>"