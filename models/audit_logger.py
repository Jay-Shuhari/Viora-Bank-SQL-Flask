"""
=============================================================
  models/audit_logger.py — AuditLogger Class
=============================================================
  OOP CONCEPTS:
    - Encapsulation: Logging logic is isolated in one class.
      No other class needs to know how logs are written.
    - Static Methods: AuditLogger has no instance state —
      all methods are class-level utilities.
    - Abstraction: Callers just call AuditLogger.log(...).
      They don't care about the INSERT statement details.

  PURPOSE:
    Provides application-level audit logging from Python.
    Complements Oracle DB-level triggers (which log automatically).

    Tracks:
      - LOGIN / LOGOUT events
      - FAILED_LOGIN attempts
      - ACCOUNT_CREATED / ACCOUNT_FROZEN
      - FRAUD_ALERT flags
      - ADMIN_ACTION events
      - LOAN_APPROVED / LOAN_REJECTED

  DB TABLE: AUDIT_LOGS
=============================================================
"""

from datetime import datetime
from models.database_manager import DatabaseManager


class AuditLogger:
    """
    Centralized audit logging service.
    Writes structured log entries to the AUDIT_LOGS table.
    """

    # Action type constants
    LOGIN           = "LOGIN"
    LOGOUT          = "LOGOUT"
    FAILED_LOGIN    = "FAILED_LOGIN"
    ACCOUNT_CREATED = "ACCOUNT_CREATED"
    ACCOUNT_FROZEN  = "ACCOUNT_FROZEN"
    ACCOUNT_CLOSED  = "ACCOUNT_CLOSED"
    FRAUD_ALERT     = "FRAUD_ALERT"
    ADMIN_ACTION    = "ADMIN_ACTION"
    LOAN_APPLIED    = "LOAN_APPLIED"
    LOAN_APPROVED   = "LOAN_APPROVED"
    LOAN_REJECTED   = "LOAN_REJECTED"
    PROFILE_UPDATE  = "PROFILE_UPDATE"

    @staticmethod
    def log(action_type: str, description: str,
            account_id: int = None, staff_id: int = None,
            customer_id: int = None, status: str = "SUCCESS",
            ip_address: str = None):
        """
        Writes an audit log entry to AUDIT_LOGS table.

        Args:
            action_type  : One of the class constants above
            description  : Human-readable detail of the event
            account_id   : Related account (if applicable)
            staff_id     : Staff member who performed the action
            customer_id  : Customer involved (if applicable)
            status       : 'SUCCESS', 'FAILED', 'PENDING'
            ip_address   : Caller's IP for login tracking

        NOTE:
            Never raise exceptions from this method.
            Audit logging should never crash the main application.
            Failures are silently swallowed and printed to console.
        """
        try:
            DatabaseManager.execute_dml(
                """INSERT INTO audit_logs
                   (log_id, action_type, description, account_id,
                    staff_id, customer_id, status, ip_address, log_date)
                   VALUES
                   (audit_seq.NEXTVAL, :atype, :descr, :acct,
                    :staff, :cust, :status, :ip, SYSDATE)""",
                {
                    "atype": action_type,
                    "descr": description[:500],  # FIX: :desc renamed to :descr — DESC is an Oracle reserved word
                    "acct": account_id,
                    "staff": staff_id,
                    "cust": customer_id,
                    "status": status,
                    "ip": ip_address
                }
            )
        except Exception as e:
            # Audit logging must not crash the app
            print(f"[AuditLogger] WARNING: Failed to write log — {e}")

    @staticmethod
    def get_recent_logs(limit: int = 100, action_type: str = None) -> list:
        """
        Retrieves audit logs for admin dashboard.
        Optionally filtered by action_type.
        """
        if action_type:
            return DatabaseManager.execute_query(
                """SELECT log_id, action_type, description, account_id,
                          staff_id, customer_id, status, ip_address, log_date
                   FROM audit_logs
                   WHERE action_type = :atype
                   ORDER BY log_date DESC
                   FETCH FIRST :lim ROWS ONLY""",
                {"atype": action_type, "lim": limit}
            )
        return DatabaseManager.execute_query(
            """SELECT log_id, action_type, description, account_id,
                      staff_id, customer_id, status, ip_address, log_date
               FROM audit_logs
               ORDER BY log_date DESC
               FETCH FIRST :lim ROWS ONLY""",
            {"lim": limit}
        )

    @staticmethod
    def get_fraud_alerts(pending_only: bool = True) -> list:
        """Returns fraud-flagged entries for admin review."""
        status_filter = "AND status = 'PENDING'" if pending_only else ""
        return DatabaseManager.execute_query(
            f"""SELECT log_id, action_type, description, account_id,
                       customer_id, status, log_date
                FROM audit_logs
                WHERE action_type = 'FRAUD_ALERT'
                {status_filter}
                ORDER BY log_date DESC"""
        )

    @staticmethod
    def resolve_fraud_alert(log_id: int, staff_id: int):
        """Marks a fraud alert as reviewed by an admin."""
        DatabaseManager.execute_dml(
            """UPDATE audit_logs
               SET status = 'RESOLVED', staff_id = :staff
               WHERE log_id = :lid AND action_type = 'FRAUD_ALERT'""",
            {"staff": staff_id, "lid": log_id}
        )