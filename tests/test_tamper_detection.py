"""
Test script to demonstrate blockchain tamper detection
WARNING: This will modify your database to demonstrate tampering!
Only use this for testing/demonstration purposes.
"""

import pymysql
from backend.db_config import get_connection
import requests

BASE_URL = "http://127.0.0.1:5000"

def login():
    """Login as admin and get token"""
    response = requests.post(f"{BASE_URL}/login", json={
        "username": "admin",
        "password": "admin123"
    })
    
    if response.status_code == 200:
        return response.json()['token']
    return None

def verify_chain(token):
    """Verify blockchain integrity"""
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL}/verify-audit-chain", headers=headers)
    return response.json() if response.status_code == 200 else None

def get_middle_log():
    """Get a log from the middle of the chain"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) as total FROM audit_logs")
    total = cursor.fetchone()['total']
    
    middle_id = total // 2 if total > 2 else 2
    
    cursor.execute("SELECT * FROM audit_logs WHERE log_id = %s", (middle_id,))
    log = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    return dict(log) if log else None

def tamper_with_log(log_id):
    """Simulate tampering by modifying a log entry"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get current data
    cursor.execute("SELECT operation FROM audit_logs WHERE log_id = %s", (log_id,))
    current = cursor.fetchone()
    
    print(f"\n⚠️ SIMULATING TAMPERING...")
    print(f"   Target: Log ID {log_id}")
    print(f"   Current operation: {current['operation']}")
    
    # Modify the operation (this breaks the hash chain)
    new_operation = "TAMPERED_OPERATION"
    cursor.execute("UPDATE audit_logs SET operation = %s WHERE log_id = %s", 
                  (new_operation, log_id))
    
    conn.commit()
    cursor.close()
    conn.close()
    
    print(f"   Modified to: {new_operation}")
    print(f"   ✅ Tampering complete\n")
    
    return current['operation']

def restore_log(log_id, original_operation):
    """Restore the tampered log"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("UPDATE audit_logs SET operation = %s WHERE log_id = %s", 
                  (original_operation, log_id))
    
    conn.commit()
    cursor.close()
    conn.close()
    
    print(f"\n✅ Restored log {log_id} to original state\n")

def main():
    print("\n" + "="*70)
    print("🔬 BLOCKCHAIN TAMPER DETECTION TEST")
    print("="*70)
    
    # Login
    print("\n[1] Logging in...")
    token = login()
    if not token:
        print("❌ Login failed")
        return
    print("✅ Logged in successfully")
    
    # Verify original chain
    print("\n[2] Verifying original blockchain chain...")
    result = verify_chain(token)
    if result:
        print(f"   Status: {'✅ VALID' if result['valid'] else '❌ INVALID'}")
        print(f"   Total logs: {result['total_logs']}")
        print(f"   Verified: {result['verified_logs']}")
    
    # Get a middle log to tamper
    print("\n[3] Selecting log to tamper...")
    target_log = get_middle_log()
    if not target_log:
        print("❌ No logs found to tamper")
        return
    
    print(f"   Selected: Log ID {target_log['log_id']}")
    
    # Tamper with the log
    print("\n[4] Tampering with log...")
    original_operation = tamper_with_log(target_log['log_id'])
    
    # Verify chain after tampering
    print("[5] Verifying blockchain after tampering...")
    print("   This should detect the tampering!\n")
    result = verify_chain(token)
    
    if result:
        print("="*70)
        print(f"   Status: {'✅ VALID' if result['valid'] else '❌ COMPROMISED'}")
        print(f"   Message: {result['message']}")
        print(f"   Total logs: {result['total_logs']}")
        print(f"   Verified: {result['verified_logs']}")
        
        if result['broken_chains']:
            print(f"\n   🚨 TAMPERING DETECTED!")
            print(f"   Broken chains: {len(result['broken_chains'])}")
            for broken in result['broken_chains']:
                print(f"\n   - Log ID: {broken['log_id']}")
                print(f"     Issue: {broken['message']}")
        print("="*70)
    
    # Ask to restore
    print("\n[6] Restoration...")
    restore = input("   Restore tampered log to original? (yes/no): ").lower()
    
    if restore == 'yes':
        restore_log(target_log['log_id'], original_operation)
        
        print("[7] Verifying blockchain after restoration...")
        result = verify_chain(token)
        if result:
            print(f"   Status: {'✅ VALID' if result['valid'] else '❌ INVALID'}")
            print(f"   Verified: {result['verified_logs']}/{result['total_logs']}")
    else:
        print("\n   ⚠️ Log remains tampered. Run this script again to restore.")
    
    print("\n✅ Test completed!\n")

if __name__ == "__main__":
    main()
