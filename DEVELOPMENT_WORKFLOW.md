# VIORA BANK — Development Workflow & Implementation Guide

**Last Updated:** June 2026  
**For:** Development Team

---

## QUICK START

### Understanding the Project in 5 Minutes

**Viora Bank** is an enterprise banking web app with:
- 🎯 **3 User Types:** Customers (self-service), Tellers (staff), Admins (management)
- 💳 **Core Features:** Accounts, transfers, transactions, loans, audit logging
- 🔒 **Security Focus:** Role-based access, encrypted passwords, complete audit trail
- 📊 **Database:** Oracle with 8 tables, stored procedures, triggers
- 🏗️ **Architecture:** Flask backend, Jinja2 templates, OOP models

**Current Status:** MVP Complete (Phase 1 ✅) → Ready for Phase 2 (Loans)

---

## DEVELOPMENT METHODOLOGY: SCRUM

### Sprint Structure (2 weeks)

```
Week 1:
  Monday    - Sprint Planning (2 hrs)
  Tue-Fri   - Development (daily 15-min standups)
  
Week 2:
  Tue-Thu   - Development + QA testing
  Friday    - Sprint Review (1 hr demo) + Retrospective (45 min)
```

### Velocity Tracking
- **Target:** 25 story points / sprint
- **1 point:** 1-2 hours work
- **5 points:** 1 day of work
- **8 points:** 1-2 days of work (complex tasks)

### Definition of Done (DoD)
Every completed story must have:
- ✅ Code written (Python/SQL/HTML)
- ✅ Code reviewed (minimum 2 approvals)
- ✅ Unit tests written (>80% code coverage)
- ✅ Integration tests pass
- ✅ No merge conflicts
- ✅ Deployed to staging environment
- ✅ Product owner sign-off

---

## GIT WORKFLOW

### Branch Strategy: Git Flow

```
MAIN (Production)
  ↑
  Merge via Pull Request

DEVELOP (Staging/QA)
  ↑
  Feature branches merge here

FEATURE BRANCHES
  feature/user-authentication
  feature/loan-approval
  feature/fraud-detection
  
BUGFIX BRANCHES
  bugfix/auth-pin-validation
  hotfix/transaction-deadlock
```

### Creating a Feature Branch

```bash
# 1. Start from develop
git checkout develop
git pull origin develop

# 2. Create feature branch
git checkout -b feature/loan-application

# 3. Make commits
git add models/loan.py routes/loans.py
git commit -m "feat(loans): implement loan application form

- Add Loan.apply() factory method
- Create /loans/apply route
- Add eligibility checking
- Audit log loan applications"

# 4. Push to GitHub
git push origin feature/loan-application

# 5. Create Pull Request on GitHub
# - Base: develop
# - Compare: feature/loan-application
# - Description: What changed and why
# - Reviewers: Assign 2+ senior devs
```

### Commit Message Convention

```
type(scope): subject (50 chars max)

body (72 chars width)
- Feature: description
- Fixed: description
- Refactored: description

footer:
Fixes #123
Closes #456
Reviewed-by: @john @jane
```

**Types:** `feat`, `fix`, `refactor`, `docs`, `test`, `chore`

---

## DEVELOPMENT PHASES

### Phase 1: MVP (Sprints 1-6, COMPLETE ✅)

**Completed Features:**
- ✅ Database schema (8 tables)
- ✅ Customer registration & login
- ✅ Account creation (SAV/CUR)
- ✅ Deposits, withdrawals, transfers
- ✅ Transaction history
- ✅ Staff portal
- ✅ Admin dashboard
- ✅ Audit logging

**Current Status:** Ready for production OR Phase 2 launch

---

### Phase 2: Loan Management (Sprints 7-10, NEXT)

#### Sprint 7: Loan Application & Eligibility (3 weeks)

