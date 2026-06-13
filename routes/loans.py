"""
=============================================================
  routes/loans.py — Loan Management Routes
=============================================================
  ROUTES:
    GET  /loans/                    — customer loan list
    GET  /loans/apply               — loan application form
    POST /loans/apply               — submit application
    GET  /loans/admin               — admin: all pending loans
    POST /loans/approve/<id>        — admin: approve a loan
    POST /loans/reject/<id>         — admin: reject a loan
=============================================================
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models.loan import Loan, LoanEligibilityError
from models.account import Account
from models.audit_logger import AuditLogger

loans_bp = Blueprint("loans", __name__)


@loans_bp.route("/")
@login_required
def my_loans():
    """Customer view — their own loan history."""
    if not hasattr(current_user, 'customer_id'):
        flash("Access denied.", "danger")
        return redirect(url_for("admin.dashboard"))

    loans = Loan.get_by_customer(current_user.customer_id)
    return render_template("customer/loans.html", loans=loans)


@loans_bp.route("/apply", methods=["GET", "POST"])
@login_required
def apply():
    if not hasattr(current_user, 'customer_id'):
        flash("Access denied.", "danger")
        return redirect(url_for("admin.dashboard"))

    accounts = Account.get_by_customer(current_user.customer_id)

    if request.method == "POST":
        account_id       = int(request.form.get("account_id"))
        loan_type        = request.form.get("loan_type", "PERSONAL")
        principal        = float(request.form.get("principal", 0) or 0)
        duration_months  = int(request.form.get("duration_months", 12) or 12)

        # Verify account belongs to customer
        account = Account.get_by_id(account_id)
        if not account or account.customer_id != current_user.customer_id:
            flash("Invalid account selected.", "danger")
            return redirect(url_for("loans.apply"))

        try:
            loan_id = Loan.apply(
                customer_id=current_user.customer_id,
                account_id=account_id,
                loan_type=loan_type,
                principal=principal,
                duration_months=duration_months
            )
            AuditLogger.log(AuditLogger.LOAN_APPLIED,
                            f"Loan application #{loan_id}: {loan_type} ₦{principal:,.2f}",
                            customer_id=current_user.customer_id,
                            account_id=account_id)
            flash(f"Loan application submitted successfully (Ref #{loan_id}). "
                  "Our team will review it shortly.", "success")
            return redirect(url_for("loans.my_loans"))

        except LoanEligibilityError as e:
            flash(str(e), "warning")
        except Exception as e:
            flash(f"Application failed: {e}", "danger")

    # Pre-calculate example repayments for the form
    examples = {
        loan_type: {
            months: Loan.calculate_monthly_payment(100_000, rate, months)
            for months in [12, 24, 36]
        }
        for loan_type, rate in Loan.RATES.items()
    }

    return render_template("customer/loan_apply.html",
                           accounts=accounts,
                           loan_types=Loan.RATES,
                           max_amounts=Loan.MAX_AMOUNTS,
                           examples=examples)


@loans_bp.route("/admin")
@login_required
def admin_loans():
    if not hasattr(current_user, 'staff_id'):
        flash("Access denied.", "danger")
        return redirect(url_for("customer.dashboard"))

    pending = Loan.get_all_pending()
    return render_template("admin/loans.html", loans=pending)


@loans_bp.route("/approve/<int:loan_id>", methods=["POST"])
@login_required
def approve_loan(loan_id):
    if not hasattr(current_user, 'staff_id') or not current_user.can_approve_loans():
        flash("Access denied.", "danger")
        return redirect(url_for("loans.admin_loans"))

    try:
        Loan.approve(loan_id, current_user.staff_id)
        AuditLogger.log(AuditLogger.LOAN_APPROVED,
                        f"Loan #{loan_id} approved by {current_user.full_name}",
                        staff_id=current_user.staff_id)
        flash(f"Loan #{loan_id} approved and funds disbursed.", "success")
    except Exception as e:
        flash(f"Approval failed: {e}", "danger")

    return redirect(url_for("loans.admin_loans"))


@loans_bp.route("/reject/<int:loan_id>", methods=["POST"])
@login_required
def reject_loan(loan_id):
    if not hasattr(current_user, 'staff_id') or not current_user.can_approve_loans():
        flash("Access denied.", "danger")
        return redirect(url_for("loans.admin_loans"))

    try:
        Loan.reject(loan_id, current_user.staff_id)
        AuditLogger.log(AuditLogger.LOAN_REJECTED,
                        f"Loan #{loan_id} rejected by {current_user.full_name}",
                        staff_id=current_user.staff_id)
        flash(f"Loan #{loan_id} rejected.", "info")
    except Exception as e:
        flash(f"Rejection failed: {e}", "danger")

    return redirect(url_for("loans.admin_loans"))
