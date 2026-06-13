"""
Viora Bank - Enterprise Banking Application
app.py - Flask Application Entry Point
"""
from flask import Flask, redirect, url_for
from flask_login import LoginManager
from config import Config
from models.database_manager import DatabaseManager
from routes.auth import auth_bp
from routes.customer import customer_bp
from routes.admin import admin_bp
from routes.loans import loans_bp

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    DatabaseManager.initialize(
        user=app.config["DB_USER"],
        password=app.config["DB_PASSWORD"],
        dsn=app.config["DB_DSN"]
    )

    login_manager = LoginManager()
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access your account."
    login_manager.login_message_category = "warning"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        from models.bank_staff import BankStaff
        from models.customer import Customer
        user = BankStaff.get_by_id(user_id)
        if user:
            return user
        return Customer.get_by_id(user_id)

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(customer_bp, url_prefix="/customer")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(loans_bp, url_prefix="/loans")

    @app.route("/")
    def index():
        return redirect(url_for("auth.login"))

    return app

if __name__ == "__main__":
    app = create_app()
    # host="0.0.0.0" makes it accessible over the network
    app.run(debug=True, host="0.0.0.0", port=5000)
