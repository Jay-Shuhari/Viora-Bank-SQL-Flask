-- =============================================================
--  VIORA BANK — 05_seed_data.sql
--  Run AFTER 04_triggers.sql
--  Sequences start at 1 so IDs are: branch=1, staff=1&2,
--  customers=1&2, accounts=1,2,3, transactions=1,2,3,4
-- =============================================================

-- Branch (branch_id = 1)
INSERT INTO branches (branch_name, branch_code, address, city, state, phone, manager_name)
VALUES ('Viora Main Branch', 'VR001', 'Veritas University, Abuja', 'Abuja', 'FCT', '+234-812-000-0001', 'Dr. Emmanuel Okafor');
COMMIT;

-- Staff (staff_id = 1 and 2)
INSERT INTO bankstaff (first_name, last_name, email, role, branch_id, password_hash)
VALUES ('Ayam', 'Cemani', 'admin@viorabank.com', 'ADMIN', 1,
  'scrypt:32768:8:1$nqHCc7DPqtGEUtW9$486fc6cac3dc0716b07dcacdce873d8ac63ac0bc802b34aafe927a5ca97f2f214e59253c15b4dd38def3c54f196b82f63cef1bb5735e1669459b76db74533ad0');

INSERT INTO bankstaff (first_name, last_name, email, role, branch_id, password_hash)
VALUES ('John', 'Okafor', 'teller@viorabank.com', 'TELLER', 1,
  'scrypt:32768:8:1$eOgI2QMNEPQFvh5X$62496d0ca5ba93f7a7661477892600f6060f13d48cd26999de1b381459fd40e38c3fcf2d355cc2bec19c1f7ac93fea1eee3e18c56f0fbe1e1d753409d4448e82');
COMMIT;

-- Customers (customer_id = 1 and 2)
INSERT INTO customers (first_name, last_name, email, phone, address, date_of_birth, pin_hash)
VALUES ('Anointed', 'Rademene', 'anointed.rademene@email.com', '+234-810-111-2222',
  '15 University Road, Abuja', TO_DATE('1998-05-14','YYYY-MM-DD'),
  'scrypt:32768:8:1$2SEABPZE8L5N3KBN$423ff820acdf7574ee61a1814897538b9bd9047d70a7ecba9ce44d0734414e728fcbc3b0b1aab0053c84d1595cfc67bb3e2d7e1c6b60bc0c0cc4b75eb586b11f');

INSERT INTO customers (first_name, last_name, email, phone, address, date_of_birth, pin_hash)
VALUES ('Jemimah', 'Attah', 'jemimah.attah@email.com', '+234-803-555-6666',
  '22 Campus View Estate, Abuja', TO_DATE('2000-11-30','YYYY-MM-DD'),
  'scrypt:32768:8:1$2SEABPZE8L5N3KBN$423ff820acdf7574ee61a1814897538b9bd9047d70a7ecba9ce44d0734414e728fcbc3b0b1aab0053c84d1595cfc67bb3e2d7e1c6b60bc0c0cc4b75eb586b11f');
COMMIT;

-- Accounts — trigger auto-generates random 10-digit account numbers
-- account_id = 1 (Anointed SAV), 2 (Anointed CUR), 3 (Jemimah SAV)
INSERT INTO accounts (customer_id, account_number, account_type, balance, status, branch_id)
VALUES (1, 'AUTO', 'SAV', 25000.00, 'ACTIVE', 1);

INSERT INTO accounts (customer_id, account_number, account_type, balance, status, branch_id)
VALUES (1, 'AUTO', 'CUR', 150000.00, 'ACTIVE', 1);

INSERT INTO accounts (customer_id, account_number, account_type, balance, status, branch_id)
VALUES (2, 'AUTO', 'SAV', 50000.00, 'ACTIVE', 1);
COMMIT;

-- Transactions — account_ids 1, 2, 3
INSERT INTO transactions (account_id, transaction_type, amount, balance_after, description, transaction_date)
VALUES (1, 'DEP', 25000, 25000, 'Initial deposit', SYSDATE - 30);

INSERT INTO transactions (account_id, transaction_type, amount, balance_after, description, transaction_date)
VALUES (2, 'DEP', 200000, 200000, 'Initial deposit', SYSDATE - 30);

INSERT INTO transactions (account_id, transaction_type, amount, balance_after, description, transaction_date)
VALUES (2, 'WDR', 50000, 150000, 'Cash withdrawal', SYSDATE - 10);

INSERT INTO transactions (account_id, transaction_type, amount, balance_after, description, transaction_date)
VALUES (3, 'DEP', 50000, 50000, 'Initial deposit', SYSDATE - 20);
COMMIT;

-- Verify counts — all should be non-zero
SELECT 'BRANCHES'    AS tbl, COUNT(*) cnt FROM branches    UNION ALL
SELECT 'CUSTOMERS',           COUNT(*)     FROM customers   UNION ALL
SELECT 'BANKSTAFF',           COUNT(*)     FROM bankstaff   UNION ALL
SELECT 'ACCOUNTS',            COUNT(*)     FROM accounts    UNION ALL
SELECT 'TRANSACTIONS',        COUNT(*)     FROM transactions;

-- Show generated account numbers
SELECT account_id, customer_id, account_number, account_type, balance FROM accounts;