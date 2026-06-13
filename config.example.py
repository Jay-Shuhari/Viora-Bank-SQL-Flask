# Configuration Template
# IMPORTANT: Copy this file to config.py and fill in with your actual values
# DO NOT commit config.py to version control (it's in .gitignore for security)

import os

class Config:
    # Flask Secret Key - change this in production!
    # In production, use: os.environ.get("SECRET_KEY")
    SECRET_KEY = os.environ.get("SECRET_KEY", "your-secret-key-here-change-in-production")
    
    # Database Configuration
    # Oracle Database Connection Details
    DB_USER = os.environ.get("DB_USER", "your-db-username")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "your-db-password")
    DB_DSN = os.environ.get("DB_DSN", "localhost:1521/XE")
    
    # Application Settings
    DEBUG = os.environ.get("DEBUG", "False").lower() == "true"
    TESTING = os.environ.get("TESTING", "False").lower() == "true"
    
    # Add other configuration variables as needed:
    # LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
    # SECURE_COOKIES = os.environ.get("SECURE_COOKIES", "True").lower() == "true"
