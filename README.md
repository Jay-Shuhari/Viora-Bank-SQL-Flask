# Viora Bank — Enterprise Banking Application

## STEP-BY-STEP SETUP

### 1. Edit config.py
Open config.py and change:
    DB_PASSWORD = "yourpassword"
to your actual Oracle XE password (yours is: Hxyn#y123)

### 2. Install dependencies
    pip install flask flask-login werkzeug oracledb
    (or: uv add flask flask-login werkzeug oracledb)

### 3. Run SQL files in SQLplus (IN THIS ORDER)
Connect:
    sqlplus system/Hxyn#y123@localhost:1521/XE

Then run each file:
    @"C:\Users\Jaydz\Downloads\viora-bank-v2\viora-bank\sql\01_create_tables.sql"
    @"C:\Users\Jaydz\Downloads\viora-bank-v2\viora-bank\sql\02_indexes.sql"
    @"C:\Users\Jaydz\Downloads\viora-bank-v2\viora-bank\sql\03_procedures.sql"
    @"C:\Users\Jaydz\Downloads\viora-bank-v2\viora-bank\sql\04_triggers.sql"
    @"C:\Users\Jaydz\Downloads\viora-bank-v2\viora-bank\sql\05_seed_data.sql"

### 4. Generate password hashes (IMPORTANT — do this before logging in)
Open a PowerShell window:
    cd "C:\Users\Jaydz\Downloads\viora-bank-v2\viora-bank"
    uv run python generate_hashes.py

This prints UPDATE statements. Copy them and paste into SQLplus, then run COMMIT;

### 5. Run the app
    python app.py
    (or: uv run python app.py)

Visit: http://localhost:5000
Network access: http://YOUR-PC-IP:5000

### Default logins (after step 4)
Admin:    admin@viorabank.com  / Admin@1234
Teller:   teller@viorabank.com / Teller@1234
Customer: john.doe@email.com  / PIN: 1234

---

## WHAT IS LEFT (for your agent to complete)

1. TRANSACTIONS TABLE — The trigger trg_transactions_lock in 04_triggers.sql 
   prevents UPDATE/DELETE but there is a conflict with trg_transactions_id 
   (which fires BEFORE INSERT). The lock trigger fires BEFORE UPDATE OR DELETE 
   so inserts still work. Verify this is not blocking inserts.

2. ACCOUNT NUMBER GENERATION — The trg_accounts_id trigger uses accounts_seq.CURRVAL 
   which only works if NEXTVAL was called first in the same session. 
   Fix: change to SELECT accounts_seq.NEXTVAL INTO :NEW.account_number inside the trigger
   using a separate variable, or just use a combined trigger.

3. NETWORK ACCESS — app.py already has host="0.0.0.0". To access from other devices:
   - Find your PC IP: run `ipconfig` in PowerShell, look for IPv4 Address
   - Other devices on same WiFi open: http://YOUR-IP:5000
   - For internet access, set up port forwarding on your router (port 5000)

4. MISSING FEATURES your agent should add:
   - Transaction history page (routes/customer.py has the route, template exists)
   - Balance inquiry via account number lookup (search bar in admin)
   - Loan repayment tracking (monthly payment deductions)
   - ATM simulation page (bonus)
   - SMS/email notifications (use smtplib for email)
   - API endpoint (/api/balance, /api/transfer) for mobile integration

5. DOCUMENTATION REPORT — needs:
   - ER Diagram (draw using draw.io or Lucidchart based on the 8 tables)
   - Normalization explanation (1NF/2NF/3NF) — described in SQL comments
   - OOP concepts mapping to each class
   - Query optimization explanation (indexes section)
