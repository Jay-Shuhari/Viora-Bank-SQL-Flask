"""
=============================================================
  routes/admin.py — Admin Dashboard Routes
=============================================================
  ROUTES:
    GET  /admin/dashboard          — overview stats
    GET  /admin/customers          — all customers
    GET  /admin/customer/<id>      — customer detail
    POST /admin/freeze/<account_id>— freeze/unfreeze account
    GET  /admin/transactions        — all recent transactions
    GET  /admin/audit-logs          — audit log viewer
    GET  /admin/fraud-alerts        — pending fraud flags
    POST /admin/resolve-fraud/<id>  — mark fraud alert resolved
    POST /admin/staff/create        — add new staff member

  ACCESS CONTROL:
    @admin_required — custom decorator, only ADMIN and TELLER roles.
    Certain actions (freeze, create staff) require ADMIN role only.
=============================================================
"""

from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from models.customer import Customer
from models.account import Account
from models.transaction import Transaction
from models.bank_staff import BankStaff
from models.audit_logger import AuditLogger
from models.database_manager import DatabaseManager

admin_bp = Blueprint("admin", __name__)


# ── Access Control Decorators ─────────────────────────────────
def staff_required(f):
    """Allows ADMIN, TELLER, and AUDITOR roles."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not hasattr(current_user, 'staff_id'):
            abort(403)
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    """Allows ADMIN role only."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not hasattr(current_user, 'staff_id'):
            abort(403)
        if not current_user.is_admin():
            flash("This action requires Admin privileges.", "danger")
            return redirect(url_for("admin.dashboard"))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route("/dashboard")
@login_required
@staff_required
def dashboard():
    # Summary stats for the dashboard
    stats = {}

    row = DatabaseManager.execute_query(
        "SELECT COUNT(*), NVL(SUM(balance), 0) FROM accounts WHERE status = 'ACTIVE'",
        fetch="one"
    )
    stats["active_accounts"] = row[0] if row else 0
    stats["total_deposits"]  = float(row[1]) if row else 0

    row2 = DatabaseManager.execute_query(
        "SELECT COUNT(*) FROM customers WHERE is_active = 1", fetch="one"
    )
    stats["total_customers"] = row2[0] if row2 else 0

    row3 = DatabaseManager.execute_query(
        "SELECT COUNT(*) FROM transactions WHERE TRUNC(transaction_date) = TRUNC(SYSDATE)",
        fetch="one"
    )
    stats["todays_transactions"] = row3[0] if row3 else 0

    row4 = DatabaseManager.execute_query(
        "SELECT COUNT(*) FROM audit_logs WHERE action_type = 'FRAUD_ALERT' AND status = 'PENDING'",
        fetch="one"
    )
    stats["pending_fraud"] = row4[0] if row4 else 0

    row5 = DatabaseManager.execute_query(
        "SELECT COUNT(*) FROM loans WHERE status = 'PENDING'", fetch="one"
    )
    stats["pending_loans"] = row5[0] if row5 else 0

    recent_txns = Transaction.get_all_recent(limit=10)
    fraud_alerts = AuditLogger.get_fraud_alerts(pending_only=True)

    return render_template("admin/dashboard.html",
                           stats=stats,
                           recent_txns=recent_txns,
                           fraud_alerts=fraud_alerts)


@admin_bp.route("/customers")
@login_required
@staff_required
def customers():
    all_customers = Customer.get_all()
    return render_template("admin/customers.html", customers=all_customers)


@admin_bp.route("/customer/<int:customer_id>")
@login_required
@staff_required
def customer_detail(customer_id):
    customer = Customer.get_by_id(f"customer_{customer_id}")
    if not customer:
        flash("Customer not found.", "danger")
        return redirect(url_for("admin.customers"))
    accounts = Account.get_by_customer(customer_id)
    return render_template("admin/customer_detail.html",
                           customer=customer, accounts=accounts)


@admin_bp.route("/freeze/<int:account_id>", methods=["POST"])
@login_required
@admin_required
def freeze_account(account_id):
    action = request.form.get("action", "freeze")  # freeze or unfreeze
    new_status = "FROZEN" if action == "freeze" else "ACTIVE"

    try:
        DatabaseManager.execute_dml(
            "UPDATE accounts SET status = :s WHERE account_id = :id",
            {"s": new_status, "id": account_id}
        )
        AuditLogger.log(
            AuditLogger.ACCOUNT_FROZEN if action == "freeze" else "ACCOUNT_UNFROZEN",
            f"Account {account_id} {new_status.lower()} by {current_user.full_name}",
            account_id=account_id, staff_id=current_user.staff_id
        )
        flash(f"Account successfully {new_status.lower()}.", "success")
    except Exception as e:
        flash(f"Action failed: {e}", "danger")

    # Redirect back to the customer detail
    account = Account.get_by_id(account_id)
    if account:
        return redirect(url_for("admin.customer_detail", customer_id=account.customer_id))
    return redirect(url_for("admin.customers"))


@admin_bp.route("/transactions")
@login_required
@staff_required
def all_transactions():
    txns = Transaction.get_all_recent(limit=200)
    return render_template("admin/transactions.html", transactions=txns)


@admin_bp.route("/audit-logs")
@login_required
@staff_required
def audit_logs():
    if not current_user.is_auditor():
        flash("Audit log access requires Auditor or Admin role.", "danger")
        return redirect(url_for("admin.dashboard"))
    logs = AuditLogger.get_recent_logs(limit=200)
    return render_template("admin/audit_logs.html", logs=logs)


@admin_bp.route("/fraud-alerts")
@login_required
@staff_required
def fraud_alerts():
    alerts = AuditLogger.get_fraud_alerts(pending_only=False)
    return render_template("admin/fraud_alerts.html", alerts=alerts)


@admin_bp.route("/resolve-fraud/<int:log_id>", methods=["POST"])
@login_required
@admin_required
def resolve_fraud(log_id):
    AuditLogger.resolve_fraud_alert(log_id, current_user.staff_id)
    flash("Fraud alert resolved.", "success")
    return redirect(url_for("admin.fraud_alerts"))


@admin_bp.route("/staff")
@login_required
@admin_required
def staff_list():
    staff = BankStaff.get_all()
    return render_template("admin/staff.html", staff=staff)


@admin_bp.route("/staff/create", methods=["POST"])
@login_required
@admin_required
def create_staff():
    try:
        BankStaff.register_staff(
            first_name=request.form.get("first_name", "").strip(),
            last_name=request.form.get("last_name", "").strip(),
            email=request.form.get("email", "").strip().lower(),
            role=request.form.get("role", "TELLER"),
            branch_id=int(request.form.get("branch_id", 1)),
            raw_password=request.form.get("password", "")
        )
        AuditLogger.log(AuditLogger.ADMIN_ACTION,
                        f"New staff created by {current_user.full_name}",
                        staff_id=current_user.staff_id)
        flash("Staff member created successfully.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    except Exception as e:
        flash(f"Error: {e}", "danger")

    return redirect(url_for("admin.staff_list"))
