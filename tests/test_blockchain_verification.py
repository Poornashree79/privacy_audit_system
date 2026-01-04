"""
Test script to verify blockchain integrity
Demonstrates both successful verification and tamper detection
"""

import requests
import json

BASE_URL = "http://127.0.0.1:5000"

def login():
    """Login as admin and get token"""
    response = requests.post(f"{BASE_URL}/login", json={
        "username": "admin",
        "password": "admin123"
    })
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Logged in as: {data['username']}")
        print(f"🎫 Token: {data['token'][:30]}...")
        return data['token']
    else:
        print(f"❌ Login failed: {response.text}")
        return None

def verify_chain(token, start_id=None, end_id=None):
    """Verify blockchain integrity"""
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    params = {}
    if start_id:
        params['start_log_id'] = start_id
    if end_id:
        params['end_log_id'] = end_id
    
    response = requests.get(f"{BASE_URL}/verify-audit-chain", 
                           headers=headers, 
                           params=params)
    
    if response.status_code == 200:
        result = response.json()
        print("\n" + "="*60)
        print("🔐 BLOCKCHAIN VERIFICATION RESULT")
        print("="*60)
        print(f"Status: {'✅ VALID' if result['valid'] else '❌ COMPROMISED'}")
        print(f"Message: {result['message']}")
        print(f"Total Logs: {result['total_logs']}")
        print(f"Verified Logs: {result['verified_logs']}")
        
        if result['broken_chains']:
            print(f"\n⚠️ BROKEN CHAINS DETECTED: {len(result['broken_chains'])}")
            for i, broken in enumerate(result['broken_chains'], 1):
                print(f"\n  [{i}] Log ID: {broken['log_id']}")
                print(f"      Message: {broken['message']}")
                if 'expected_previous_hash' in broken:
                    print(f"      Expected: {broken['expected_previous_hash'][:16]}...")
                    print(f"      Actual: {broken['actual_previous_hash'][:16]}...")
        else:
            print("\n✅ All hashes verified successfully!")
        
        print("="*60 + "\n")
        return result
    else:
        print(f"❌ Verification failed: {response.text}")
        return None

def get_audit_logs(token):
    """Get recent audit logs"""
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    response = requests.get(f"{BASE_URL}/auditlogs", headers=headers)
    
    if response.status_code == 200:
        logs = response.json()
        print(f"\n📋 Recent Audit Logs: {len(logs)} entries")
        
        if logs:
            print("\nFirst 3 entries:")
            for i, log in enumerate(logs[:3], 1):
                print(f"\n  [{i}] Log ID: {log['log_id']}")
                print(f"      Operation: {log['operation']} on {log['table_name']}")
                print(f"      User: {log['username']}")
                print(f"      Prev Hash: {log['previous_hash'][:16]}...")
                print(f"      Curr Hash: {log['current_hash'][:16]}...")
        
        return logs
    else:
        print(f"❌ Failed to get logs: {response.text}")
        return []

def main():
    print("\n🔬 BLOCKCHAIN VERIFICATION TEST")
    print("="*60)
    
    # Step 1: Login
    print("\n[Step 1] Logging in...")
    token = login()
    
    if not token:
        print("❌ Cannot proceed without token")
        return
    
    # Step 2: Get audit logs
    print("\n[Step 2] Fetching audit logs...")
    logs = get_audit_logs(token)
    
    # Step 3: Verify full chain
    print("\n[Step 3] Verifying full blockchain chain...")
    verify_chain(token)
    
    # Step 4: Verify specific range (if logs exist)
    if len(logs) >= 10:
        print(f"\n[Step 4] Verifying logs 1-10...")
        verify_chain(token, start_id=1, end_id=10)
    
    print("\n✅ Test completed!\n")

if __name__ == "__main__":
    main()