**User Stories:**
```
US-201: As a customer, I can apply for a personal loan
  Acceptance Criteria:
  - Access loan application form
  - Select loan type (PERSONAL/BUSINESS/STUDENT)
  - Enter desired amount
  - See eligibility result
  - Submit application
  Points: 8

US-202: As a system, I check loan eligibility
  - Account must be ACTIVE
  - Amount within type limit (PERSONAL max ₦500k)
  - Duration within limits (1-60 months)
  - Customer not already in default
  Points: 5

US-203: As an admin, I can approve/reject loan applications
  - View pending loans (dashboard card)
  - Click to review details
  - Approve with notes (auto-calculates monthly payment)
  - Reject with reason
  - Loan status changes (ACTIVE or REJECTED)
  Points: 8

US-204: Write tests for loan module
  - Unit tests for Loan.apply()
  - Unit tests for eligibility checking
  - Integration tests for approval flow
  - Mock database calls
  Points: 5
```

**Tasks:**
- [ ] Create LOANS table (already done in schema)
- [ ] Implement `Loan.apply()` factory method
- [ ] Create `/loans/apply` route
- [ ] Create eligibility checker
- [ ] Add loan application template
- [ ] Create admin approval route
- [ ] Write unit tests
- [ ] Deploy to staging
- [ ] UAT sign-off

**Deliverables:**
- Feature branch: `feature/loan-application`
- PR with 2+ reviews
- Deployed to staging
- Test coverage >80%

---

#### Sprint 8: Monthly Loan Deductions (2 weeks)

**User Stories:**
```
US-205: As a system, I deduct monthly loan payments automatically
  - On 1st of each month at 2am UTC
  - For each ACTIVE loan
  - Deduct monthly_payment from linked account
  - Create LNP (Loan Payment) transaction
  - Log to audit_logs
  - Handle insufficient funds (retry next day)
  Points: 8

US-206: As a customer, I can see my loan repayment schedule
  - View loan details page
  - See amortization table (24 rows for 24-month loan)
  - See total interest paid
  - Track paid vs. remaining
  Points: 5

US-207: As an admin, I get notified of failed loan payments
  - Alert in admin dashboard
  - Customer notified (email/SMS)
  - Retry scheduled for next day
  - After 3 fails, mark as DEFAULTED
  Points: 8
```

**Tasks:**
- [ ] Create `sp_deduct_loan_payment` stored procedure
- [ ] Create Oracle scheduled job (DBMS_SCHEDULER)
- [ ] Handle edge cases (insufficient funds, account frozen)
- [ ] Implement retry logic
- [ ] Create customer notification template
- [ ] Add admin alert logic
- [ ] Write integration tests
- [ ] Load test (1M+ monthly deductions)

**Deliverables:**
- Scheduled job running in staging
- Zero missed deductions in 1-week pilot
- Customer notifications sent reliably
- Alert system working

---

### Phase 3: Fraud Detection & Prevention (Sprints 11-14)

**Features to Implement:**
- Real-time fraud scoring
- Alerts on suspicious patterns
- Admin resolution workflow
- Geographic anomaly detection
- Velocity checks (too many transfers)

---

## RUNNING THE APPLICATION

### Setup (First Time)

```bash
# 1. Clone repository
git clone <repo-url>
cd viora-bank

# 2. Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure database
# Edit config.py
DB_PASSWORD = "your_oracle_password"
DB_USER = "system"
DB_DSN = "localhost:1521/XE"

# 5. Run SQL scripts (in SQLplus)
sqlplus system/your_password@localhost:1521/XE
@sql/01_create_tables.sql
@sql/02_indexes.sql
@sql/03_procedures.sql
@sql/04_triggers.sql
@sql/05_seed_data.sql

# 6. Generate password hashes
python generate_hashes.py
# Copy output, paste into SQLplus, COMMIT;

# 7. Start Flask server
python app.py

# 8. Access application
# http://localhost:5000 (local)
# http://YOUR_PC_IP:5000 (network)
```

### Development Workflow (Day-to-Day)

```bash
# 1. Pull latest develop
git checkout develop
git pull origin develop

# 2. Create feature branch
git checkout -b feature/my-feature

# 3. Make changes
# Edit models/account.py, routes/customer.py, etc.

# 4. Test locally
python -m pytest tests/test_account.py -v

# 5. Run Flask in debug mode
# Terminal 1: python app.py
# Terminal 2: Test via browser http://localhost:5000

# 6. Commit when working
git add models/
git commit -m "feat(account): add interest calculation"

# 7. Push for code review
git push origin feature/my-feature

# 8. Create Pull Request on GitHub
# Link to user story, request reviewers
```

