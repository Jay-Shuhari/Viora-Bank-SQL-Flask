"""
=============================================================
  routes/auth.py — Authentication Blueprint
=============================================================
  ROUTES:
    GET  /auth/login           — login page
    POST /auth/login           — process login
    GET  /auth/register        — customer registration page
    POST /auth/register        — process registration
    GET  /auth/logout          — log out and clear session

  LOGIC:
    - Checks if email belongs to staff OR customer
    - Staff are redirected to /admin/dashboard
    - Customers are redirected to /customer/dashboard
    - Failed logins are logged to audit_logs (triggers brute-force detection)

  OOP:
    - Uses Customer.get_by_email() and BankStaff.get_by_email()
    - verify_pin() / verify_password() are encapsulated in each class
=============================================================
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from models.customer import Customer
from models.bank_staff import BankStaff
from models.audit_logger import AuditLogger

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return _redirect_by_role(current_user)

    if request.method == "POST":
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()
        ip       = request.remote_addr

        # Try staff login first
        staff = BankStaff.get_by_email(email)
        if staff and staff.verify_password(password):
            login_user(staff, remember=False)
            AuditLogger.log(AuditLogger.LOGIN,
                            f"Staff login: {staff.full_name} ({staff.role})",
                            staff_id=staff.staff_id, ip_address=ip)
            flash(f"Welcome back, {staff.full_name}!", "success")
            return redirect(url_for("admin.dashboard"))

        # Try customer login (PIN)
        customer = Customer.get_by_email(email)
        if customer and customer.verify_pin(password):
            login_user(customer, remember=False)
            AuditLogger.log(AuditLogger.LOGIN,
                            f"Customer login: {customer.full_name}",
                            customer_id=customer.customer_id, ip_address=ip)
            flash(f"Welcome, {customer.first_name}!", "success")
            return redirect(url_for("customer.dashboard"))

        # Failed login
        AuditLogger.log(AuditLogger.FAILED_LOGIN,
                        f"Failed login attempt for email: {email}",
                        customer_id=customer.customer_id if customer else None,
                        status="FAILED", ip_address=ip)
        flash("Invalid email or password. Please try again.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name  = request.form.get("last_name", "").strip()
        email      = request.form.get("email", "").strip().lower()
        phone      = request.form.get("phone", "").strip()
        address    = request.form.get("address", "").strip()
        dob        = request.form.get("date_of_birth", "").strip()
        pin        = request.form.get("pin", "").strip()
        pin_confirm = request.form.get("pin_confirm", "").strip()

        # Validation
        if not all([first_name, last_name, email, phone, address, dob, pin]):
            flash("All fields are required.", "danger")
            return render_template("auth/register.html")

        if pin != pin_confirm:
            flash("PINs do not match.", "danger")
            return render_template("auth/register.html")

        if len(pin) < 4:
            flash("PIN must be at least 4 digits.", "danger")
            return render_template("auth/register.html")

        try:
            customer_id = Customer.register(
                first_name, last_name, email, phone, address, dob, pin
            )
            AuditLogger.log(AuditLogger.ACCOUNT_CREATED,
                            f"New customer registered: {first_name} {last_name}",
                            customer_id=customer_id, ip_address=request.remote_addr)
            flash("Registration successful! You can now log in.", "success")
            return redirect(url_for("auth.login"))

        except ValueError as e:
            flash(str(e), "danger")
        except Exception as e:
            flash("Registration failed. Please try again.", "danger")

    return render_template("auth/register.html")


@auth_bp.route("/logout")
@login_required
def logout():
    name = current_user.full_name if hasattr(current_user, 'full_name') else "User"
    AuditLogger.log(AuditLogger.LOGOUT, f"Logout: {name}")
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


def _redirect_by_role(user):
    """Helper: send user to the right dashboard based on their role."""
    if hasattr(user, 'role') and user.role in {"ADMIN", "TELLER", "AUDITOR"}:
        return redirect(url_for("admin.dashboard"))
    return redirect(url_for("customer.dashboard"))
