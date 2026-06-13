"""
=============================================================
  routes/customer.py — Customer-Facing Routes
=============================================================
  ROUTES:
    GET  /customer/dashboard           — main customer view
    GET  /customer/accounts            — list all accounts
    POST /customer/accounts/create     — open new account
    GET  /customer/account/<id>        — account detail + transactions
    POST /customer/deposit             — deposit funds
    POST /customer/withdraw            — withdraw funds
    POST /customer/transfer            — transfer to another account
    GET  /customer/transactions/<id>   — full transaction history

  ACCESS CONTROL:
    @login_required — must be logged in
    Each route verifies the account belongs to current_user
    to prevent horizontal privilege escalation (customer A
    should never access customer B's accounts).
=============================================================
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models.account import Account, SavingsAccount, CurrentAccount
from models.transaction import (
    Transaction,
    TransferService,
    InsufficientFundsError,
    InvalidAccountError,
    TransactionError,
)
from models.audit_logger import AuditLogger

customer_bp = Blueprint("customer", __name__)


def _assert_owns_account(account_id: int):
    """
    Security check: verifies current customer owns the given account.
    Returns the Account object if valid, aborts with 403 if not.
    """
    from flask import abort

    account = Account.get_by_id(account_id)
    if not account or account.customer_id != current_user.customer_id:
        abort(403)
    return account


@customer_bp.route("/dashboard")
@login_required
def dashboard():
    accounts = Account.get_by_customer(current_user.customer_id)
    total_balance = sum(a.balance for a in accounts)

    # Recent transactions across all accounts
    recent_txns = []
    for acc in accounts:
        recent_txns += Transaction.get_by_account(acc.account_id, limit=5)
    recent_txns.sort(key=lambda t: t.transaction_date, reverse=True)

    return render_template(
        "customer/dashboard.html",
        accounts=accounts,
        total_balance=total_balance,
        recent_txns=recent_txns[:10],
    )


@customer_bp.route("/accounts")
@login_required
def accounts():
    accts = Account.get_by_customer(current_user.customer_id)
    return render_template("customer/accounts.html", accounts=accts)


@customer_bp.route("/accounts/create", methods=["POST"])
@login_required
def create_account():
    account_type = request.form.get("account_type", "SAV")
    initial = float(request.form.get("initial_deposit", 0) or 0)

    if account_type not in ("SAV", "CUR"):
        flash("Invalid account type.", "danger")
        return redirect(url_for("customer.accounts"))

    try:
        account_id = Account.create_account(
            customer_id=current_user.customer_id,
            account_type=account_type,
            branch_id=1,  # Default to main branch
            initial_deposit=initial,
        )
        AuditLogger.log(
            AuditLogger.ACCOUNT_CREATED,
            f"New {'Savings' if account_type == 'SAV' else 'Current'} account created",
            account_id=account_id,
            customer_id=current_user.customer_id,
        )
        flash("Account created successfully!", "success")
    except Exception as e:
        flash(f"Could not create account: {e}", "danger")

    return redirect(url_for("customer.accounts"))


@customer_bp.route("/account/<int:account_id>")
@login_required
def account_detail(account_id):
    account = _assert_owns_account(account_id)
    txns = Transaction.get_by_account(account_id, limit=30)
    transfers = TransferService.get_transfer_history(account_id, limit=10)
    return render_template(
        "customer/account_detail.html",
        account=account,
        transactions=txns,
        transfers=transfers,
    )


@customer_bp.route("/deposit", methods=["POST"])
@login_required
def deposit():
    account_id = int(request.form.get("account_id"))
    amount = float(request.form.get("amount", 0) or 0)
    description = request.form.get("description", "Deposit").strip() or "Deposit"

    account = _assert_owns_account(account_id)

    try:
        result = account.deposit(amount, description)
        flash(
            f"₦{amount:,.2f} deposited successfully. New balance: ₦{result['new_balance']:,.2f}",
            "success",
        )
    except ValueError as e:
        flash(str(e), "danger")
    except Exception as e:
        flash(f"Deposit failed: {e}", "danger")

    return redirect(url_for("customer.account_detail", account_id=account_id))


@customer_bp.route("/withdraw", methods=["POST"])
@login_required
def withdraw():
    account_id = int(request.form.get("account_id"))
    amount = float(request.form.get("amount", 0) or 0)
    description = request.form.get("description", "Withdrawal").strip() or "Withdrawal"

    account = _assert_owns_account(account_id)

    try:
        result = account.withdraw(amount, description)
        flash(
            f"₦{amount:,.2f} withdrawn. New balance: ₦{result['new_balance']:,.2f}",
            "success",
        )
    except ValueError as e:
        flash(str(e), "danger")
    except Exception as e:
        flash(f"Withdrawal failed: {e}", "danger")

    return redirect(url_for("customer.account_detail", account_id=account_id))


@customer_bp.route("/lookup-account")
@login_required
def lookup_account():
    """
    AJAX endpoint — returns recipient name for a given account number.
    Called by the transfer form as the user types.
    """
    from flask import jsonify
    from models.account import Account
    from models.customer import Customer

    acc_num = request.args.get("account_number", "").strip()
    if not acc_num:
        return jsonify({"found": False})

    account = Account.get_by_account_number(acc_num)
    if not account or not account.is_active():
        return jsonify({"found": False})

    # Get customer name from customer_id on the account
    customer = Customer.get_by_id(f"customer_{account.customer_id}")
    if not customer:
        return jsonify({"found": False})

    return jsonify(
        {
            "found": True,
            "name": customer.full_name,
            "account_type": account.account_type_label(),
        }
    )


@customer_bp.route("/transfer", methods=["GET", "POST"])
@login_required
def transfer():
    accounts = Account.get_by_customer(current_user.customer_id)

    if request.method == "POST":
        from_account_id = int(request.form.get("from_account_id"))
        to_account_number = request.form.get("to_account_number", "").strip()
        amount = float(request.form.get("amount", 0) or 0)
        description = request.form.get("description", "Fund Transfer").strip()

        _assert_owns_account(from_account_id)

        try:
            result = TransferService.transfer(
                from_account_id, to_account_number, amount, description
            )
            msg = f"₦{amount:,.2f} transferred to {to_account_number} (Ref: {result['transfer_id']})."
            if result.get("flagged"):
                msg += " ⚠ This transfer has been flagged for review."
            flash(msg, "success" if not result.get("flagged") else "warning")
            return redirect(url_for("customer.dashboard"))

        except (InsufficientFundsError, InvalidAccountError, TransactionError) as e:
            flash(str(e), "danger")
        except Exception as e:
            flash(f"Transfer failed: {e}", "danger")

    return render_template("customer/transfer.html", accounts=accounts)


@customer_bp.route("/transactions/<int:account_id>")
@login_required
def transaction_history(account_id):
    account = _assert_owns_account(account_id)
    txns = Transaction.get_by_account(account_id, limit=100)
    return render_template(
        "customer/transactions.html", account=account, transactions=txns
    )
