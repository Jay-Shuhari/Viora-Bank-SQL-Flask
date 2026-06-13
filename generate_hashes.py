from werkzeug.security import generate_password_hash

admin_hash  = generate_password_hash('Admin@1234')
teller_hash = generate_password_hash('Teller@1234')
pin_hash    = generate_password_hash('1234')

print("\n=== Copy these into SQLplus ===\n")
print(f"UPDATE bankstaff SET password_hash = '{admin_hash}' WHERE email = 'admin@viorabank.com';")
print(f"UPDATE bankstaff SET password_hash = '{teller_hash}' WHERE email = 'teller@viorabank.com';")
print(f"UPDATE customers  SET pin_hash = '{pin_hash}' WHERE email = 'john.doe@email.com';")
print(f"UPDATE customers  SET pin_hash = '{pin_hash}' WHERE email = 'amaka.obi@email.com';")
print("COMMIT;")
print("\n=== Test logins ===")
print("Admin:    admin@viorabank.com  / Admin@1234")
print("Teller:   teller@viorabank.com / Teller@1234")
print("Customer: john.doe@email.com  / PIN: 1234")
