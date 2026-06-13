-- =============================================================
--  VIORA BANK — 03_procedures.sql
--  Run AFTER 02_indexes.sql
-- =============================================================

-- sp_deposit
CREATE OR REPLACE PROCEDURE sp_deposit (
    p_account_id  IN accounts.account_id%TYPE,
    p_amount      IN NUMBER,
    p_description IN VARCHAR2 DEFAULT 'Deposit'
) AS
    v_balance accounts.balance%TYPE;
    v_status  accounts.status%TYPE;
    v_new_bal accounts.balance%TYPE;
BEGIN
    SELECT balance, status INTO v_balance, v_status
    FROM accounts WHERE account_id = p_account_id FOR UPDATE;

    IF v_status != 'ACTIVE' THEN
        RAISE_APPLICATION_ERROR(-20001, 'INACTIVE_ACCOUNT: Account is not active');
    END IF;
    IF p_amount <= 0 THEN
        RAISE_APPLICATION_ERROR(-20002, 'INVALID_AMOUNT: Amount must be positive');
    END IF;

    v_new_bal := v_balance + p_amount;
    UPDATE accounts SET balance = v_new_bal WHERE account_id = p_account_id;

    INSERT INTO transactions
        (account_id, transaction_type, amount, balance_after, description, transaction_date)
    VALUES
        (p_account_id, 'DEP', p_amount, v_new_bal, p_description, SYSDATE);

    COMMIT;
EXCEPTION
    WHEN NO_DATA_FOUND THEN ROLLBACK;
        RAISE_APPLICATION_ERROR(-20003, 'ACCOUNT_NOT_FOUND');
    WHEN OTHERS THEN ROLLBACK; RAISE;
END sp_deposit;
/

-- sp_withdraw
CREATE OR REPLACE PROCEDURE sp_withdraw (
    p_account_id  IN accounts.account_id%TYPE,
    p_amount      IN NUMBER,
    p_description IN VARCHAR2 DEFAULT 'Withdrawal'
) AS
    v_balance accounts.balance%TYPE;
    v_status  accounts.status%TYPE;
    v_type    accounts.account_type%TYPE;
    v_new_bal accounts.balance%TYPE;
BEGIN
    SELECT balance, status, account_type INTO v_balance, v_status, v_type
    FROM accounts WHERE account_id = p_account_id FOR UPDATE;

    IF v_status != 'ACTIVE' THEN
        RAISE_APPLICATION_ERROR(-20001, 'INACTIVE_ACCOUNT: Account is not active');
    END IF;
    IF p_amount <= 0 THEN
        RAISE_APPLICATION_ERROR(-20002, 'INVALID_AMOUNT: Amount must be positive');
    END IF;

    v_new_bal := v_balance - p_amount;

    IF v_type = 'SAV' AND v_new_bal < 500 THEN
        RAISE_APPLICATION_ERROR(-20004, 'INSUFFICIENT_FUNDS: Savings minimum balance NGN 500 required');
    END IF;
    IF v_type = 'CUR' AND v_new_bal < -50000 THEN
        RAISE_APPLICATION_ERROR(-20004, 'INSUFFICIENT_FUNDS: Overdraft limit NGN 50,000 exceeded');
    END IF;

    UPDATE accounts SET balance = v_new_bal WHERE account_id = p_account_id;

    INSERT INTO transactions
        (account_id, transaction_type, amount, balance_after, description, transaction_date)
    VALUES
        (p_account_id, 'WDR', p_amount, v_new_bal, p_description, SYSDATE);

    COMMIT;
EXCEPTION
    WHEN NO_DATA_FOUND THEN ROLLBACK;
        RAISE_APPLICATION_ERROR(-20003, 'ACCOUNT_NOT_FOUND');
    WHEN OTHERS THEN ROLLBACK; RAISE;
END sp_withdraw;
/

-- sp_transfer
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
    END IF;

    UPDATE accounts SET balance = v_new_from WHERE account_id = p_from_account_id;
    UPDATE accounts SET balance = balance + p_amount WHERE account_id = p_to_account_id;
    SELECT balance INTO v_new_to FROM accounts WHERE account_id = p_to_account_id;

    -- Get transfer ID first for reference number
    SELECT transfers_seq.NEXTVAL INTO v_trf_id FROM dual;
    v_ref := NVL(p_reference_number, 'VR' || TO_CHAR(SYSDATE,'YYYYMMDD') || LPAD(v_trf_id, 6, '0'));

    INSERT INTO transactions
        (account_id, transaction_type, amount, balance_after, description, transaction_date)
    VALUES
        (p_from_account_id, 'TRF', p_amount, v_new_from, 'Transfer out: ' || p_description, SYSDATE);

    INSERT INTO transactions
        (account_id, transaction_type, amount, balance_after, description, transaction_date)
    VALUES
        (p_to_account_id, 'TRF', p_amount, v_new_to, 'Transfer in: ' || p_description, SYSDATE);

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

-- sp_loan_disburse
CREATE OR REPLACE PROCEDURE sp_loan_disburse (
    p_loan_id IN loans.loan_id%TYPE
) AS
    v_account_id loans.account_id%TYPE;
    v_principal  loans.principal%TYPE;
    v_status     loans.status%TYPE;
    v_new_bal    accounts.balance%TYPE;
BEGIN
    SELECT account_id, principal, status INTO v_account_id, v_principal, v_status
    FROM loans WHERE loan_id = p_loan_id FOR UPDATE;

    IF v_status != 'ACTIVE' THEN
        RAISE_APPLICATION_ERROR(-20006, 'LOAN_NOT_APPROVED: Loan is not ACTIVE');
    END IF;

    UPDATE accounts SET balance = balance + v_principal WHERE account_id = v_account_id;
    SELECT balance INTO v_new_bal FROM accounts WHERE account_id = v_account_id;

    INSERT INTO transactions
        (account_id, transaction_type, amount, balance_after, description, transaction_date)
    VALUES
        (v_account_id, 'LNP', v_principal, v_new_bal, 'Loan disbursement #' || p_loan_id, SYSDATE);

    COMMIT;
EXCEPTION
    WHEN NO_DATA_FOUND THEN ROLLBACK;
        RAISE_APPLICATION_ERROR(-20003, 'LOAN_NOT_FOUND');
    WHEN OTHERS THEN ROLLBACK; RAISE;
END sp_loan_disburse;
/

SELECT object_name, status FROM user_objects
WHERE object_type = 'PROCEDURE'
ORDER BY object_name;