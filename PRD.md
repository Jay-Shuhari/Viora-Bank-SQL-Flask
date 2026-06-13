# VIORA BANK — Product Requirements Document (PRD)

**Document Version:** 1.0  
**Date:** June 2026  
**Status:** Active Development  
**Project Type:** Enterprise Banking System  
**Technology Stack:** Python 3 | Flask | Oracle Database | Flask-Login  

---

## TABLE OF CONTENTS

1. [Executive Summary](#executive-summary)
2. [Project Overview](#project-overview)
3. [Core Features & Modules](#core-features--modules)
4. [Database Schema](#database-schema)
5. [Development Methodology](#development-methodology)
6. [File Structure & Purpose](#file-structure--purpose)
7. [Technical Architecture](#technical-architecture)
8. [Development Roadmap](#development-roadmap)
9. [Known Issues & TODOs](#known-issues--todos)

---

## EXECUTIVE SUMMARY

**Viora Bank** is an enterprise-grade banking application designed to manage customer accounts, transactions, loans, and staff operations. The system provides a secure, role-based interface for customers, tellers, admins, and auditors to perform financial operations with comprehensive audit logging and fraud detection capabilities.

### Key Goals
- ✅ **Secure Authentication**: Role-based access control (RBAC) for 3+ user types
- ✅ **Account Management**: Multi-account support per customer with savings/current variants
- ✅ **Fund Transfers**: ACID-compliant inter-account transfers with audit trail
- ✅ **Loan Management**: End-to-end loan application, approval, and repayment tracking
- ✅ **Compliance**: Complete audit logging and fraud detection framework
- ✅ **Scalability**: Oracle Database backend with indexing and stored procedures

---

## PROJECT OVERVIEW

### Problem Statement
Traditional banking systems lack integrated, secure platforms for managing diverse customer needs (accounts, transfers, loans) with real-time compliance tracking. Viora Bank solves this by providing:
- Centralized customer account management
- Secure transaction processing with ACID guarantees
- Fraud detection and audit logging
- Multi-role staff management for internal operations

### Solution Overview
A web-based banking portal with:
1. **Customer Portal** — Account management, transfers, loan applications
2. **Staff Portal** — Customer service, account management, fraud alerts
3. **Admin Panel** — Compliance, staff management, system-wide audit logs
4. **Audit Trail** — All actions logged with IP, timestamp, and outcome

### Success Metrics
- Zero unaccounted transactions (ACID compliance)
- <100ms response time for 80% of transactions
- 99.9% uptime on database
- 100% audit coverage (all actions logged)
- Fraudulent transfer detection within 2 hours

---

## CORE FEATURES & MODULES

### Module 1: Authentication & Authorization

**Purpose:** Secure login, role-based access control, session management

**User Roles:**
| Role | Access Level | Responsibilities |
|------|---|---|
| **Customer** | Low (Self-service) | View own accounts, transfer funds, apply for loans |
| **Teller** | Medium (Operations) | Process transactions, assist customers, view customer details |
| **Admin** | High (Management) | Manage staff, freeze accounts, resolve fraud alerts |
| **Auditor** | Read-only | View all audit logs, compliance reports |

**Features:**
- Email + PIN (customers) / Email + Password (staff) authentication
- Session-based authentication via Flask-Login
- Failed login attempt tracking (audit log)
- Brute-force detection capability

**Files Involved:**
- `routes/auth.py` — Login/Register routes
- `models/bank_staff.py` — Staff user class
- `models/customer.py` — Customer user class

---

### Module 2: Account Management

**Purpose:** Create and manage customer bank accounts with multiple variants

**Account Types:**
| Type | Code | Features | Rules |
|------|------|----------|-------|
| **Savings** | SAV | Interest accrual | No overdraft allowed |
| **Current** | CUR | Overdraft facility | Overdraft limit up to ₦50k |

**Features:**
- Create new accounts (savings/current)
- View account details (number, balance, status)
- Account status management (ACTIVE, FROZEN, CLOSED)
- Balance inquiry across all accounts
- Account hierarchy (1 customer → many accounts)

**Core Workflows:**
```
[Create Account] → [Assign Account Number] → [Set Initial Balance] → [ACTIVE Status]
                           ↓
                    Random 10-digit number
                    (e.g., 3847291056)
```

**Files Involved:**
- `models/account.py` — Abstract Account base class, SavingsAccount, CurrentAccount
- `routes/customer.py` — Account creation/listing routes
- SQL: `01_create_tables.sql` (ACCOUNTS table)

---

### Module 3: Transactions & Fund Transfers

**Purpose:** Record and manage all financial movements with complete audit trail

**Transaction Types:**
| Code | Type | Description |
|------|------|---|
| DEP | Deposit | Customer deposits cash |
| WDR | Withdrawal | Customer withdraws cash |
| TRF | Transfer | Inter-account fund movement |
| INT | Interest | Automatic interest credit |
| LNP | Loan Payment | Automatic loan repayment deduction |

**Features:**
- Immutable transaction records (append-only, no edits)
- ACID-compliant transfers (both-or-nothing principle)
- Transfer status tracking (PENDING, COMPLETED, FAILED, REVERSED)
- Overdraft prevention for savings accounts
- Balance reconciliation after each transaction

**Core Workflows:**

**Deposit Workflow:**
```
[Customer Submits Deposit]
       ↓
[Verify Account Status = ACTIVE]
       ↓
[Call SP_DEPOSIT Stored Procedure]
       ├─ Debit source account
       ├─ Credit target account
       ├─ Create transaction records
       └─ Commit transaction
       ↓
[Return New Balance]
```

**Transfer Workflow (ACID Guarantee):**
```
[Customer Initiates Transfer]
       ↓
[Validate: From Account ≠ To Account]
[Validate: From Account Status = ACTIVE]
[Validate: Balance ≥ Amount]
       ↓
[Lock Both Rows at Database Level]
       ↓
[Debit From Account] → [Fail? ROLLBACK]
       ↓
[Credit To Account] → [Fail? ROLLBACK]
       ↓
[Create TRF Transactions] → [Fail? ROLLBACK]
       ↓
[COMMIT or ROLLBACK atomically]
       ↓
[Unlock Rows] → [Return Status]
```

**Files Involved:**
- `models/transaction.py` — Transaction class, TransferService
- `routes/customer.py` — Transfer/Deposit/Withdrawal routes
- SQL: `03_procedures.sql` (sp_deposit, sp_withdraw, sp_transfer)
- SQL: `04_triggers.sql` (trg_transactions_lock for immutability)

---

### Module 4: Loan Management

**Purpose:** End-to-end loan lifecycle management (application → approval → repayment)

**Loan Types:**
| Type | Max Amount | Max Duration | Interest Rate | Use Case |
|------|---|---|---|---|
| PERSONAL | ₦500k | 24 months | 18% p.a. | Personal expenses |
| BUSINESS | ₦5M | 60 months | 15% p.a. | Business expansion |
| STUDENT | ₦200k | 36 months | 10% p.a. | Education funding |

**Loan Statuses:**
```
PENDING → [Admin Reviews] → APPROVED/REJECTED
                ↓
            ACTIVE → [Monthly Deductions] → COMPLETED / DEFAULTED
```

**Features:**
- Loan eligibility checking (credit limit, account status)
- Admin approval workflow
- Automatic monthly payment deductions
- Interest calculation (flat + compound)
- Default tracking

**Calculation Formula:**
```
Monthly Payment = Principal × [r(1+r)ⁿ] / [(1+r)ⁿ - 1]
where:
  r = monthly interest rate (annual / 12)
  n = number of months
```

**Files Involved:**
- `models/loan.py` — Loan class with eligibility checking
- `routes/loans.py` — Loan application/approval routes
- SQL: `01_create_tables.sql` (LOANS table)

---

### Module 5: Audit Logging & Compliance

**Purpose:** Record ALL system actions for compliance, fraud detection, and forensics

**Audit Event Types:**
| Event | Triggers | Data Captured |
|-------|----------|---|
| LOGIN | User logs in | User ID, IP, timestamp, success/fail |
| FAILED_LOGIN | Invalid credentials | Email attempted, IP, count |
| ACCOUNT_CREATED | New account opened | Account ID, Customer, Branch |
| DEPOSIT | Funds deposited | Amount, Account, Staff/Customer |
| WITHDRAWAL | Funds withdrawn | Amount, Account, Balance after |
| TRANSFER | Inter-account move | From, To, Amount, Reference |
| FRAUD_ALERT | Suspicious pattern detected | Type, Account, Details |
| ACCOUNT_FROZEN | Account locked by admin | Account ID, Admin ID, Reason |

**Fraud Detection Rules:**
- Multiple failed logins (>5 in 10 min)
- Transfer >₦500k to new recipient
- Multiple transfers in <5 minutes
- Withdrawal during unusual hours
- Large balance change

**Files Involved:**
- `models/audit_logger.py` — AuditLogger class
- `routes/admin.py` — Audit log viewer route
- SQL: `01_create_tables.sql` (AUDIT_LOGS table)

---

## DATABASE SCHEMA

### Schema Design Principles

**Normalization Level:** 3rd Normal Form (3NF)
- ✅ All entities in 1NF (atomic values)
- ✅ All attributes dependent on primary key only (2NF)
- ✅ No transitive dependencies (3NF)

**Data Integrity:**
- Foreign key constraints for referential integrity
- Check constraints for domain validation
- Unique constraints to prevent duplicates
- Triggers for automatic audit trails

---

### Entity-Relationship Diagram (ERD)

```
┌──────────────┐         ┌──────────────┐
│  BRANCHES    │         │  CUSTOMERS   │
├──────────────┤         ├──────────────┤
│ branch_id(PK)           │customer_id(PK)
│ branch_name             │first_name
│ branch_code(UQ)         │last_name
│ address                 │email(UQ)
│ city                    │phone
│ state                   │address
│ phone                   │date_of_birth
│ manager_name            │pin_hash
│ created_at              │is_active
└──────────────┘         │created_at
                         └──────────────┘
      ▲                         ▲
      │                         │
      │ (1:N)              (1:N)│
      │                         │
┌─────┴─────┐         ┌────────┴──────┐
│ BANKSTAFF │         │    ACCOUNTS   │
├───────────┤         ├───────────────┤
│staff_id   │         │account_id(PK) │
│first_name │         │customer_id(FK)│
│last_name  │         │account_number │
│email(UQ)  │         │account_type   │
│role(CHK)  │         │balance        │
│branch_id  │         │status         │
│password   │         │branch_id(FK)  │
│is_active  │         │created_at     │
│created_at │         └───────────────┘
└───────────┘                ▲
                             │ (1:N)
          ┌──────────────────┼──────────────────┐
          │                  │                  │
      ┌───┴──────┐    ┌──────┴────────┐   ┌────┴──────────┐
      │TRANSACTIONS│   │TRANSFERS      │   │   LOANS      │
      ├──────────┤    ├───────────────┤   ├──────────────┤
      │txn_id(PK)│    │transfer_id(PK)│   │loan_id(PK)   │
      │account_id│    │from_account(FK)   │customer_id(FK)
      │type      │    │to_account(FK) │   │account_id(FK)│
      │amount    │    │amount         │   │loan_type     │
      │bal_after │    │status         │   │principal     │
      │desc      │    │transfer_date  │   │rate          │
      │txn_date  │    │ref_number     │   │months        │
      └──────────┘    │created_at     │   │monthly_pay   │
                      └───────────────┘   │status        │
                                          │approved_by(FK)
                                          │applied_date  │
                                          │approved_date │
                                          └──────────────┘
                                          
┌────────────────┐
│  AUDIT_LOGS    │
├────────────────┤
│log_id(PK)      │
│action_type     │
│description     │
│account_id(FK)  │
│staff_id(FK)    │
│customer_id(FK) │
│status          │
│ip_address      │
│log_date        │
└────────────────┘
```

---

### Table Definitions

#### 1. BRANCHES (Organizational Units)

```sql
CREATE TABLE branches (
    branch_id    NUMBER(6)      PRIMARY KEY,  -- Auto-increment via trigger
    branch_name  VARCHAR2(100)  NOT NULL,
    branch_code  VARCHAR2(10)   NOT NULL UNIQUE,
    address      VARCHAR2(255)  NOT NULL,
    city         VARCHAR2(100)  NOT NULL,
    state        VARCHAR2(100)  NOT NULL,
    phone        VARCHAR2(20),
    manager_name VARCHAR2(100),
    created_at   DATE           DEFAULT SYSDATE NOT NULL
);
```

**Purpose:** Organizational structure; enables multi-branch operations  
**Key Constraints:** Unique branch code for routing  
**Example Data:**
| branch_id | branch_code | branch_name | city |
|---|---|---|---|
| 1 | LAG001 | Lagos Main Branch | Lagos |
| 2 | ABU002 | Abuja Branch | Abuja |

---

#### 2. CUSTOMERS (End Users)

```sql
CREATE TABLE customers (
    customer_id   NUMBER(10)     PRIMARY KEY,  -- Auto-increment
    first_name    VARCHAR2(100)  NOT NULL,
    last_name     VARCHAR2(100)  NOT NULL,
    email         VARCHAR2(150)  NOT NULL UNIQUE,
    phone         VARCHAR2(20)   NOT NULL,
    address       VARCHAR2(255)  NOT NULL,
    date_of_birth DATE           NOT NULL,
    pin_hash      VARCHAR2(255)  NOT NULL,     -- PBKDF2 salted hash
    is_active     NUMBER(1)      DEFAULT 1 NOT NULL CHECK (is_active IN (0,1)),
    created_at    DATE           DEFAULT SYSDATE NOT NULL
);
```

**Purpose:** Customer identity and authentication  
**Key Constraints:** Email unique; active flag for soft delete  
**Security Note:** PIN hashed using Werkzeug's PBKDF2-SHA256 (salted)  
**Example Data:**
| customer_id | email | first_name | phone | is_active |
|---|---|---|---|---|
| 1001 | john.doe@email.com | John | +234801234567 | 1 |

---

#### 3. BANKSTAFF (Internal Users)

```sql
CREATE TABLE bankstaff (
    staff_id      NUMBER(8)      PRIMARY KEY,  -- Auto-increment
    first_name    VARCHAR2(100)  NOT NULL,
    last_name     VARCHAR2(100)  NOT NULL,
    email         VARCHAR2(150)  NOT NULL UNIQUE,
    role          VARCHAR2(20)   NOT NULL CHECK (role IN ('ADMIN','TELLER','AUDITOR')),
    branch_id     NUMBER(6)      NOT NULL REFERENCES branches(branch_id),
    password_hash VARCHAR2(255)  NOT NULL,     -- PBKDF2 salted hash
    is_active     NUMBER(1)      DEFAULT 1 NOT NULL CHECK (is_active IN (0,1)),
    created_at    DATE           DEFAULT SYSDATE NOT NULL
);
```

**Purpose:** Staff identity and role-based access control  
**Key Constraints:** Email unique; role restricted to 3 options  
**Roles:**
- **ADMIN**: Full system access, staff management, fraud resolution
- **TELLER**: Customer service operations, transaction processing
- **AUDITOR**: Read-only audit log access

**Example Data:**
| staff_id | email | role | branch_id | is_active |
|---|---|---|---|---|
| 5001 | admin@viorabank.com | ADMIN | 1 | 1 |
| 5002 | teller@viorabank.com | TELLER | 1 | 1 |

---

#### 4. ACCOUNTS (Customer Bank Accounts)

```sql
CREATE TABLE accounts (
    account_id     NUMBER(10)    PRIMARY KEY,  -- Auto-increment
    customer_id    NUMBER(10)    NOT NULL REFERENCES customers(customer_id),
    account_number VARCHAR2(20)  NOT NULL UNIQUE,  -- Random 10-digit
    account_type   VARCHAR2(5)   NOT NULL CHECK (account_type IN ('SAV','CUR')),
    balance        NUMBER(15,2)  DEFAULT 0 NOT NULL CHECK (balance >= -50000),
    status         VARCHAR2(10)  DEFAULT 'ACTIVE' NOT NULL 
                   CHECK (status IN ('ACTIVE','FROZEN','CLOSED')),
    branch_id      NUMBER(6)     NOT NULL REFERENCES branches(branch_id),
    created_at     DATE          DEFAULT SYSDATE NOT NULL
);
```

**Purpose:** Customer accounts with multi-account support  
**Key Constraints:**
- Unique account_number for external references
- Balance constraint: can go negative only up to -₦50k (overdraft limit for CUR)
- Status: ACTIVE (operational), FROZEN (admin action), CLOSED (customer or admin)

**Example Data:**
| account_id | account_number | account_type | balance | status |
|---|---|---|---|---|
| 2001 | 3847291056 | SAV | 150000.00 | ACTIVE |
| 2002 | 9284756123 | CUR | 50000.00 | ACTIVE |

---

#### 5. TRANSACTIONS (Immutable Transaction Log)

```sql
CREATE TABLE transactions (
    transaction_id   NUMBER(12)    PRIMARY KEY,  -- Auto-increment
    account_id       NUMBER(10)    NOT NULL REFERENCES accounts(account_id),
    transaction_type VARCHAR2(5)   NOT NULL 
                     CHECK (transaction_type IN ('DEP','WDR','TRF','INT','LNP')),
    amount           NUMBER(15,2)  NOT NULL CHECK (amount > 0),
    balance_after    NUMBER(15,2)  NOT NULL,     -- Snapshot for audit
    description      VARCHAR2(500),              -- Optional memo
    transaction_date DATE          DEFAULT SYSDATE NOT NULL
);
-- NOTE: NO UPDATE/DELETE triggers — transactions are append-only
```

**Purpose:** Complete audit trail of all financial movements  
**Key Design Principle:** IMMUTABLE — no updates/deletes allowed (append-only)  
**Transaction Types:**
- **DEP**: Deposit (ATM/Counter)
- **WDR**: Withdrawal (ATM/Counter)
- **TRF**: Transfer (inter-account)
- **INT**: Interest (automatic accrual)
- **LNP**: Loan Payment (automatic deduction)

**Example Data:**
| transaction_id | account_id | type | amount | balance_after |
|---|---|---|---|---|
| 100001 | 2001 | DEP | 50000.00 | 150000.00 |
| 100002 | 2001 | WDR | 25000.00 | 125000.00 |

---

#### 6. TRANSFERS (Inter-Account Movements)

```sql
CREATE TABLE transfers (
    transfer_id      NUMBER(12)    PRIMARY KEY,  -- Auto-increment
    from_account_id  NUMBER(10)    NOT NULL REFERENCES accounts(account_id),
    to_account_id    NUMBER(10)    NOT NULL REFERENCES accounts(account_id),
    amount           NUMBER(15,2)  NOT NULL CHECK (amount > 0),
    description      VARCHAR2(500),              -- Purpose of transfer
    status           VARCHAR2(15)  DEFAULT 'COMPLETED' NOT NULL
                     CHECK (status IN ('PENDING','COMPLETED','FAILED','REVERSED')),
    transfer_date    DATE          DEFAULT SYSDATE NOT NULL,
    reference_number VARCHAR2(30)  UNIQUE                -- Idempotency key
);
-- Constraint: from_account_id <> to_account_id (cannot transfer to self)
```

**Purpose:** Track fund transfers with reference numbers for idempotency  
**Key Design:**
- Reference number enables retry-safe transfers (at-most-once delivery)
- Status tracks lifecycle: PENDING → COMPLETED, FAILED, or REVERSED
- Separate from TRANSACTIONS table (TRANSFERS track the movement intent, TRANSACTIONS are the ledger)

**Example Data:**
| transfer_id | from_account | to_account | amount | status | ref_number |
|---|---|---|---|---|---|
| 3001 | 2001 | 2002 | 100000.00 | COMPLETED | TRF-2026-06-001 |

---

#### 7. LOANS (Loan Applications & Tracking)

```sql
CREATE TABLE loans (
    loan_id         NUMBER(10)    PRIMARY KEY,  -- Auto-increment
    customer_id     NUMBER(10)    NOT NULL REFERENCES customers(customer_id),
    account_id      NUMBER(10)    NOT NULL REFERENCES accounts(account_id),
    loan_type       VARCHAR2(15)  NOT NULL 
                    CHECK (loan_type IN ('PERSONAL','BUSINESS','STUDENT')),
    principal       NUMBER(15,2)  NOT NULL CHECK (principal > 0),
    interest_rate   NUMBER(5,4)   NOT NULL,     -- e.g., 0.18 = 18%
    duration_months NUMBER(4)     NOT NULL CHECK (duration_months BETWEEN 1 AND 60),
    monthly_payment NUMBER(15,2)  NOT NULL,     -- Calculated at application
    status          VARCHAR2(15)  DEFAULT 'PENDING' NOT NULL
                    CHECK (status IN ('PENDING','ACTIVE','REJECTED','COMPLETED','DEFAULTED')),
    applied_date    DATE          DEFAULT SYSDATE NOT NULL,
    approved_date   DATE,                       -- NULL until approved
    approved_by     NUMBER(8)     REFERENCES bankstaff(staff_id)  -- Admin who approved
);
```

**Purpose:** Loan lifecycle management from application to repayment  
**Key Design:**
- Loan type determines max amount and interest rate
- Monthly payment calculated using standard amortization formula
- Status tracks workflow: PENDING → APPROVED/REJECTED → ACTIVE → COMPLETED/DEFAULTED
- approved_by and approved_date are NULL until admin approval

**Loan Type Policies:**
| Type | Max Amount | Max Duration | Rate |
|---|---|---|---|
| PERSONAL | ₦500k | 24 mo | 18% |
| BUSINESS | ₦5M | 60 mo | 15% |
| STUDENT | ₦200k | 36 mo | 10% |

**Example Data:**
| loan_id | customer_id | principal | interest_rate | status | monthly_payment |
|---|---|---|---|---|---|
| 4001 | 1001 | 200000.00 | 0.18 | ACTIVE | 9500.00 |

---

#### 8. AUDIT_LOGS (Compliance & Forensics)

```sql
CREATE TABLE audit_logs (
    log_id      NUMBER(12)    PRIMARY KEY,  -- Auto-increment
    action_type VARCHAR2(30)  NOT NULL,     -- LOGIN, TRANSFER, FRAUD_ALERT, etc.
    description VARCHAR2(500),              -- Human-readable details
    account_id  NUMBER(10)    REFERENCES accounts(account_id),  -- NULL if n/a
    staff_id    NUMBER(8)     REFERENCES bankstaff(staff_id),   -- NULL if customer
    customer_id NUMBER(10)    REFERENCES customers(customer_id), -- NULL if staff
    status      VARCHAR2(15)  DEFAULT 'SUCCESS' NOT NULL
                CHECK (status IN ('SUCCESS','FAILED','PENDING','RESOLVED')),
    ip_address  VARCHAR2(50),               -- For login tracking
    log_date    DATE          DEFAULT SYSDATE NOT NULL
);
```

**Purpose:** Complete audit trail for compliance, fraud detection, and forensics  
**Key Design:**
- One audit record per significant action
- Status allows flagging of suspicious/pending activities for investigation
- IP address enables tracking of login source changes

**Audit Event Types:**
| Event | Example Description | Status | References |
|---|---|---|---|
| LOGIN | "Staff login: John Doe (ADMIN)" | SUCCESS | staff_id |
| FAILED_LOGIN | "Failed login for john@email.com" | FAILED | None (attempted) |
| TRANSFER | "Transfer ₦100k from 3847291056 to 9284756123" | SUCCESS/FAILED | account_id |
| FRAUD_ALERT | "Multiple transfers in 5 minutes" | PENDING | account_id |
| ACCOUNT_FROZEN | "Account frozen by ADMIN" | SUCCESS | account_id, staff_id |

**Example Data:**
| log_id | action_type | status | staff_id | account_id | log_date |
|---|---|---|---|---|---|
| 6001 | LOGIN | SUCCESS | 5001 | NULL | 2026-06-13 09:15:30 |
| 6002 | TRANSFER | SUCCESS | NULL | 2001 | 2026-06-13 10:30:00 |
| 6003 | FRAUD_ALERT | PENDING | 5001 | 2001 | 2026-06-13 11:45:00 |

---

### Database Sequences & Auto-Increment Strategy

**Sequences (Oracle):**
```sql
CREATE SEQUENCE branches_seq     START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE customers_seq    START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE staff_seq        START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE accounts_seq     START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE transactions_seq START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE transfers_seq    START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE loans_seq        START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE audit_seq        START WITH 1 INCREMENT BY 1;
```

**Auto-ID Triggers (BEFORE INSERT):**
Each table has a trigger that auto-increments the primary key:
```sql
CREATE OR REPLACE TRIGGER trg_branches_id
BEFORE INSERT ON branches FOR EACH ROW
BEGIN
  IF :NEW.branch_id IS NULL THEN
    SELECT branches_seq.NEXTVAL INTO :NEW.branch_id FROM dual;
  END IF;
END;
```

**Account Number Generation (Special):**
Account numbers are random 10-digit strings for customer-facing communication:
```sql
CREATE OR REPLACE TRIGGER trg_accounts_id
BEFORE INSERT ON accounts FOR EACH ROW
DECLARE
  v_accnum VARCHAR2(20);
  v_exists NUMBER;
BEGIN
  IF :NEW.account_id IS NULL THEN
    SELECT accounts_seq.NEXTVAL INTO :NEW.account_id FROM dual;
  END IF;
  -- Generate random 10-digit account number
  LOOP
    v_accnum := TRUNC(DBMS_RANDOM.VALUE(1000000000, 9999999999));
    SELECT COUNT(*) INTO v_exists FROM accounts WHERE account_number = v_accnum;
    EXIT WHEN v_exists = 0;
  END LOOP;
  :NEW.account_number := v_accnum;
END;
```

---

### Indexing Strategy

**Purpose:** Optimize query performance for common access patterns

```sql
-- Account lookups by customer or account number
CREATE INDEX idx_accounts_customer_id ON accounts(customer_id);
CREATE INDEX idx_accounts_account_number ON accounts(account_number);

-- Transaction lookups by account
CREATE INDEX idx_transactions_account_id ON transactions(account_id);
CREATE INDEX idx_transactions_date ON transactions(transaction_date);

-- Staff/Customer lookups by email
CREATE INDEX idx_bankstaff_email ON bankstaff(email);
CREATE INDEX idx_customers_email ON customers(email);

-- Loan lookups
CREATE INDEX idx_loans_customer_id ON loans(customer_id);
CREATE INDEX idx_loans_status ON loans(status);

-- Audit trail lookups
CREATE INDEX idx_audit_action_date ON audit_logs(action_type, log_date);
CREATE INDEX idx_audit_staff_id ON audit_logs(staff_id);
```

---

### Data Integrity Constraints

| Constraint Type | Examples | Purpose |
|---|---|---|
| PRIMARY KEY | All `_id` columns | Uniqueness, clustered index |
| FOREIGN KEY | customer_id → customers | Referential integrity |
| UNIQUE | email, branch_code | No duplicates for natural identifiers |
| CHECK | balance >= -50000 | Domain validation |
| NOT NULL | first_name, amount | Mandatory fields |

---

## DEVELOPMENT METHODOLOGY

### Recommended: Agile/Scrum Framework

#### Sprint Structure (2-week sprints)

**Sprint Duration:** 14 days  
**Daily Standup:** 15 minutes (async via Slack acceptable)  
**Sprint Review:** End of sprint, demo features to stakeholder  
**Sprint Retrospective:** Identify improvements  

---

#### Product Backlog Hierarchy

```
EPICS (Large Features)
  ├─ Epic 1: Authentication & Authorization (6 sprints)
  ├─ Epic 2: Account Management (4 sprints)
  ├─ Epic 3: Transaction Processing (8 sprints)
  ├─ Epic 4: Loan Management (6 sprints)
  └─ Epic 5: Audit & Compliance (4 sprints)

USER STORIES (Sprintable Units)
  ├─ As a customer, I want to log in securely so that only I access my accounts
  ├─ As a teller, I want to process transfers so that I can assist customers
  ├─ As an admin, I want to freeze accounts so that I can prevent fraud
  └─ ... (100+ stories)

TECHNICAL TASKS
  ├─ Set up Oracle database schema
  ├─ Configure Flask application
  ├─ Implement stored procedures
  └─ Write integration tests
```

---

#### Sample Sprint Planning

**Sprint 1: Setup & Core Auth (Days 1-14)**

| User Story | Story Points | Assignee | Status |
|---|---|---|---|
| US-001: Database schema creation | 5 | DevOps | ✅ Done |
| US-002: Flask app initialization | 3 | Backend | ✅ Done |
| US-003: Customer registration flow | 5 | Backend | ✅ Done |
| US-004: Staff login & RBAC | 8 | Backend | 🔄 In Progress |
| US-005: Unit tests for auth | 5 | QA | ⏳ Not Started |
| **Sprint Total:** | **26 pts** | | |

**Velocity Target:** 25 points/sprint  
**Definition of Done (DoD):**
- Code written and reviewed (2+ approvals)
- Unit tests pass (>80% coverage)
- Integration tests pass
- Deployed to staging
- Stakeholder sign-off

---

#### Risk Management

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| Oracle DB connection issues | Medium | High | Use connection pooling, retry logic |
| Data corruption from concurrent transfers | Low | Critical | ACID transactions, row-level locking |
| Performance degradation (>10k accounts) | Medium | Medium | Indexing, query optimization, caching |
| Security vulnerabilities in authentication | Low | Critical | Penetration testing, security audit |
| Scope creep on loan calculations | High | Medium | Strict requirements, change control |

---

### Git Workflow

**Branch Strategy:** Git Flow

```
main (production)
  ├─ release/v1.0-pre
  │   ├─ bugfix/auth-pin-validation
  │   └─ hotfix/transaction-deadlock
  └─ develop (staging)
      ├─ feature/loan-application
      ├─ feature/fraud-detection
      ├─ feature/audit-dashboard
      └─ feature/account-freezing
```

**Commit Convention:**
```
type(scope): subject (50 chars max)

body (72 chars width, bullet points)
- Feature: User can now transfer between accounts
- Fixed: Account lock prevents concurrent transactions
- Refactored: Extract TransferService for reusability

footer:
Fixes #123
Closes #456
```

**Pull Request Process:**
1. Create feature branch from `develop`
2. Implement + test locally
3. Push to GitHub
4. Open PR with description + test results
5. Minimum 2 code reviews (one DBA, one senior dev)
6. Merge to `develop`
7. Deploy to staging for UAT
8. Merge to `main` for production

---

## FILE STRUCTURE & PURPOSE

### Root-Level Files

| File | Purpose | Owner |
|---|---|---|
| `app.py` | Flask app entry point, blueprint registration | Backend Lead |
| `config.py` | Environment configuration (DB credentials, DEBUG flag) | DevOps |
| `requirements.txt` | Python dependencies | Backend Lead |
| `pyproject.toml` | UV package manager config | DevOps |
| `generate_hashes.py` | Utility to hash staff passwords before seeding | DevOps |
| `README.md` | Setup instructions | Tech Writer |
| `PRD.md` | **This document** | Product Manager |

---

### Models Layer (`models/`)

**Purpose:** Business logic, data models, OOP abstractions

| File | Class | Responsibility |
|---|---|---|
| `database_manager.py` | `DatabaseManager` | Oracle connection pooling, query execution |
| `customer.py` | `Customer` | Customer entity, PIN auth, factory methods |
| `bank_staff.py` | `BankStaff` | Staff entity, password auth, role checking |
| `account.py` | `Account`, `SavingsAccount`, `CurrentAccount` | Account abstraction, deposit/withdraw logic |
| `transaction.py` | `Transaction`, `TransferService` | Transaction records, ACID transfers |
| `loan.py` | `Loan` | Loan lifecycle, eligibility checking |
| `audit_logger.py` | `AuditLogger` | Compliance logging, fraud detection |

**OOP Patterns Used:**
- **Abstraction:** `Account` is abstract; only subclasses instantiated
- **Inheritance:** `SavingsAccount(Account)`, `CurrentAccount(Account)`
- **Encapsulation:** Private attributes (`_balance`), public properties
- **Polymorphism:** Subclasses override `calculate_interest()`
- **Factory Methods:** `Account.create_account()`, `Loan.apply()`
- **Custom Exceptions:** `InsufficientFundsError`, `LoanEligibilityError`

---

### Routes Layer (`routes/`)

**Purpose:** HTTP endpoints, form handling, view logic

| Blueprint | Module | Endpoints | Visibility |
|---|---|---|---|
| `auth_bp` | `auth.py` | `/auth/login`, `/auth/register`, `/auth/logout` | Public |
| `customer_bp` | `customer.py` | `/customer/dashboard`, `/customer/accounts`, `/customer/transfer` | Login required |
| `admin_bp` | `admin.py` | `/admin/dashboard`, `/admin/customers`, `/admin/audit-logs` | Staff required |
| `loans_bp` | `loans.py` | `/loans/apply`, `/loans/list`, `/loans/approve` | Mixed |

**Route Security Patterns:**
```python
@app.route("/customer/dashboard")
@login_required                    # Flask-Login check
@customer_required                 # Custom decorator
def dashboard():
    # Ensure user owns the resource
    account = _assert_owns_account(account_id)
    return render_template(...)
```

---

### Database Layer (`sql/`)

| File | Purpose | Run Order |
|---|---|---|
| `00_reset_database.sql` | Drop all tables (dev only) | 0 |
| `01_create_tables.sql` | Create 8 core tables + sequences | 1 |
| `02_indexes.sql` | Create indexes for query optimization | 2 |
| `03_procedures.sql` | Stored procedures (sp_deposit, sp_transfer) | 3 |
| `04_triggers.sql` | Auto-ID triggers, immutability locks, fraud rules | 4 |
| `05_seed_data.sql` | Insert test data (branches, staff, customers) | 5 |
| `fix_issues.sql` | Bug fixes and schema corrections | 6 |

---

### Templates Layer (`templates/`)

| Template | Purpose | Routes |
|---|---|---|
| `base.html` | Layout, navbar, authentication check | All |
| `auth/login.html` | Login form | `/auth/login` |
| `auth/register.html` | Customer registration | `/auth/register` |
| `customer/dashboard.html` | Accounts overview, recent transactions | `/customer/dashboard` |
| `customer/accounts.html` | List all accounts | `/customer/accounts` |
| `customer/account_detail.html` | Account info + transactions | `/customer/account/<id>` |
| `customer/transfer.html` | Transfer form | `/customer/transfer` |
| `admin/dashboard.html` | Staff dashboard, fraud alerts | `/admin/dashboard` |
| `admin/customers.html` | Customer list with search | `/admin/customers` |
| `admin/audit_logs.html` | Audit log viewer, filterable | `/admin/audit-logs` |

---

### Static Files (`static/`)

| Asset | Purpose |
|---|---|
| `css/style.css` | Custom styling |
| `js/app.js` | Form validation, AJAX calls |
| `js/charts.js` | Admin dashboard charts |

---

## TECHNICAL ARCHITECTURE

### System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                      CLIENT LAYER                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐ │
│  │  Customer    │  │   Staff      │  │  Admin           │ │
│  │  Web Portal  │  │  Portal      │  │  Dashboard       │ │
│  └──────────────┘  └──────────────┘  └──────────────────┘ │
│           │                │                    │           │
└───────────┼────────────────┼────────────────────┼───────────┘
            │                │                    │
        HTTPS/TLS           HTTPS/TLS           HTTPS/TLS
            │                │                    │
            └────────────────┼────────────────────┘
                             │
        ┌────────────────────▼────────────────────┐
        │                                         │
        │      APPLICATION LAYER (Flask)         │
        │  ┌──────────────────────────────────┐  │
        │  │  Routes (auth, customer, admin)  │  │
        │  │  - Request validation            │  │
        │  │  - Authorization checks          │  │
        │  │  - Response serialization        │  │
        │  └──────────────────────────────────┘  │
        │                                         │
        │  ┌──────────────────────────────────┐  │
        │  │      Business Logic Layer        │  │
        │  │  Models:                         │  │
        │  │  - Customer, Account, Transaction│  │
        │  │  - TransferService (ACID)        │  │
        │  │  - LoanService                   │  │
        │  │  - AuditLogger                   │  │
        │  └──────────────────────────────────┘  │
        │                                         │
        │  ┌──────────────────────────────────┐  │
        │  │    Database Abstraction Layer    │  │
        │  │  DatabaseManager:                │  │
        │  │  - Connection pooling            │  │
        │  │  - Query execution               │  │
        │  │  - Stored procedure calls        │  │
        │  └──────────────────────────────────┘  │
        └────────────────────┬────────────────────┘
                             │
        ┌────────────────────▼────────────────────┐
        │     PERSISTENCE LAYER (Oracle DB)      │
        │  ┌──────────────────────────────────┐  │
        │  │   Stored Procedures (PL/SQL)     │  │
        │  │  - sp_deposit                    │  │
        │  │  - sp_withdraw                   │  │
        │  │  - sp_transfer (ACID)            │  │
        │  │  - sp_approve_loan               │  │
        │  └──────────────────────────────────┘  │
        │                                         │
        │  ┌──────────────────────────────────┐  │
        │  │    Triggers (Automatic Actions)  │  │
        │  │  - Auto-ID generation            │  │
        │  │  - Transaction immutability      │  │
        │  │  - Fraud detection               │  │
        │  └──────────────────────────────────┘  │
        │                                         │
        │  ┌──────────────────────────────────┐  │
        │  │   8 Core Tables + Sequences      │  │
        │  │  - Branches, Customers, Staff    │  │
        │  │  - Accounts, Transactions        │  │
        │  │  - Transfers, Loans, Audit_Logs  │  │
        │  └──────────────────────────────────┘  │
        └─────────────────────────────────────────┘
```

---

### Security Architecture

**Authentication & Authorization:**
- **Login:** Email/PIN (customer) or Email/Password (staff)
- **Session:** Flask-Login with secure cookies (httponly, secure flags)
- **RBAC:** Role-checked via decorators (`@admin_required`, `@staff_required`)
- **Resource-level:** Ownership verification (customer can't access other's accounts)

**Data Security:**
- **In Transit:** HTTPS/TLS (enforced in production)
- **At Rest:** Database passwords hashed with Werkzeug PBKDF2-SHA256
- **Audit Trail:** All actions logged with IP, timestamp, user, outcome
- **ACID Compliance:** Transactions atomically processed; no partial states

**Cryptography:**
- PIN/Password hashing: Werkzeug `generate_password_hash()` (PBKDF2-SHA256 with salt)
- Salt generation: Automatic per Werkzeug
- Verification: `check_password_hash()`

---

### Data Flow: Fund Transfer Example

```
CUSTOMER INITIATES TRANSFER (₦100k from Savings to Current)
        │
        ▼
[Route] POST /customer/transfer
        │
        ▼
[Validate] 
  ├─ User logged in? ✓
  ├─ From account exists? ✓
  ├─ From account owned by user? ✓
  ├─ To account exists? ✓
  ├─ Balance >= Amount? ✓
  ├─ Status = ACTIVE? ✓
        │
        ▼
[Audit Log Entry] "Transfer initiated"
        │
        ▼
[Call] TransferService.transfer(from=2001, to=2002, amount=100000)
        │
        ▼
[Database Transaction START]
        │
        ├─ sp_transfer PL/SQL Procedure Executes
        │   ├─ Lock from_account row
        │   ├─ Lock to_account row
        │   ├─ Check balance >= amount (again)
        │   ├─ INSERT Transaction (WDR) on from_account
        │   │   └─ amount=-100000, balance_after=50000
        │   ├─ INSERT Transaction (DEP) on to_account
        │   │   └─ amount=100000, balance_after=150000
        │   ├─ UPDATE accounts SET balance = new_balance
        │   │   (both accounts)
        │   ├─ INSERT INTO transfers (reference, status='COMPLETED')
        │   └─ COMMIT
        │
        ├─ [If ANY step fails] → ROLLBACK (both accounts unchanged)
        └─ [All steps succeed] → COMMIT (transaction recorded)
        │
        ▼
[Audit Log Entry] "Transfer completed: ₦100k from 3847291056 to 9284756123"
        │
        ▼
[Return Response] 
  {
    "status": "success",
    "transfer_id": 3001,
    "reference": "TRF-2026-06-001",
    "from_balance": 50000,
    "to_balance": 150000
  }
        │
        ▼
[Customer See Updated Balances on Dashboard]
```

---

### Performance Optimization Strategy

| Optimization | Technique | Expected Gain |
|---|---|---|
| **Query Speed** | Indexes on customer_id, account_number, email | 100x faster lookups |
| **Concurrent Users** | Connection pooling (Oracle JDBC/oracledb) | 10k+ concurrent users |
| **Large Transfers** | PL/SQL stored procedures (reduce network round-trips) | 50% faster transfers |
| **Reporting** | Materialized views (daily balance snapshots) | Instant reports |
| **Audit Trail** | Partitioned audit_logs table (by month) | Fast log queries |
| **Caching** | Session cache for customer/staff (5 min TTL) | 80% fewer DB hits |

---

## DEVELOPMENT ROADMAP

### Phase 1: MVP (Sprints 1-6, ~8 weeks)
**Goal:** Core banking functionality with proper security

**Deliverables:**
- ✅ Database schema (8 tables + sequences)
- ✅ Customer registration & login
- ✅ Create savings/current accounts
- ✅ Deposit/withdraw funds
- ✅ Inter-account transfers (ACID-compliant)
- ✅ Transaction history
- ✅ Staff login & dashboard
- ✅ Audit logging
- 📊 Integration tests (>80% coverage)
- 📋 User documentation

**Success Criteria:**
- All CRUD operations working
- Zero data loss or corruption
- <500ms response time for 95% of requests
- Zero authentication bypass attempts

---

### Phase 2: Loan Management (Sprints 7-10, ~6 weeks)
**Goal:** Complete loan lifecycle automation

**Deliverables:**
- ✅ Loan application form (personal/business/student types)
- ✅ Eligibility checking (balance, credit history)
- ✅ Admin approval workflow
- ✅ Auto-calculated monthly payments
- 🔄 **TODO:** Automatic monthly loan deductions
- 🔄 **TODO:** Loan repayment tracking
- 🔄 **TODO:** Default alerts

**Success Criteria:**
- 100% of eligible loans processable in <2 minutes
- Monthly job processes 100k+ loans without errors
- 99.99% uptime on loan calculation engine

---

### Phase 3: Fraud Detection & Prevention (Sprints 11-14, ~6 weeks)
**Goal:** Real-time anomaly detection

**Deliverables:**
- 🔄 **TODO:** ML-based fraud scoring
- 🔄 **TODO:** Suspicious pattern alerts (velocity checks, new recipients)
- 🔄 **TODO:** Admin fraud resolution workflow
- 🔄 **TODO:** Geographic anomaly detection (login from 2 countries in 10 min)
- 📊 Fraud dashboard with metrics

**Success Criteria:**
- 95% fraud detection rate
- <5% false positive rate
- Detection latency <60 seconds

---

### Phase 4: Advanced Features (Sprints 15+)
**Goal:** Competitive differentiation

**Backlog:**
- 🔄 **TODO:** Mobile app (React Native or Flutter)
- 🔄 **TODO:** SMS/Email notifications
- 🔄 **TODO:** Recurring payments / Bill pay
- 🔄 **TODO:** Multi-currency support
- 🔄 **TODO:** Scheduled transfers
- 🔄 **TODO:** Investment/Savings goals
- 🔄 **TODO:** Cardless ATM withdrawal (QR-code based)
- 🔄 **TODO:** API (REST/GraphQL) for 3rd-party integrations

---

## KNOWN ISSUES & TODOs

### Critical Issues (Must Fix Before Production)

#### Issue #1: Account Number Generation Race Condition
**Severity:** High  
**Description:** The trigger `trg_accounts_id` uses `CURRVAL` which only works if `NEXTVAL` was called first. Account creation may fail on first run.

**Workaround (Temporary):**
```sql
-- Call NEXTVAL once to initialize
SELECT accounts_seq.NEXTVAL FROM dual;
```

**Fix (Permanent):**
Replace the trigger to call `NEXTVAL` directly:
```sql
CREATE OR REPLACE TRIGGER trg_accounts_id
BEFORE INSERT ON accounts FOR EACH ROW
DECLARE
  v_seq_val NUMBER;
BEGIN
  IF :NEW.account_id IS NULL THEN
    SELECT accounts_seq.NEXTVAL INTO v_seq_val FROM dual;
    :NEW.account_id := v_seq_val;
  END IF;
  -- ... rest of account number generation
END;
```

**Owner:** Database Team  
**ETA:** Week 1

---

#### Issue #2: Transaction Immutability Trigger Conflict
**Severity:** Medium  
**Description:** Trigger `trg_transactions_lock` (prevents UPDATE/DELETE) may block legitimate INSERTS if both fire on same statement.

**Investigation Needed:**
1. Test that INSERTs succeed despite lock trigger
2. Oracle should fire BEFORE INSERT first (not BEFORE UPDATE/DELETE)

**Test Case:**
```sql
-- This should succeed
INSERT INTO transactions (account_id, type, amount, balance_after) 
VALUES (2001, 'DEP', 50000, 100000);
```

**Owner:** QA Team  
**ETA:** Week 1

---

#### Issue #3: ORA-01745 "Invalid Bind Variable Name" (RESOLVED)
**Status:** ✅ Fixed  
**Root Cause:** Werkzeug hash contains colons (`pbkdf2:sha256:...`); old oracledb parser misread as bind variables.  
**Solution:** Rename bind variable from `:pin_hash` to `:hashed_pin` (more unique name).  
**Upgrade Path:** `uv add oracledb --upgrade` to latest version (also fixes this).

---

### Feature TODOs

#### Feature #1: Transaction History Page
**Status:** 🔄 Planned (Sprint 3)  
**Description:** Customer-facing view of all transactions across accounts  
**Route:** `/customer/transactions/<account_id>`  
**Template:** `customer/transactions.html` (exists, needs completion)  
**Acceptance Criteria:**
- Show paginated transactions (20 per page)
- Filter by date range, transaction type
- Export to CSV/PDF
- <1s load time for 10k transactions

**Owner:** Frontend Team

---

#### Feature #2: Balance Inquiry via Account Number
**Status:** 🔄 Planned (Sprint 4)  
**Description:** Admin search bar to look up account by number  
**Route:** `POST /admin/search-account`  
**Acceptance Criteria:**
- Search bar in admin dashboard
- Return account holder, balance, status
- Log search in audit trail
- Rate-limit (1 search/sec per user)

**Owner:** Backend Team

---

#### Feature #3: Automatic Monthly Loan Deductions
**Status:** 🔄 Planned (Sprint 8)  
**Description:** Scheduled job that deducts monthly loan payments on 1st of each month  
**Implementation:**
- Create PL/SQL job using DBMS_SCHEDULER
- Deduct from linked account
- Create LNP transaction record
- Update loan status
- Audit log each deduction

**Acceptance Criteria:**
- 0 failed deductions (retry logic for insufficient funds)
- Notifications sent to customer
- 100% of loans processed by 2am UTC

**Owner:** Backend + DevOps Team

---

#### Feature #4: SMS/Email Notifications
**Status:** 🔄 Planned (Sprint 9)  
**Description:** Send notifications for key events (login, transfer, loan approval)  
**Services:**
- Email: smtplib + Jinja2 templates
- SMS: Twilio or local provider API

**Events to Notify:**
- Successful login
- Transfer completion
- Loan application status change
- Account frozen alert

**Acceptance Criteria:**
- 99% delivery rate
- Email within 5 seconds
- SMS within 10 seconds
- Opt-out mechanism for customers

**Owner:** Notifications Team

---

#### Feature #5: API Endpoints (REST)
**Status:** 🔄 Planned (Sprint 12)  
**Description:** Public API for mobile app integration  
**Endpoints:**
```
GET  /api/v1/accounts
GET  /api/v1/accounts/<id>/balance
POST /api/v1/transfers
GET  /api/v1/transactions
POST /api/v1/loans/apply
```

**Acceptance Criteria:**
- OAuth 2.0 authentication
- Rate limiting (1000 req/hour)
- Versioning (/api/v1, /api/v2)
- OpenAPI documentation (Swagger)

**Owner:** Backend Lead

---

### Technical Debt

| Item | Priority | Effort | Notes |
|---|---|---|---|
| Add type hints to all models | Medium | 4 hours | Python 3.10+ features |
| Refactor DatabaseManager to use ORM | Low | 20 hours | Consider SQLAlchemy later |
| Add integration tests (current: 0) | High | 16 hours | Target >80% coverage |
| Setup CI/CD pipeline | High | 8 hours | GitHub Actions + Docker |
| Add logging framework (currently print) | Medium | 4 hours | Use Python logging module |
| Document API responses | Medium | 6 hours | Swagger/OpenAPI spec |
| Add caching layer (Redis) | Low | 12 hours | For high-traffic scenarios |

---

### Production Readiness Checklist

- [ ] Security audit passed
- [ ] Load testing complete (target: 10k concurrent users)
- [ ] Disaster recovery plan documented
- [ ] Backup/restore procedure tested
- [ ] SSL certificate installed (HTTPS enforced)
- [ ] Database connection limits configured
- [ ] Monitoring alerts configured (CPU, memory, DB queries)
- [ ] Error tracking setup (Sentry/similar)
- [ ] User documentation complete
- [ ] Regulatory compliance verified (GDPR, FINTECH licensing)

---

## APPENDIX: Glossary

| Term | Definition |
|---|---|
| **ACID** | Atomicity, Consistency, Isolation, Durability — properties of reliable database transactions |
| **RBAC** | Role-Based Access Control — authorization based on user role |
| **OOP** | Object-Oriented Programming — paradigm using classes, inheritance, polymorphism |
| **PL/SQL** | Oracle's procedural SQL language for stored procedures and triggers |
| **Stored Procedure** | Pre-compiled SQL program executed on database server (sp_deposit, sp_transfer) |
| **Trigger** | Automatic action executed when data changes (before/after INSERT/UPDATE/DELETE) |
| **CRUD** | Create, Read, Update, Delete — basic data operations |
| **DEP** | Deposit transaction type |
| **WDR** | Withdrawal transaction type |
| **TRF** | Transfer transaction type |
| **Idempotency** | Property that repeated operations produce same result (critical for retries) |
| **Normalization** | Process of organizing data to minimize redundancy (1NF, 2NF, 3NF) |

---

## APPENDIX: Success Metrics Dashboard

**Key Performance Indicators (KPIs) to Track:**

| Metric | Target | Current | Status |
|---|---|---|---|
| **Uptime** | 99.9% | TBD | ⏳ |
| **Response Time (p95)** | <500ms | TBD | ⏳ |
| **Transaction Success Rate** | 99.99% | TBD | ⏳ |
| **Audit Log Completeness** | 100% | TBD | ⏳ |
| **Failed Login Detection** | 95% | TBD | ⏳ |
| **Customer Satisfaction** | >4.5/5 | TBD | ⏳ |
| **Code Coverage** | >80% | 0% | ⏻ Not Started |
| **Security Issues Found** | <1/year | TBD | ⏳ |

---

**Document History:**

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0 | 2026-06-13 | AI Assistant | Initial PRD creation |

---

**Next Review Date:** 2026-07-13 (end of Phase 1)

**Approval Sign-Off:**
- [ ] Product Manager
- [ ] Engineering Lead
- [ ] Database Architect
- [ ] Security Officer
