-- =============================================================
--  VIORA BANK — 01_create_tables.sql
--  Creates all sequences, tables, and auto-ID triggers.
--  Account numbers: random 10 digits (e.g. 3847291056)
-- =============================================================

-- SEQUENCES — all start from 1
CREATE SEQUENCE branches_seq     START WITH 1 INCREMENT BY 1 NOCACHE NOCYCLE;
CREATE SEQUENCE customers_seq    START WITH 1 INCREMENT BY 1 NOCACHE NOCYCLE;
CREATE SEQUENCE staff_seq        START WITH 1 INCREMENT BY 1 NOCACHE NOCYCLE;
CREATE SEQUENCE accounts_seq     START WITH 1 INCREMENT BY 1 NOCACHE NOCYCLE;
CREATE SEQUENCE transactions_seq START WITH 1 INCREMENT BY 1 NOCACHE NOCYCLE;
CREATE SEQUENCE transfers_seq    START WITH 1 INCREMENT BY 1 NOCACHE NOCYCLE;
CREATE SEQUENCE loans_seq        START WITH 1 INCREMENT BY 1 NOCACHE NOCYCLE;
CREATE SEQUENCE audit_seq        START WITH 1 INCREMENT BY 1 NOCACHE NOCYCLE;

-- TABLE 1: BRANCHES
CREATE TABLE branches (
    branch_id    NUMBER(6)     NOT NULL,
    branch_name  VARCHAR2(100) NOT NULL,
    branch_code  VARCHAR2(10)  NOT NULL,
    address      VARCHAR2(255) NOT NULL,
    city         VARCHAR2(100) NOT NULL,
    state        VARCHAR2(100) NOT NULL,
    phone        VARCHAR2(20),
    manager_name VARCHAR2(100),
    created_at   DATE DEFAULT SYSDATE NOT NULL
);
ALTER TABLE branches ADD CONSTRAINT pk_branches     PRIMARY KEY (branch_id);
ALTER TABLE branches ADD CONSTRAINT uq_branch_code  UNIQUE (branch_code);

-- TABLE 2: CUSTOMERS
CREATE TABLE customers (
    customer_id   NUMBER(10)    NOT NULL,
    first_name    VARCHAR2(100) NOT NULL,
    last_name     VARCHAR2(100) NOT NULL,
    email         VARCHAR2(150) NOT NULL,
    phone         VARCHAR2(20)  NOT NULL,
    address       VARCHAR2(255) NOT NULL,
    date_of_birth DATE          NOT NULL,
    pin_hash      VARCHAR2(255) NOT NULL,
    is_active     NUMBER(1) DEFAULT 1 NOT NULL,
    created_at    DATE DEFAULT SYSDATE NOT NULL
);
ALTER TABLE customers ADD CONSTRAINT pk_customers       PRIMARY KEY (customer_id);
ALTER TABLE customers ADD CONSTRAINT uq_customers_email UNIQUE (email);
ALTER TABLE customers ADD CONSTRAINT chk_cust_active    CHECK (is_active IN (0,1));

-- TABLE 3: BANKSTAFF
CREATE TABLE bankstaff (
    staff_id      NUMBER(8)     NOT NULL,
    first_name    VARCHAR2(100) NOT NULL,
    last_name     VARCHAR2(100) NOT NULL,
    email         VARCHAR2(150) NOT NULL,
    role          VARCHAR2(20)  NOT NULL,
    branch_id     NUMBER(6)     NOT NULL,
    password_hash VARCHAR2(255) NOT NULL,
    is_active     NUMBER(1) DEFAULT 1 NOT NULL,
    created_at    DATE DEFAULT SYSDATE NOT NULL
);
ALTER TABLE bankstaff ADD CONSTRAINT pk_bankstaff    PRIMARY KEY (staff_id);
ALTER TABLE bankstaff ADD CONSTRAINT uq_staff_email  UNIQUE (email);
ALTER TABLE bankstaff ADD CONSTRAINT fk_staff_branch FOREIGN KEY (branch_id) REFERENCES branches(branch_id);
ALTER TABLE bankstaff ADD CONSTRAINT chk_staff_role  CHECK (role IN ('ADMIN','TELLER','AUDITOR'));
ALTER TABLE bankstaff ADD CONSTRAINT chk_staff_active CHECK (is_active IN (0,1));

