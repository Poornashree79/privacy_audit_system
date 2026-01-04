"""
Quick Start Script for Data Privacy Audit DBMS
This script helps verify and initialize the system
"""
import sys
from backend.db_config import get_connection
from backend.mongo_config import get_mongo_connection, initialize_mongodb
from werkzeug.security import generate_password_hash

def check_mysql():
    """Check MySQL connection"""
    print("\n" + "="*60)
    print("CHECKING MYSQL CONNECTION...")
    print("="*60)
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT VERSION()")
        version = cursor.fetchone()
        cursor.close()
        conn.close()
        print("✅ MySQL Connected Successfully!")
        print(f"   Version: {version}")
        return True
    except Exception as e:
        print(f"❌ MySQL Connection Failed!")
        print(f"   Error: {e}")
        print("\n   Solutions:")
        print("   1. Start XAMPP and ensure MySQL is running")
        print("   2. Check db_config.py has correct settings")
        print("   3. Ensure port 3306 is not blocked")
        return False

def check_mongodb():
    """Check MongoDB connection"""
    print("\n" + "="*60)
    print("CHECKING MONGODB CONNECTION...")
    print("="*60)
    try:
        db = get_mongo_connection()
        if db:
            print("✅ MongoDB Connected Successfully!")
            initialize_mongodb()
            return True
        else:
            print("❌ MongoDB Connection Failed!")
            print("\n   Solutions:")
            print("   1. Install MongoDB Community Edition")
            print("   2. Start MongoDB service: net start MongoDB")
            print("   3. Check port 27017 is available")
            return False
    except Exception as e:
        print(f"❌ MongoDB Connection Failed!")
        print(f"   Error: {e}")
        return False

def check_database_schema():
    """Check if required tables exist"""
    print("\n" + "="*60)
    print("CHECKING DATABASE SCHEMA...")
    print("="*60)
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        required_tables = ['roles', 'departments', 'users', 'audit_logs', 'anomaly_detections']
        existing_tables = []
        missing_tables = []
        
        for table in required_tables:
            cursor.execute(f"SHOW TABLES LIKE '{table}'")
            if cursor.fetchone():
                existing_tables.append(table)
            else:
                missing_tables.append(table)
        
        cursor.close()
        conn.close()
        
        if missing_tables:
            print(f"❌ Missing Tables: {', '.join(missing_tables)}")
            print("\n   Solution:")
            print("   1. Open phpMyAdmin")
            print("   2. Select 'privacy_audit' database")
            print("   3. Go to SQL tab")
            print("   4. Copy contents of schema.sql and execute")
            return False
        else:
            print(f"✅ All Required Tables Exist!")
            for table in existing_tables:
                print(f"   - {table}")
            return True
            
    except Exception as e:
        print(f"❌ Schema Check Failed!")
        print(f"   Error: {e}")
        return False

def check_sample_data():
    """Check if sample data exists"""
    print("\n" + "="*60)
    print("CHECKING SAMPLE DATA...")
    print("="*60)
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) as count FROM roles")
        roles_count = cursor.fetchone()['count']
        
        cursor.execute("SELECT COUNT(*) as count FROM departments")
        depts_count = cursor.fetchone()['count']
        
        cursor.execute("SELECT COUNT(*) as count FROM users")
        users_count = cursor.fetchone()['count']
        
        cursor.close()
        conn.close()
        
        print(f"   Roles: {roles_count}")
        print(f"   Departments: {depts_count}")
        print(f"   Users: {users_count}")
        
        if roles_count == 0 or depts_count == 0 or users_count == 0:
            print("\n❌ Sample Data Missing!")
            print("   Run schema.sql to insert sample data")
            return False
        else:
            print("\n✅ Sample Data Loaded!")
            return True
            
    except Exception as e:
        print(f"❌ Sample Data Check Failed!")
        print(f"   Error: {e}")
        return False

def generate_test_password():
    """Generate password hash for testing"""
    print("\n" + "="*60)
    print("PASSWORD GENERATOR")
    print("="*60)
    password = "admin123"
    password_hash = generate_password_hash(password)
    
    print(f"\nDefault Password: {password}")
    print(f"\nGenerated Hash:\n{password_hash}")
    print("\n⚠️  IMPORTANT: Update the 'password_hash' field in the users table")
    print("   with this hash for all sample users to enable login.")
    print("\nSQL Command:")
    print(f"UPDATE users SET password_hash = '{password_hash}';")
    
    return password_hash

def main():
    """Main setup verification"""
    print("\n")
    print("╔" + "="*58 + "╗")
    print("║" + " "*10 + "DATA PRIVACY AUDIT DBMS - SETUP CHECKER" + " "*8 + "║")
    print("╚" + "="*58 + "╝")
    
    # Check MySQL
    mysql_ok = check_mysql()
    
    # Check MongoDB
    mongodb_ok = check_mongodb()
    
    if not mysql_ok:
        print("\n" + "⚠️ "*20)
        print("MYSQL IS NOT RUNNING!")
        print("Please start XAMPP and MySQL service before continuing.")
        print("⚠️ "*20)
        sys.exit(1)
    
    # Check schema
    schema_ok = check_database_schema()
    
    if not schema_ok:
        print("\n" + "⚠️ "*20)
        print("DATABASE SCHEMA NOT FOUND!")
        print("Please run schema.sql in phpMyAdmin.")
        print("⚠️ "*20)
        sys.exit(1)
    
    # Check sample data
    data_ok = check_sample_data()
    
    # Generate password
    print()
    generate_test_password()
    
    # Final summary
    print("\n" + "="*60)
    print("SETUP SUMMARY")
    print("="*60)
    print(f"MySQL:       {'✅ Connected' if mysql_ok else '❌ Failed'}")
    print(f"MongoDB:     {'✅ Connected' if mongodb_ok else '⚠️  Optional (recommended)'}")
    print(f"Schema:      {'✅ Loaded' if schema_ok else '❌ Missing'}")
    print(f"Sample Data: {'✅ Loaded' if data_ok else '⚠️  Missing'}")
    print("="*60)
    
    if mysql_ok and schema_ok:
        print("\n🎉 SYSTEM IS READY!")
        print("\nNext Steps:")
        print("1. Update user passwords in MySQL (see hash above)")
        print("2. Run: python app.py")
        print("3. Open: http://localhost:5000")
        print("4. Login with: admin / admin123")
    else:
        print("\n❌ SETUP INCOMPLETE!")
        print("Please fix the issues above before running the application.")
    
    print()

if __name__ == "__main__":
    main()
