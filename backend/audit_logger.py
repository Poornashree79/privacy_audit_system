from .db_config import get_connection
from .mongo_config import store_audit_metadata, store_query_log
import json
import hashlib
from datetime import datetime

def calculate_hash(data):
    """
    Calculate SHA-256 hash of data for blockchain-style logging
    
    Args:
        data: Data to hash (string or dict)
    
    Returns:
        SHA-256 hash string
    """
    if isinstance(data, dict):
        data = json.dumps(data, sort_keys=True)
    
    return hashlib.sha256(data.encode()).hexdigest()

def get_last_log_hash():
    """
    Get the hash of the most recent audit log entry
    Creates a chain of logs for tamper-proof auditing
    
    Returns:
        Hash string of last log entry, or genesis hash if no logs exist
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT current_hash FROM audit_logs ORDER BY log_id DESC LIMIT 1")
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if result and result['current_hash']:
            return result['current_hash']
        else:
            # Genesis hash for first log entry
            return calculate_hash("GENESIS_BLOCK_PRIVACY_AUDIT_2025")
    except Exception as e:
        print(f"Error getting last hash: {e}")
        return calculate_hash("GENESIS_BLOCK_PRIVACY_AUDIT_2025")

def log_action(user_id, username, operation, table_name, row_id, old_data=None, new_data=None, 
               ip_address=None, user_agent=None, is_anomaly=False, anomaly_reason=None):
    """
    Log action to MySQL with blockchain-style hash chaining and MongoDB metadata
    
    Args:
        user_id: ID of user performing action
        username: Username of user
        operation: Type of operation (SELECT, INSERT, UPDATE, DELETE, LOGIN, LOGOUT)
        table_name: Name of table affected
        row_id: ID of row affected (if applicable)
        old_data: Data before change (dict)
        new_data: Data after change (dict)
        ip_address: IP address of user
        user_agent: Browser/client user agent
        is_anomaly: Whether this action is flagged as anomalous
        anomaly_reason: Reason for anomaly flag
    
    Returns:
        log_id of inserted record
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Get previous hash for blockchain chain
        previous_hash = get_last_log_hash()
        
        # Create data string for current hash
        current_data = {
            'user_id': user_id,
            'username': username,
            'operation': operation,
            'table_name': table_name,
            'row_id': row_id,
            'timestamp': datetime.utcnow().isoformat(),
            'previous_hash': previous_hash
        }
        
        # Calculate current hash
        current_hash = calculate_hash(current_data)
        
        # Helper function to convert datetime objects to strings
        def serialize_data(data):
            if not data:
                return None
            if isinstance(data, dict):
                result = {}
                for key, value in data.items():
                    if isinstance(value, datetime):
                        result[key] = value.isoformat()
                    elif value is None:
                        result[key] = None
                    else:
                        result[key] = str(value) if not isinstance(value, (str, int, float, bool)) else value
                return json.dumps(result)
            return json.dumps(data)
        
        # Insert into MySQL audit_logs
        cursor.execute("""
            INSERT INTO audit_logs(
                user_id, username, operation, table_name, row_id, 
                old_data, new_data, ip_address, user_agent,
                previous_hash, current_hash, is_anomaly, anomaly_reason
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            user_id,
            username,
            operation,
            table_name,
            row_id,
            serialize_data(old_data),
            serialize_data(new_data),
            ip_address,
            user_agent,
            previous_hash,
            current_hash,
            is_anomaly,
            anomaly_reason
        ))
        
        conn.commit()
        log_id = cursor.lastrowid
        
        cursor.close()
        conn.close()
        
        # Store detailed metadata in MongoDB (non-blocking)
        try:
            metadata = {
                'operation_details': {
                    'table': table_name,
                    'row_id': row_id,
                    'affected_fields': list(new_data.keys()) if new_data else []
                },
                'hash_chain': {
                    'previous_hash': previous_hash,
                    'current_hash': current_hash
                },
                'client_info': {
                    'ip_address': ip_address,
                    'user_agent': user_agent
                },
                'anomaly_info': {
                    'is_anomaly': is_anomaly,
                    'reason': anomaly_reason
                }
            }
            
            store_audit_metadata(log_id, user_id, operation, metadata)
        except Exception as mongo_error:
            # Don't fail the entire operation if MongoDB is down
            print(f"MongoDB logging failed (non-critical): {mongo_error}")
        
        return log_id
        
    except Exception as e:
        print(f"Error logging action: {e}")
        raise

def verify_audit_chain(start_log_id=None, end_log_id=None):
    """
    Verify the integrity of the audit log blockchain chain
    Checks if any logs have been tampered with
    
    Args:
        start_log_id: Starting log ID (optional, defaults to first log)
        end_log_id: Ending log ID (optional, defaults to last log)
    
    Returns:
        dict with verification results
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Build query
        query = "SELECT log_id, user_id, username, operation, table_name, row_id, " \
                "timestamp, previous_hash, current_hash FROM audit_logs "
        
        conditions = []
        params = []
        
        if start_log_id:
            conditions.append("log_id >= %s")
            params.append(start_log_id)
        
        if end_log_id:
            conditions.append("log_id <= %s")
            params.append(end_log_id)
        
        if conditions:
            query += "WHERE " + " AND ".join(conditions) + " "
        
        query += "ORDER BY log_id ASC"
        
        cursor.execute(query, tuple(params))
        logs = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        if not logs:
            return {
                'valid': True,
                'message': 'No logs to verify',
                'total_logs': 0,
                'verified_logs': 0,
                'broken_chains': []
            }
        
        broken_chains = []
        verified_count = 0
        
        for i, log in enumerate(logs):
            log = dict(log)
            
            # Skip first log (genesis)
            if i == 0:
                verified_count += 1
                continue
            
            previous_log = dict(logs[i - 1])
            
            # Check if current log's previous_hash matches previous log's current_hash
            if log['previous_hash'] != previous_log['current_hash']:
                broken_chains.append({
                    'log_id': log['log_id'],
                    'expected_previous_hash': previous_log['current_hash'],
                    'actual_previous_hash': log['previous_hash'],
                    'message': 'Hash chain broken - possible tampering detected!'
                })
            else:
                # Verify current hash
                current_data = {
                    'user_id': log['user_id'],
                    'username': log['username'],
                    'operation': log['operation'],
                    'table_name': log['table_name'],
                    'row_id': log['row_id'],
                    'timestamp': log['timestamp'].isoformat() if hasattr(log['timestamp'], 'isoformat') else str(log['timestamp']),
                    'previous_hash': log['previous_hash']
                }
                
                expected_hash = calculate_hash(current_data)
                
                if expected_hash != log['current_hash']:
                    broken_chains.append({
                        'log_id': log['log_id'],
                        'expected_hash': expected_hash,
                        'actual_hash': log['current_hash'],
                        'message': 'Hash mismatch - log has been modified!'
                    })
                else:
                    verified_count += 1
        
        return {
            'valid': len(broken_chains) == 0,
            'message': 'Audit chain is valid' if len(broken_chains) == 0 else 'Audit chain has been compromised!',
            'total_logs': len(logs),
            'verified_logs': verified_count,
            'broken_chains': broken_chains
        }
        
    except Exception as e:
        return {
            'valid': False,
            'message': f'Error verifying chain: {str(e)}',
            'total_logs': 0,
            'verified_logs': 0,
            'broken_chains': []
        }
