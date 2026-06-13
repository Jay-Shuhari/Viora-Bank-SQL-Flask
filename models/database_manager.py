"""
=============================================================
  models/database_manager.py — Oracle Database Manager
=============================================================
  OOP CONCEPTS:
    - Singleton Pattern: Only ONE connection pool is created
      for the entire application lifetime. Every class that
      needs the DB calls DatabaseManager.get_connection().
    - Encapsulation: Connection logic is hidden from callers.
    - Context Manager: Use `with DatabaseManager.get_connection()`
      for automatic cursor cleanup.

  WHY SINGLETON?
    Creating a new Oracle connection per request is expensive.
    A connection pool reuses connections, improving performance
    (Part 9 - Query Optimization).

  USAGE:
    conn = DatabaseManager.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM customers")
    conn.commit()  # for DML
    cursor.close()
    conn.close()   # returns to pool, does NOT close physically
=============================================================
"""

import oracledb


class DatabaseManager:
    """
    Singleton database manager.
    Wraps an oracledb connection pool for Oracle XE.
    All models import and use this class for DB access.
    """

    _pool = None  # Class-level pool — shared across all instances

    @classmethod
    def initialize(cls, user: str, password: str, dsn: str):
        """
        Called ONCE at app startup (in app.py create_app).
        Creates a connection pool of min=2, max=10 connections.
        """
        if cls._pool is None:
            cls._pool = oracledb.create_pool(
                user=user,
                password=password,
                dsn=dsn,
                min=2,
                max=10,
                increment=1
            )
            print(f"[DatabaseManager] Connection pool created -> {dsn}")

    @classmethod
    def get_connection(cls):
        """
        Acquire a connection from the pool.
        Caller must call conn.close() to return it to the pool.
        Raises RuntimeError if initialize() was never called.
        """
        if cls._pool is None:
            raise RuntimeError("DatabaseManager not initialized. Call initialize() first.")
        return cls._pool.acquire()

    @classmethod
    def execute_query(cls, sql: str, params: dict = None, fetch: str = "all"):
        """
        Convenience method for SELECT queries.

        Args:
            sql    : Oracle SQL string (use :param_name for bind variables)
            params : dict of bind variable values
            fetch  : "all" returns list of rows, "one" returns single row

        Returns:
            List of tuples (fetch=all) or single tuple (fetch=one)

        SECURITY NOTE:
            Always use bind variables (:name) — never format user input
            directly into SQL strings. This prevents SQL injection.
        """
        conn = cls.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, params or {})
            if fetch == "one":
                return cursor.fetchone()
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    @classmethod
    def execute_dml(cls, sql: str, params: dict = None, commit: bool = True):
        """
        Convenience method for INSERT / UPDATE / DELETE.

        Args:
            sql    : Oracle DML SQL string
            params : bind variable dict
            commit : auto-commit after execution (default True)

        Returns:
            Number of rows affected

        NOTE:
            For multi-step transactions (e.g., transfer = debit + credit),
            pass commit=False and manually call conn.commit() at the end
            so both steps succeed or both roll back (ACID compliance).
        """
        conn = cls.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, params or {})
            rowcount = cursor.rowcount
            if commit:
                conn.commit()
            return rowcount
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()

    @classmethod
    def call_procedure(cls, proc_name: str, params: list = None):
        """
        Calls a PL/SQL stored procedure by name.

        Args:
            proc_name : Procedure name (e.g., 'sp_deposit')
            params    : List of positional arguments

        Used for: deposit, withdrawal, fund transfer procedures (Part 7).
        """
        conn = cls.get_connection()
        try:
            cursor = conn.cursor()
            cursor.callproc(proc_name, params or [])
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()
