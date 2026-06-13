-- =============================================================
--  VIORA BANK - Fix Script
--  fix_issues.sql
-- =============================================================
--  FIXES:
--  1. SP_TRANSFER - transactions_seq called twice in same statement
--     causing PK conflict. Fix: use intermediate variable.
--  2. Account number - change to 10 random digits
--  3. Reset transactions_seq to current max to avoid future PK clashes
-- =============================================================

-- Fix 1: Reset transactions sequence to avoid PK clashes
-- (catches up sequence to whatever is already in the table)
DECLARE
    v_max NUMBER;
BEGIN
    SELECT NVL(MAX(transaction_id), 0) INTO v_max FROM transactions;
    -- Drop and recreate at correct start value
    EXECUTE IMMEDIATE 'DROP SEQUENCE transactions_seq';
    EXECUTE IMMEDIATE 'CREATE SEQUENCE transactions_seq START WITH ' || (v_max + 1) || ' INCREMENT BY 1 NOCACHE NOCYCLE';
    DBMS_OUTPUT.PUT_LINE('transactions_seq reset to start at: ' || (v_max + 1));
END;
/

-- Also reset transfers_seq
DECLARE
    v_max NUMBER;
BEGIN
    SELECT NVL(MAX(transfer_id), 0) INTO v_max FROM transfers;
    EXECUTE IMMEDIATE 'DROP SEQUENCE transfers_seq';
    EXECUTE IMMEDIATE 'CREATE SEQUENCE transfers_seq START WITH ' || (v_max + 1) || ' INCREMENT BY 1 NOCACHE NOCYCLE';
    DBMS_OUTPUT.PUT_LINE('transfers_seq reset to start at: ' || (v_max + 1));
END;
/

-- Fix 2: sp_transfer - use explicit sequence calls in separate steps
CREATE OR REPLACE PROCEDURE sp_transfer (
    p_from_account_id  IN accounts.account_id%TYPE,
    p_to_account_id    IN accounts.account_id%TYPE,
    p_amount           IN NUMBER,
    p_description      IN VARCHAR2 DEFAULT 'Fund Transfer',
    p_reference_number IN VARCHAR2 DEFAULT NULL
) AS
    v_from_bal    accounts.balance%TYPE;
    v_from_status accounts.status%TYPE;
    v_from_type   accounts.account_type%TYPE;
    v_to_status   accounts.status%TYPE;
    v_new_from    accounts.balance%TYPE;
    v_new_to      accounts.balance%TYPE;
    v_ref         VARCHAR2(30);
    v_txn_id1     NUMBER;
    v_txn_id2     NUMBER;
    v_trf_id      NUMBER;
