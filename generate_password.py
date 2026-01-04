"""
Generate password hashes for sample users
Run this to get the correct password hashes for schema.sql
"""
from werkzeug.security import generate_password_hash

# Default password for all sample users: 'admin123'
password = 'admin123'

hash1 = generate_password_hash(password)

print("=" * 60)
print("PASSWORD HASHES FOR SAMPLE USERS")
print("=" * 60)
print(f"Password: {password}")
print(f"\nHash: {hash1}")
print("\nUse this hash for all sample users in schema.sql")
print("=" * 60)
