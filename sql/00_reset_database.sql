-- =============================================================
--  VIORA BANK — 00_reset.sql
--  Run this FIRST. Drops everything safely.
-- =============================================================
SET SERVEROUTPUT ON;

BEGIN
  FOR t IN (
    SELECT table_name FROM user_tables
    WHERE table_name IN (
      'AUDIT_LOGS','LOANS','TRANSFERS','TRANSACTIONS',
      'ACCOUNTS','BANKSTAFF','CUSTOMERS','BRANCHES'
    )
  ) LOOP
    BEGIN
      EXECUTE IMMEDIATE 'DROP TABLE "' || t.table_name || '" CASCADE CONSTRAINTS PURGE';
      DBMS_OUTPUT.PUT_LINE('Dropped table: ' || t.table_name);
    EXCEPTION WHEN OTHERS THEN
      DBMS_OUTPUT.PUT_LINE('Failed table: ' || t.table_name || ' | ' || SQLERRM);
    END;
  END LOOP;
END;
/

BEGIN
  FOR s IN (
    SELECT sequence_name FROM user_sequences
    WHERE sequence_name IN (
      'BRANCHES_SEQ','CUSTOMERS_SEQ','STAFF_SEQ','ACCOUNTS_SEQ',
      'TRANSACTIONS_SEQ','TRANSFERS_SEQ','LOANS_SEQ','AUDIT_SEQ'
    )
  ) LOOP
    BEGIN
      EXECUTE IMMEDIATE 'DROP SEQUENCE "' || s.sequence_name || '"';
      DBMS_OUTPUT.PUT_LINE('Dropped sequence: ' || s.sequence_name);
    EXCEPTION WHEN OTHERS THEN
      DBMS_OUTPUT.PUT_LINE('Failed sequence: ' || s.sequence_name || ' | ' || SQLERRM);
    END;
  END LOOP;
END;
/

BEGIN
  FOR p IN (
    SELECT object_name FROM user_objects
    WHERE object_type = 'PROCEDURE'
    AND object_name IN ('SP_DEPOSIT','SP_WITHDRAW','SP_TRANSFER','SP_LOAN_DISBURSE')
  ) LOOP
    BEGIN
      EXECUTE IMMEDIATE 'DROP PROCEDURE "' || p.object_name || '"';
      DBMS_OUTPUT.PUT_LINE('Dropped procedure: ' || p.object_name);
    EXCEPTION WHEN OTHERS THEN
      DBMS_OUTPUT.PUT_LINE('Failed procedure: ' || p.object_name || ' | ' || SQLERRM);
    END;
  END LOOP;
END;
/

BEGIN
  FOR tr IN (
    SELECT trigger_name FROM user_triggers
    WHERE trigger_name IN (
      'TRG_BRANCHES_ID','TRG_CUSTOMERS_ID','TRG_STAFF_ID',
      'TRG_ACCOUNTS_ID','TRG_TRANSACTIONS_ID','TRG_TRANSFERS_ID',
      'TRG_LOANS_ID','TRG_AUDIT_ID','TRG_ACCOUNTS_AUDIT',
      'TRG_CUSTOMERS_AUDIT','TRG_TRANSACTIONS_LOCK',
      'TRG_ACCOUNT_NUMBER','TRG_ESCALATE_FAILED_LOGINS'
    )
  ) LOOP
    BEGIN
      EXECUTE IMMEDIATE 'DROP TRIGGER "' || tr.trigger_name || '"';
      DBMS_OUTPUT.PUT_LINE('Dropped trigger: ' || tr.trigger_name);
    EXCEPTION WHEN OTHERS THEN
      DBMS_OUTPUT.PUT_LINE('Failed trigger: ' || tr.trigger_name || ' | ' || SQLERRM);
    END;
  END LOOP;
END;
/

SELECT 'TABLES REMAINING'     AS check_item, COUNT(*) AS count FROM user_tables
  WHERE table_name IN ('AUDIT_LOGS','LOANS','TRANSFERS','TRANSACTIONS','ACCOUNTS','BANKSTAFF','CUSTOMERS','BRANCHES')
UNION ALL
SELECT 'SEQUENCES REMAINING', COUNT(*) FROM user_sequences
  WHERE sequence_name IN ('BRANCHES_SEQ','CUSTOMERS_SEQ','STAFF_SEQ','ACCOUNTS_SEQ','TRANSACTIONS_SEQ','TRANSFERS_SEQ','LOANS_SEQ','AUDIT_SEQ')
UNION ALL
SELECT 'PROCEDURES REMAINING', COUNT(*) FROM user_objects
  WHERE object_type = 'PROCEDURE'
  AND object_name IN ('SP_DEPOSIT','SP_WITHDRAW','SP_TRANSFER','SP_LOAN_DISBURSE');
-- All 3 counts should be 0 before proceeding