-- TABLE 4: ACCOUNTS
CREATE TABLE accounts (
    account_id     NUMBER(10)   NOT NULL,
    customer_id    NUMBER(10)   NOT NULL,
    account_number VARCHAR2(20) NOT NULL,
    account_type   VARCHAR2(5)  NOT NULL,
    balance        NUMBER(15,2) DEFAULT 0 NOT NULL,
    status         VARCHAR2(10) DEFAULT 'ACTIVE' NOT NULL,
    branch_id      NUMBER(6)    NOT NULL,
    created_at     DATE DEFAULT SYSDATE NOT NULL
);
ALTER TABLE accounts ADD CONSTRAINT pk_accounts      PRIMARY KEY (account_id);
ALTER TABLE accounts ADD CONSTRAINT uq_account_number UNIQUE (account_number);
ALTER TABLE accounts ADD CONSTRAINT fk_acct_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id);
ALTER TABLE accounts ADD CONSTRAINT fk_acct_branch   FOREIGN KEY (branch_id)   REFERENCES branches(branch_id);
ALTER TABLE accounts ADD CONSTRAINT chk_acct_type    CHECK (account_type IN ('SAV','CUR'));
ALTER TABLE accounts ADD CONSTRAINT chk_acct_status  CHECK (status IN ('ACTIVE','FROZEN','CLOSED'));
ALTER TABLE accounts ADD CONSTRAINT chk_acct_balance CHECK (balance >= -50000);

-- TABLE 5: TRANSACTIONS
CREATE TABLE transactions (
    transaction_id   NUMBER(12)   NOT NULL,
    account_id       NUMBER(10)   NOT NULL,
    transaction_type VARCHAR2(5)  NOT NULL,
    amount           NUMBER(15,2) NOT NULL,
    balance_after    NUMBER(15,2) NOT NULL,
    description      VARCHAR2(500),
    transaction_date DATE DEFAULT SYSDATE NOT NULL
);
ALTER TABLE transactions ADD CONSTRAINT pk_transactions PRIMARY KEY (transaction_id);
ALTER TABLE transactions ADD CONSTRAINT fk_txn_account  FOREIGN KEY (account_id) REFERENCES accounts(account_id);
ALTER TABLE transactions ADD CONSTRAINT chk_txn_type    CHECK (transaction_type IN ('DEP','WDR','TRF','INT','LNP'));
ALTER TABLE transactions ADD CONSTRAINT chk_txn_amount  CHECK (amount > 0);

-- TABLE 6: TRANSFERS
CREATE TABLE transfers (
    transfer_id      NUMBER(12)   NOT NULL,
    from_account_id  NUMBER(10)   NOT NULL,
    to_account_id    NUMBER(10)   NOT NULL,
    amount           NUMBER(15,2) NOT NULL,
    description      VARCHAR2(500),
    status           VARCHAR2(15) DEFAULT 'COMPLETED' NOT NULL,
    transfer_date    DATE DEFAULT SYSDATE NOT NULL,
    reference_number VARCHAR2(30)
);
ALTER TABLE transfers ADD CONSTRAINT pk_transfers    PRIMARY KEY (transfer_id);
ALTER TABLE transfers ADD CONSTRAINT uq_transfer_ref UNIQUE (reference_number);
ALTER TABLE transfers ADD CONSTRAINT fk_trf_from     FOREIGN KEY (from_account_id) REFERENCES accounts(account_id);
ALTER TABLE transfers ADD CONSTRAINT fk_trf_to       FOREIGN KEY (to_account_id)   REFERENCES accounts(account_id);
ALTER TABLE transfers ADD CONSTRAINT chk_trf_status  CHECK (status IN ('PENDING','COMPLETED','FAILED','REVERSED'));
ALTER TABLE transfers ADD CONSTRAINT chk_trf_amount  CHECK (amount > 0);
ALTER TABLE transfers ADD CONSTRAINT chk_trf_diff    CHECK (from_account_id <> to_account_id);

-- TABLE 7: LOANS
CREATE TABLE loans (
    loan_id         NUMBER(10)   NOT NULL,
    customer_id     NUMBER(10)   NOT NULL,
    account_id      NUMBER(10)   NOT NULL,
    loan_type       VARCHAR2(15) NOT NULL,
    principal       NUMBER(15,2) NOT NULL,
    interest_rate   NUMBER(5,4)  NOT NULL,
    duration_months NUMBER(4)    NOT NULL,
    monthly_payment NUMBER(15,2) NOT NULL,
    status          VARCHAR2(15) DEFAULT 'PENDING' NOT NULL,
    applied_date    DATE DEFAULT SYSDATE NOT NULL,
    approved_date   DATE,
    approved_by     NUMBER(8)
);
ALTER TABLE loans ADD CONSTRAINT pk_loans         PRIMARY KEY (loan_id);
ALTER TABLE loans ADD CONSTRAINT fk_loan_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id);
ALTER TABLE loans ADD CONSTRAINT fk_loan_account  FOREIGN KEY (account_id)  REFERENCES accounts(account_id);
ALTER TABLE loans ADD CONSTRAINT fk_loan_staff    FOREIGN KEY (approved_by) REFERENCES bankstaff(staff_id);
ALTER TABLE loans ADD CONSTRAINT chk_loan_type    CHECK (loan_type IN ('PERSONAL','BUSINESS','STUDENT'));
ALTER TABLE loans ADD CONSTRAINT chk_loan_status  CHECK (status IN ('PENDING','ACTIVE','REJECTED','COMPLETED','DEFAULTED'));
ALTER TABLE loans ADD CONSTRAINT chk_loan_prin    CHECK (principal > 0);
ALTER TABLE loans ADD CONSTRAINT chk_loan_dur     CHECK (duration_months BETWEEN 1 AND 60);