---

## TESTING STRATEGY

### Unit Tests (Code Level)

**File:** `tests/test_models.py`

```python
def test_savings_account_interest():
    acc = SavingsAccount(...)
    interest = acc.calculate_interest()
    assert interest == acc.balance * 0.02

def test_insufficient_funds_error():
    acc = SavingsAccount(balance=100)
    with pytest.raises(InsufficientFundsError):
        acc.withdraw(200)
```

**Coverage Target:** >80% of code  
**Run Command:** `python -m pytest tests/ -v --cov=models --cov-report=html`

### Integration Tests (Workflow Level)

**File:** `tests/test_routes.py`

```python
def test_transfer_route():
    # Setup: Create 2 accounts with balances
    from_acc = Account.create_account(customer=cust1, ...)
    to_acc = Account.create_account(customer=cust2, ...)
    
    # Test: POST transfer
    response = client.post('/customer/transfer', data={
        'to_account': to_acc.number,
        'amount': 1000
    })
    
    # Verify: Both accounts updated
    assert from_acc.balance == 9000  # 10000 - 1000
    assert to_acc.balance == 11000   # 10000 + 1000
    assert response.status_code == 302  # Redirect
```

**Coverage Target:** All happy paths + error cases  
**Run Command:** `python -m pytest tests/test_routes.py -v`

### Manual Testing (User Acceptance)

**Checklist for Each Feature:**

```
[ ] Happy path works (normal user flow)
[ ] Error handling (invalid inputs, edge cases)
[ ] Permissions (user can't access others' data)
[ ] Audit logging (action appears in logs)
[ ] Database (data persisted correctly)
[ ] UI (forms display correctly, no JS errors)
[ ] Performance (<500ms response time)
```

---

## CODE REVIEW CHECKLIST

**When reviewing a PR, check:**

1. **Functionality**
   - [ ] Feature works as per user story
   - [ ] No regressions in existing features
   - [ ] Edge cases handled

2. **Code Quality**
   - [ ] Follows Python PEP8 style
   - [ ] No code duplication
   - [ ] Methods are short (<20 lines)
   - [ ] Variable names are clear

3. **Testing**
   - [ ] Unit tests present
   - [ ] Integration tests added
   - [ ] Test coverage >80%
   - [ ] Tests pass locally

4. **Security**
   - [ ] No SQL injection (uses parameterized queries)
   - [ ] Authentication check present (@login_required)
   - [ ] Resource ownership verified
   - [ ] Sensitive data logged properly (no passwords)

5. **Database**
   - [ ] Schema changes reviewed by DBA
   - [ ] Migrations backward compatible
   - [ ] Indexes added for new columns
   - [ ] Constraints enforced

6. **Documentation**
   - [ ] Code comments explain "why" not "what"
   - [ ] Docstrings on classes/functions
   - [ ] README updated if needed

---

## COMMON TASKS

### Adding a New Feature (Loan Approval)

**Step 1: Create Database Objects**
```sql
-- In sql/03_procedures.sql
CREATE OR REPLACE PROCEDURE sp_approve_loan (
    p_loan_id NUMBER,
    p_staff_id NUMBER,
    p_notes VARCHAR2
) IS
BEGIN
    UPDATE loans SET
        status = 'ACTIVE',
        approved_date = SYSDATE,
        approved_by = p_staff_id
    WHERE loan_id = p_loan_id;
    COMMIT;
END sp_approve_loan;
/
```

**Step 2: Add OOP Model**
```python
# In models/loan.py
@classmethod
def approve(cls, loan_id, staff_id, notes):
    DatabaseManager.call_procedure("sp_approve_loan", [loan_id, staff_id, notes])
    AuditLogger.log(f"Loan {loan_id} approved", staff_id=staff_id)
    return cls.get_by_id(loan_id)
```