BEGIN
    IF p_from_account_id = p_to_account_id THEN
        RAISE_APPLICATION_ERROR(-20005, 'SAME_ACCOUNT: Cannot transfer to same account');
    END IF;
    IF p_amount <= 0 THEN
        RAISE_APPLICATION_ERROR(-20002, 'INVALID_AMOUNT: Amount must be positive');
    END IF;

    -- Lock both rows (lower ID first to prevent deadlock)
    IF p_from_account_id < p_to_account_id THEN
        SELECT balance, status, account_type INTO v_from_bal, v_from_status, v_from_type
        FROM accounts WHERE account_id = p_from_account_id FOR UPDATE;
        SELECT status INTO v_to_status
        FROM accounts WHERE account_id = p_to_account_id FOR UPDATE;
    ELSE
        SELECT status INTO v_to_status
        FROM accounts WHERE account_id = p_to_account_id FOR UPDATE;
        SELECT balance, status, account_type INTO v_from_bal, v_from_status, v_from_type
        FROM accounts WHERE account_id = p_from_account_id FOR UPDATE;
    END IF;

    IF v_from_status != 'ACTIVE' THEN
        RAISE_APPLICATION_ERROR(-20001, 'INACTIVE_ACCOUNT: Source account not active');
    END IF;
    IF v_to_status != 'ACTIVE' THEN
        RAISE_APPLICATION_ERROR(-20001, 'INACTIVE_ACCOUNT: Destination account not active');
    END IF;

    v_new_from := v_from_bal - p_amount;

    IF v_from_type = 'SAV' AND v_new_from < 500 THEN
        RAISE_APPLICATION_ERROR(-20004, 'INSUFFICIENT_FUNDS: Savings minimum balance NGN 500 required');
    ELSIF v_from_type = 'CUR' AND v_new_from < -50000 THEN
        RAISE_APPLICATION_ERROR(-20004, 'INSUFFICIENT_FUNDS: Overdraft limit NGN 50,000 exceeded');
    ELSIF v_from_type = 'SAV' AND v_new_from < 0 THEN
        RAISE_APPLICATION_ERROR(-20004, 'INSUFFICIENT_FUNDS: Insufficient balance');
    END IF;

    -- Update balances
    UPDATE accounts SET balance = v_new_from WHERE account_id = p_from_account_id;
    UPDATE accounts SET balance = balance + p_amount WHERE account_id = p_to_account_id;
    SELECT balance INTO v_new_to FROM accounts WHERE account_id = p_to_account_id;

    -- Get sequence values SEPARATELY into variables first (avoids PK clash)
    SELECT transactions_seq.NEXTVAL INTO v_txn_id1 FROM dual;
    SELECT transactions_seq.NEXTVAL INTO v_txn_id2 FROM dual;
    SELECT transfers_seq.NEXTVAL     INTO v_trf_id  FROM dual;

    -- Build reference number
    v_ref := NVL(p_reference_number, 'VR' || TO_CHAR(SYSDATE,'YYYYMMDD') || LPAD(v_trf_id, 6, '0'));

    -- Insert debit transaction
    INSERT INTO transactions
        (transaction_id, account_id, transaction_type, amount, balance_after, description, transaction_date)
    VALUES
        (v_txn_id1, p_from_account_id, 'TRF', p_amount, v_new_from,
         'Transfer out: ' || p_description, SYSDATE);

    -- Insert credit transaction
    INSERT INTO transactions
        (transaction_id, account_id, transaction_type, amount, balance_after, description, transaction_date)
    VALUES
        (v_txn_id2, p_to_account_id, 'TRF', p_amount, v_new_to,
         'Transfer in: ' || p_description, SYSDATE);

    -- Insert transfer record
    INSERT INTO transfers
        (transfer_id, from_account_id, to_account_id, amount,
         description, status, reference_number, transfer_date)
    VALUES
        (v_trf_id, p_from_account_id, p_to_account_id, p_amount,
         p_description, 'COMPLETED', v_ref, SYSDATE);

    COMMIT;
EXCEPTION
    WHEN OTHERS THEN ROLLBACK; RAISE;
END sp_transfer;
/

-- Fix 3: Account number trigger - 10 random digits
CREATE OR REPLACE TRIGGER trg_accounts_id
BEFORE INSERT ON accounts FOR EACH ROW
DECLARE
    v_id     NUMBER;
    v_accnum VARCHAR2(20);
    v_exists NUMBER;
BEGIN
    -- Auto-assign account_id
    IF :NEW.account_id IS NULL THEN
        SELECT accounts_seq.NEXTVAL INTO v_id FROM dual;
        :NEW.account_id := v_id;
    END IF;

    -- Generate unique 10-digit random account number
    IF :NEW.account_number IS NULL OR :NEW.account_number = 'AUTO' THEN
        LOOP
            -- Random 10-digit number: between 1000000000 and 9999999999
            v_accnum := TO_CHAR(TRUNC(DBMS_RANDOM.VALUE(1000000000, 9999999999)));
            SELECT COUNT(*) INTO v_exists FROM accounts WHERE account_number = v_accnum;
            EXIT WHEN v_exists = 0;
        END LOOP;
        :NEW.account_number := v_accnum;
    END IF;
END;
/

-- Verify procedure compiled OK
SELECT object_name, status FROM user_objects
WHERE object_type IN ('PROCEDURE','TRIGGER')
AND object_name IN ('SP_TRANSFER','TRG_ACCOUNTS_ID')
ORDER BY object_name;

COMMIT;
