-- =============================================================
--  VIORA BANK — 04_triggers.sql
--  Audit & security triggers. Run AFTER 03_procedures.sql
-- =============================================================

-- TRIGGER 1: Account changes → audit log
CREATE OR REPLACE TRIGGER trg_accounts_audit
AFTER UPDATE OR DELETE ON accounts
FOR EACH ROW
DECLARE
    v_action VARCHAR2(30);
    v_desc   VARCHAR2(500);
BEGIN
    IF DELETING THEN
        v_action := 'ACCOUNT_CLOSED';
        v_desc   := 'Account ' || :OLD.account_number || ' deleted. Final balance: ' || :OLD.balance;
    ELSIF UPDATING('status') THEN
        v_action := CASE WHEN :NEW.status = 'FROZEN' THEN 'ACCOUNT_FROZEN' ELSE 'ACCOUNT_STATUS_CHANGE' END;
        v_desc   := 'Account ' || :OLD.account_number || ' status: ' || :OLD.status || ' to ' || :NEW.status;
    ELSIF UPDATING('balance') THEN
        v_action := 'BALANCE_UPDATE';
        v_desc   := 'Account ' || :OLD.account_number || ' balance: ' || :OLD.balance || ' to ' || :NEW.balance;
    ELSE
        v_action := 'ACCOUNT_UPDATED';
        v_desc   := 'Account ' || :OLD.account_number || ' record modified';
    END IF;

    INSERT INTO audit_logs (action_type, description, account_id, customer_id, status, log_date)
    VALUES (v_action, v_desc, :OLD.account_id, :OLD.customer_id, 'SUCCESS', SYSDATE);
EXCEPTION
    WHEN OTHERS THEN NULL;
END trg_accounts_audit;
/

-- TRIGGER 2: Customer profile changes → audit log
CREATE OR REPLACE TRIGGER trg_customers_audit
AFTER UPDATE ON customers
FOR EACH ROW
DECLARE
    v_desc VARCHAR2(500) := 'Customer ' || :OLD.customer_id || ' profile updated.';
BEGIN
    IF UPDATING('email') THEN
        v_desc := v_desc || ' Email: ' || :OLD.email || ' to ' || :NEW.email;
    END IF;
    IF UPDATING('phone') THEN
        v_desc := v_desc || ' Phone updated.';
    END IF;
    IF UPDATING('is_active') AND :NEW.is_active = 0 THEN
        v_desc := v_desc || ' Account DEACTIVATED.';
    END IF;

    INSERT INTO audit_logs (action_type, description, customer_id, status, log_date)
    VALUES ('PROFILE_UPDATE', v_desc, :OLD.customer_id, 'SUCCESS', SYSDATE);
EXCEPTION
    WHEN OTHERS THEN NULL;
END trg_customers_audit;
/

-- TRIGGER 3: Immutable transactions ledger
CREATE OR REPLACE TRIGGER trg_transactions_lock
BEFORE UPDATE OR DELETE ON transactions
FOR EACH ROW
BEGIN
    RAISE_APPLICATION_ERROR(-20010,
        'LEDGER_IMMUTABLE: Transactions cannot be modified or deleted.');
END trg_transactions_lock;
/

-- TRIGGER 4: Brute-force login detection
CREATE OR REPLACE TRIGGER trg_escalate_failed_logins
AFTER INSERT ON audit_logs
FOR EACH ROW
WHEN (NEW.action_type = 'FAILED_LOGIN')
DECLARE
    v_count NUMBER;
BEGIN
    SELECT COUNT(*) INTO v_count
    FROM audit_logs
    WHERE action_type = 'FAILED_LOGIN'
    AND   customer_id = :NEW.customer_id
    AND   log_date   >= SYSDATE - (10/1440)
    AND   status      = 'FAILED';

    IF v_count >= 3 THEN
        INSERT INTO audit_logs (action_type, description, customer_id, status, log_date)
        VALUES ('FRAUD_ALERT',
                'BRUTE_FORCE: Customer ' || :NEW.customer_id || ' had ' || v_count || ' failed logins in 10 minutes',
                :NEW.customer_id, 'PENDING', SYSDATE);
    END IF;
EXCEPTION
    WHEN OTHERS THEN NULL;
END trg_escalate_failed_logins;
/

-- Confirm all triggers compiled
SELECT trigger_name, table_name, status
FROM user_triggers
ORDER BY table_name;