**Step 3: Create Route**
```python
# In routes/loans.py
@loans_bp.route("/<int:loan_id>/approve", methods=["POST"])
@admin_required
def approve_loan(loan_id):
    loan = Loan.get_by_id(loan_id)
    if not loan:
        abort(404)
    
    Loan.approve(loan_id, current_user.staff_id, request.form.get("notes", ""))
    flash("Loan approved!", "success")
    return redirect(url_for("admin.loans_pending"))
```

**Step 4: Create Template**
```html
<!-- In templates/admin/loan_detail.html -->
{% if loan.status == 'PENDING' %}
<form method="POST" action="/loans/{{ loan.loan_id }}/approve">
    <textarea name="notes" placeholder="Approval notes"></textarea>
    <button type="submit">Approve</button>
</form>
{% endif %}
```

**Step 5: Write Tests**
```python
def test_approve_loan():
    loan = Loan.create(...)
    assert loan.status == "PENDING"
    
    Loan.approve(loan.loan_id, staff_id=5001)
    
    loan = Loan.get_by_id(loan.loan_id)
    assert loan.status == "ACTIVE"
    assert loan.approved_date is not None
```

**Step 6: Deploy**
```bash
git checkout -b feature/loan-approval
git add models/loan.py routes/loans.py templates/admin/
git commit -m "feat(loans): implement admin approval workflow"
git push origin feature/loan-approval
# Create PR, get reviews, merge to develop
```

---

### Fixing a Bug (Account Lock Trigger Issue)

**Step 1: Create Bugfix Branch**
```bash
git checkout -b bugfix/transaction-lock-issue
```

**Step 2: Write Failing Test**
```python
def test_insert_after_lock_trigger():
    # This should NOT fail despite lock trigger
    acc = Account.get_by_id(2001)
    
    # Should succeed (BEFORE INSERT, not BEFORE UPDATE)
    txn_id = Transaction.create(acc.account_id, "DEP", 1000)
    
    assert txn_id is not None
```

**Step 3: Fix the SQL**
```sql
-- Before: Causes conflict
CREATE OR REPLACE TRIGGER trg_transactions_lock
BEFORE UPDATE OR DELETE ON transactions FOR EACH ROW
BEGIN
  RAISE_APPLICATION_ERROR(-20001, 'Transactions are immutable');
END;

-- After: Specify only UPDATE/DELETE
CREATE OR REPLACE TRIGGER trg_transactions_lock
BEFORE UPDATE OR DELETE ON transactions FOR EACH ROW
BEGIN
  RAISE_APPLICATION_ERROR(-20001, 'Transactions are immutable');
END;
-- (Oracle executes BEFORE INSERT first, so no conflict)
```

**Step 4: Run Tests**
```bash
python -m pytest tests/test_transaction.py::test_insert_after_lock_trigger -v
# Should pass now
```

**Step 5: Commit & Deploy**
```bash
git add sql/04_triggers.sql tests/test_transaction.py
git commit -m "fix(transactions): prevent lock trigger from blocking inserts"
git push origin bugfix/transaction-lock-issue
```

---

## PERFORMANCE OPTIMIZATION

### Identifying Slow Queries

**Enable Query Logging:**
```python
# In models/database_manager.py
import time

def execute_query(self, sql, params, fetch="all"):
    start = time.time()
    result = self.connection.execute(sql, params).fetchall()
    elapsed = time.time() - start
    
    if elapsed > 0.5:  # Log if >500ms
        print(f"SLOW QUERY ({elapsed:.2f}s): {sql}")
    
    return result
```

### Adding Indexes

**Before:** Finding accounts by customer_id = 100ms (table scan)

```sql
-- Solution: Add index
CREATE INDEX idx_accounts_customer_id ON accounts(customer_id);

-- After: Finding accounts by customer_id = 1ms (index lookup)
```

**Indexing Strategy:**
- Add index on all FK (customer_id, staff_id, branch_id)
- Add index on frequent WHERE clauses (email, account_number)
- Add index on date ranges (transaction_date)

### Query Optimization