-- TABLE 8: AUDIT_LOGS
CREATE TABLE audit_logs (
    log_id      NUMBER(12)   NOT NULL,
    action_type VARCHAR2(30) NOT NULL,
    description VARCHAR2(500),
    account_id  NUMBER(10),
    staff_id    NUMBER(8),
    customer_id NUMBER(10),
    status      VARCHAR2(15) DEFAULT 'SUCCESS' NOT NULL,
    ip_address  VARCHAR2(50),
    log_date    DATE DEFAULT SYSDATE NOT NULL
);
ALTER TABLE audit_logs ADD CONSTRAINT pk_audit_logs  PRIMARY KEY (log_id);
ALTER TABLE audit_logs ADD CONSTRAINT chk_log_status CHECK (status IN ('SUCCESS','FAILED','PENDING','RESOLVED'));

-- =============================================================
--  AUTO-ID TRIGGERS
-- =============================================================

CREATE OR REPLACE TRIGGER trg_branches_id
BEFORE INSERT ON branches FOR EACH ROW
BEGIN
  IF :NEW.branch_id IS NULL THEN
    SELECT branches_seq.NEXTVAL INTO :NEW.branch_id FROM dual;
  END IF;
END;
/

CREATE OR REPLACE TRIGGER trg_customers_id
BEFORE INSERT ON customers FOR EACH ROW
BEGIN
  IF :NEW.customer_id IS NULL THEN
    SELECT customers_seq.NEXTVAL INTO :NEW.customer_id FROM dual;
  END IF;
END;
/

CREATE OR REPLACE TRIGGER trg_staff_id
BEFORE INSERT ON bankstaff FOR EACH ROW
BEGIN
  IF :NEW.staff_id IS NULL THEN
    SELECT staff_seq.NEXTVAL INTO :NEW.staff_id FROM dual;
  END IF;
END;
/

-- Generates a unique random 10-digit account number on every new account
CREATE OR REPLACE TRIGGER trg_accounts_id
BEFORE INSERT ON accounts FOR EACH ROW
DECLARE
  v_accnum VARCHAR2(20);
  v_exists NUMBER;
BEGIN
  IF :NEW.account_id IS NULL THEN
    SELECT accounts_seq.NEXTVAL INTO :NEW.account_id FROM dual;
  END IF;

  IF :NEW.account_number IS NULL OR :NEW.account_number = 'AUTO' THEN
    LOOP
      SELECT TO_CHAR(TRUNC(DBMS_RANDOM.VALUE(1000000000, 9999999999)))
        INTO v_accnum FROM dual;
      SELECT COUNT(*) INTO v_exists
        FROM accounts WHERE account_number = v_accnum;
      EXIT WHEN v_exists = 0;
    END LOOP;
    :NEW.account_number := v_accnum;
  END IF;
END;
/

CREATE OR REPLACE TRIGGER trg_transactions_id
BEFORE INSERT ON transactions FOR EACH ROW
BEGIN
  IF :NEW.transaction_id IS NULL THEN
    SELECT transactions_seq.NEXTVAL INTO :NEW.transaction_id FROM dual;
  END IF;
END;
/

CREATE OR REPLACE TRIGGER trg_transfers_id
BEFORE INSERT ON transfers FOR EACH ROW
BEGIN
  IF :NEW.transfer_id IS NULL THEN
    SELECT transfers_seq.NEXTVAL INTO :NEW.transfer_id FROM dual;
  END IF;
END;
/

CREATE OR REPLACE TRIGGER trg_loans_id
BEFORE INSERT ON loans FOR EACH ROW
BEGIN
  IF :NEW.loan_id IS NULL THEN
    SELECT loans_seq.NEXTVAL INTO :NEW.loan_id FROM dual;
  END IF;
END;
/

CREATE OR REPLACE TRIGGER trg_audit_id
BEFORE INSERT ON audit_logs FOR EACH ROW
BEGIN
  IF :NEW.log_id IS NULL THEN
    SELECT audit_seq.NEXTVAL INTO :NEW.log_id FROM dual;
  END IF;
END;
/

-- Verify
SELECT table_name FROM user_tables
WHERE table_name IN ('BRANCHES','CUSTOMERS','BANKSTAFF','ACCOUNTS',
                     'TRANSACTIONS','TRANSFERS','LOANS','AUDIT_LOGS')
ORDER BY table_name;

COMMIT;