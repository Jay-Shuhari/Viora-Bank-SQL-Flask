-- =============================================================
--  VIORA BANK — 02_indexes.sql
--  Run AFTER 01_create_tables.sql
-- =============================================================

CREATE INDEX idx_accounts_customer      ON accounts(customer_id);
CREATE INDEX idx_accounts_status        ON accounts(status);
CREATE INDEX idx_transactions_acct_date ON transactions(account_id, transaction_date);
CREATE INDEX idx_transactions_date      ON transactions(transaction_date);
CREATE INDEX idx_transfers_from         ON transfers(from_account_id, transfer_date);
CREATE INDEX idx_transfers_to           ON transfers(to_account_id, transfer_date);
CREATE INDEX idx_loans_customer         ON loans(customer_id);
CREATE INDEX idx_loans_status           ON loans(status);
CREATE INDEX idx_audit_date             ON audit_logs(log_date);
CREATE INDEX idx_audit_type             ON audit_logs(action_type, status);

SELECT index_name, table_name FROM user_indexes
WHERE table_name IN ('ACCOUNTS','TRANSACTIONS','TRANSFERS','LOANS','AUDIT_LOGS')
ORDER BY table_name, index_name;