**Before (N+1 Problem):**
```python
customers = Customer.get_all()  # 1 query
for cust in customers:
    accounts = Account.get_by_customer(cust.id)  # N queries!
    # Total: 1 + N queries
```

**After (Single Query):**
```python
# Join in single query
customers_with_accounts = DatabaseManager.execute_query("""
    SELECT c.*, a.* FROM customers c
    LEFT JOIN accounts a ON c.customer_id = a.customer_id
""")
# Total: 1 query
```

---

## DEPLOYMENT STEPS

### Staging Deployment (QA Testing)

```bash
# 1. Code review & merge to develop
git checkout develop
git pull origin develop

# 2. Run all tests
python -m pytest tests/ -v --cov=models

# 3. Deploy database changes
sqlplus system/password@staging_db < sql/03_procedures.sql
sqlplus system/password@staging_db < sql/04_triggers.sql

# 4. Restart Flask server
sudo systemctl restart viora-bank-staging

# 5. Run smoke tests
curl http://staging.viora-bank.com/auth/login
# Should return 200 OK

# 6. QA team tests (2-3 days)
# - Manual testing per checklist
# - Bug reports filed
# - Fixes applied
```

### Production Deployment

```bash
# 1. Tag release
git tag -a v1.1.0 -m "Release 1.1.0: Loan Management"

# 2. Create release notes
# - Features added
# - Bugs fixed
# - Database migrations
# - Rollback plan

# 3. Backup production database
# - Full export to file
# - Verify backup integrity

# 4. Apply database changes
sqlplus system/password@prod_db < sql/03_procedures.sql

# 5. Deploy application
# - Blue-green deployment (zero downtime)
# - Route traffic to new server

# 6. Monitor for issues
# - Check error logs
# - Monitor response times
# - Watch for failed transactions

# 7. Rollback if needed
# - Switch traffic back to old server
# - Restore database from backup
# - Post-mortem on issue
```

---

## TROUBLESHOOTING GUIDE

### Issue: "ORA-01745: Invalid Bind Variable Name"

**Cause:** Werkzeug hash contains colons; oracledb parser misread as bind variables  
**Solution:**
1. Upgrade oracledb: `uv add oracledb --upgrade`
2. OR rename bind variable from `:pin_hash` to `:hashed_pin` (more unique)

### Issue: Account Not Found After Creation

**Cause:** Account number generation race condition (NEXTVAL/CURRVAL sequencing)  
**Workaround:**
```sql
-- Call NEXTVAL once to initialize
SELECT accounts_seq.NEXTVAL FROM dual;
-- Then create account
```
**Permanent Fix:** Update trigger to call NEXTVAL directly

### Issue: Transfer Hangs (Deadlock)

**Cause:** Two concurrent transfers from same account → row lock wait  
**Solution:** Increase lock timeout
```sql
ALTER SESSION SET ddl_lock_timeout = 10;
```

### Issue: Slow Dashboard Loading

**Cause:** No index on transactions.account_id  
**Solution:**
```sql
CREATE INDEX idx_transactions_account_id ON transactions(account_id);
```

---

## NEXT STEPS

1. **Complete Production Setup**
   - [ ] SSL certificate (HTTPS)
   - [ ] Database backup automation
   - [ ] Error monitoring (Sentry)
   - [ ] Performance monitoring (Prometheus)

2. **Phase 2 Development**
   - [ ] Sprint 7: Loan application & eligibility
   - [ ] Sprint 8: Monthly deductions
   - [ ] Sprint 9: Loan repayment tracking

3. **Quality Improvements**
   - [ ] Increase test coverage to >85%
   - [ ] Add API documentation (Swagger)
   - [ ] Performance load testing
   - [ ] Security penetration testing

4. **Advanced Features**
   - [ ] Mobile app (React Native)
   - [ ] SMS/Email notifications
   - [ ] Fraud detection (ML)
   - [ ] API endpoints

---

**Happy Coding! 🚀**

For questions, refer to:
- PRD.md — Product requirements & features
- CODEBASE_ANALYSIS.md — File-by-file details
- sql/ directory — Database schema & procedures

