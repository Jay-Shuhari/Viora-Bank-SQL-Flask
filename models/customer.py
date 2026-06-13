"""
models/customer.py — Customer Class
OOP: Encapsulation, Flask-Login (UserMixin), Factory class methods
"""
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from models.database_manager import DatabaseManager


class Customer(UserMixin):
    def __init__(self, customer_id, first_name, last_name, email,
                 phone, address, date_of_birth, pin_hash, created_at=None):
        self._customer_id   = customer_id
        self._first_name    = first_name
        self._last_name     = last_name
        self._email         = email
        self._phone         = phone
        self._address       = address
        self._date_of_birth = date_of_birth
        self._pin_hash      = pin_hash
        self._created_at    = created_at or datetime.now()
        # Direct attribute so base.html can do current_user.role
        self.role           = "customer"

    def get_id(self):
        return f"customer_{self._customer_id}"

    @property
    def customer_id(self):   return self._customer_id
    @property
    def full_name(self):     return f"{self._first_name} {self._last_name}"
    @property
    def first_name(self):    return self._first_name
    @property
    def last_name(self):     return self._last_name
    @property
    def email(self):         return self._email
    @property
    def phone(self):         return self._phone
    @property
    def address(self):       return self._address
    @property
    def date_of_birth(self): return self._date_of_birth
    @property
    def created_at(self):    return self._created_at

    def verify_pin(self, raw_pin: str) -> bool:
        return check_password_hash(self._pin_hash, raw_pin)

    @staticmethod
    def hash_pin(raw_pin: str) -> str:
        return generate_password_hash(raw_pin)

    @classmethod
    def register(cls, first_name, last_name, email, phone, address, date_of_birth, raw_pin):
        existing = DatabaseManager.execute_query(
            "SELECT customer_id FROM customers WHERE email = :e", {"e": email}, fetch="one"
        )
        if existing:
            raise ValueError(f"Email {email} is already registered.")

        # FIX: bind variable renamed from :pin_hash to :hashed_pin
        # Werkzeug hashes contain "pbkdf2:sha256:..." — older oracledb versions
        # incorrectly re-parse colon-containing values as bind variable references,
        # causing ORA-01745. A distinct, unambiguous bind name avoids this.
        # Permanent fix: uv add oracledb --upgrade
        hashed_pin = cls.hash_pin(raw_pin)
        DatabaseManager.execute_dml(
            """INSERT INTO customers
               (first_name, last_name, email, phone, address, date_of_birth, pin_hash, created_at)
               VALUES (:fn, :ln, :em, :ph, :addr,
                       TO_DATE(:dob, 'YYYY-MM-DD'), :hashed_pin, SYSDATE)""",
            {"fn": first_name, "ln": last_name, "em": email, "ph": phone,
             "addr": address, "dob": str(date_of_birth), "hashed_pin": hashed_pin}
        )
        row = DatabaseManager.execute_query(
            "SELECT customer_id FROM customers WHERE email = :e", {"e": email}, fetch="one"
        )
        return row[0]

    @classmethod
    def get_by_email(cls, email: str):
        row = DatabaseManager.execute_query(
            """SELECT customer_id, first_name, last_name, email, phone,
                      address, date_of_birth, pin_hash, created_at
               FROM customers WHERE email = :e""",
            {"e": email}, fetch="one"
        )
        return cls(*row) if row else None

    @classmethod
    def get_by_id(cls, user_id):
        if not str(user_id).startswith("customer_"):
            return None
        cid = str(user_id).replace("customer_", "")
        row = DatabaseManager.execute_query(
            """SELECT customer_id, first_name, last_name, email, phone,
                      address, date_of_birth, pin_hash, created_at
               FROM customers WHERE customer_id = :id""",
            {"id": cid}, fetch="one"
        )
        return cls(*row) if row else None

    @classmethod
    def get_all(cls):
        rows = DatabaseManager.execute_query(
            """SELECT customer_id, first_name, last_name, email, phone,
                      address, date_of_birth, pin_hash, created_at
               FROM customers ORDER BY created_at DESC"""
        )
        return [cls(*row) for row in rows]

    def __repr__(self):
        return f"<Customer id={self._customer_id} name={self.full_name}>"