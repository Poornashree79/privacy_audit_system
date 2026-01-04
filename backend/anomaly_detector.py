"""
Anomaly Detection System
Detects suspicious patterns and flags potential security issues
"""
from .db_config import get_connection
from datetime import datetime, timedelta
import json

class AnomalyDetector:
    """
    Detects various types of anomalies in user behavior and system access
    """
    
    # Thresholds for anomaly detection
    FAILED_LOGIN_THRESHOLD = 3  # Failed attempts before flagging
    RAPID_QUERY_THRESHOLD = 20  # Queries in rapid_query_window
    RAPID_QUERY_WINDOW = 60  # seconds
    UNUSUAL_HOUR_START = 22  # 10 PM
    UNUSUAL_HOUR_END = 6  # 6 AM
    
    @staticmethod
    def check_failed_logins(user_id, failed_attempts):
        """
        Check if user has exceeded failed login threshold
        
        Args:
            user_id: User ID to check
            failed_attempts: Number of recent failed attempts
        
        Returns:
            tuple: (is_anomaly, severity, description)
        """
        if failed_attempts >= AnomalyDetector.FAILED_LOGIN_THRESHOLD:
            if failed_attempts >= 5:
                severity = 'HIGH'
                description = f'Critical: {failed_attempts} consecutive failed login attempts detected'
            else:
                severity = 'MEDIUM'
                description = f'Warning: {failed_attempts} failed login attempts detected'
            
            return True, severity, description
        
        return False, None, None
    
    @staticmethod
    def check_unusual_access_time(timestamp=None):
        """
        Check if access is happening during unusual hours
        
        Args:
            timestamp: Datetime object (defaults to now)
        
        Returns:
            tuple: (is_anomaly, severity, description)
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        hour = timestamp.hour
        
        # Check if access is between 10 PM and 6 AM
        if hour >= AnomalyDetector.UNUSUAL_HOUR_START or hour < AnomalyDetector.UNUSUAL_HOUR_END:
            description = f'Access detected during unusual hours: {timestamp.strftime("%Y-%m-%d %H:%M:%S")}'
            return True, 'LOW', description
        
        return False, None, None
    
    @staticmethod
    def check_rapid_queries(user_id, time_window_seconds=60):
        """
        Check if user is making too many queries in a short time
        
        Args:
            user_id: User ID to check
            time_window_seconds: Time window to check (default 60 seconds)
        
        Returns:
            tuple: (is_anomaly, severity, description, query_count)
        """
        try:
            conn = get_connection()
            cursor = conn.cursor()
            
            # Get query count in last N seconds
            time_threshold = datetime.now() - timedelta(seconds=time_window_seconds)
            
            cursor.execute("""
                SELECT COUNT(*) as query_count
                FROM audit_logs
                WHERE user_id = %s
                AND timestamp >= %s
                AND operation IN ('SELECT', 'INSERT', 'UPDATE', 'DELETE')
            """, (user_id, time_threshold))
            
            result = cursor.fetchone()
            cursor.close()
            conn.close()
            
            query_count = result['query_count'] if result else 0
            
            if query_count >= AnomalyDetector.RAPID_QUERY_THRESHOLD:
                if query_count >= 50:
                    severity = 'CRITICAL'
                elif query_count >= 30:
                    severity = 'HIGH'
                else:
                    severity = 'MEDIUM'
                
                description = f'Rapid query pattern detected: {query_count} queries in {time_window_seconds} seconds'
                return True, severity, description, query_count
            
            return False, None, None, query_count
            
        except Exception as e:
            print(f"Error checking rapid queries: {e}")
            return False, None, None, 0
    
    @staticmethod
    def check_suspicious_data_access(user_id, role_id, accessed_table):
        """
        Check if user is accessing data outside their normal scope
        
        Args:
            user_id: User ID
            role_id: User's role ID
            accessed_table: Table being accessed
        
        Returns:
            tuple: (is_anomaly, severity, description)
        """
        # Define normal access patterns by role
        role_access_patterns = {
            1: ['users', 'audit_logs', 'departments', 'roles', 'anomaly_detections'],  # Full admin
            2: ['users', 'departments'],  # Dept admin
            3: ['users']  # Regular user
        }
        
        allowed_tables = role_access_patterns.get(role_id, [])
        
        if accessed_table not in allowed_tables:
            description = f'User with role {role_id} attempting to access restricted table: {accessed_table}'
            return True, 'HIGH', description
        
        return False, None, None
    
    @staticmethod
    def detect_mass_data_export(user_id, row_count, time_window_seconds=300):
        """
        Detect potential mass data export attempts
        
        Args:
            user_id: User ID
            row_count: Number of rows in current query
            time_window_seconds: Time window to check (default 5 minutes)
        
        Returns:
            tuple: (is_anomaly, severity, description)
        """
        try:
            if row_count > 100:  # Large single query
                description = f'Large data export detected: {row_count} rows in single query'
                return True, 'MEDIUM', description
            
            # Check cumulative exports in time window
            conn = get_connection()
            cursor = conn.cursor()
            
            time_threshold = datetime.now() - timedelta(seconds=time_window_seconds)
            
            cursor.execute("""
                SELECT COUNT(*) as select_count
                FROM audit_logs
                WHERE user_id = %s
                AND timestamp >= %s
                AND operation = 'SELECT'
            """, (user_id, time_threshold))
            
            result = cursor.fetchone()
            cursor.close()
            conn.close()
            
            select_count = result['select_count'] if result else 0
            
            if select_count >= 10:  # Many SELECT queries
                description = f'Multiple data exports detected: {select_count} SELECT queries in {time_window_seconds} seconds'
                return True, 'HIGH', description
            
            return False, None, None
            
        except Exception as e:
            print(f"Error detecting mass export: {e}")
            return False, None, None
    
    @staticmethod
    def log_anomaly(user_id, anomaly_type, severity, description):
        """
        Log detected anomaly to database
        
        Args:
            user_id: User ID associated with anomaly
            anomaly_type: Type of anomaly
            severity: Severity level
            description: Description of anomaly
        
        Returns:
            anomaly_id of inserted record
        """
        try:
            conn = get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO anomaly_detections (user_id, anomaly_type, severity, description)
                VALUES (%s, %s, %s, %s)
            """, (user_id, anomaly_type, severity, description))
            
            conn.commit()
            anomaly_id = cursor.lastrowid
            
            cursor.close()
            conn.close()
            
            return anomaly_id
            
        except Exception as e:
            print(f"Error logging anomaly: {e}")
            return None
    
    @staticmethod
    def get_user_anomalies(user_id, resolved=False):
        """
        Get anomalies for a specific user
        
        Args:
            user_id: User ID
            resolved: Whether to include resolved anomalies
        
        Returns:
            List of anomalies
        """
        try:
            conn = get_connection()
            cursor = conn.cursor()
            
            query = "SELECT * FROM anomaly_detections WHERE user_id = %s"
            params = [user_id]
            
            if not resolved:
                query += " AND resolved = FALSE"
            
            query += " ORDER BY detected_at DESC"
            
            cursor.execute(query, tuple(params))
            anomalies = cursor.fetchall()
            
            cursor.close()
            conn.close()
            
            return [dict(a) for a in anomalies]
            
        except Exception as e:
            print(f"Error getting user anomalies: {e}")
            return []
    
    @staticmethod
    def get_all_anomalies(resolved=False, limit=100):
        """
        Get all anomalies in the system
        
        Args:
            resolved: Whether to include resolved anomalies
            limit: Maximum number of anomalies to return
        
        Returns:
            List of anomalies
        """
        try:
            conn = get_connection()
            cursor = conn.cursor()
            
            query = "SELECT * FROM anomaly_detections"
            
            if not resolved:
                query += " WHERE resolved = FALSE"
            
            query += " ORDER BY detected_at DESC LIMIT %s"
            
            cursor.execute(query, (limit,))
            anomalies = cursor.fetchall()
            
            cursor.close()
            conn.close()
            
            return [dict(a) for a in anomalies]
            
        except Exception as e:
            print(f"Error getting anomalies: {e}")
            return []
    
    @staticmethod
    def resolve_anomaly(anomaly_id, resolved_by_user_id):
        """
        Mark an anomaly as resolved
        
        Args:
            anomaly_id: Anomaly ID to resolve
            resolved_by_user_id: User ID who resolved it
        
        Returns:
            Boolean success status
        """
        try:
            conn = get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE anomaly_detections
                SET resolved = TRUE, resolved_at = NOW(), resolved_by = %s
                WHERE anomaly_id = %s
            """, (resolved_by_user_id, anomaly_id))
            
            conn.commit()
            success = cursor.rowcount > 0
            
            cursor.close()
            conn.close()
            
            return success
            
        except Exception as e:
            print(f"Error resolving anomaly: {e}")
            return False
    
    @staticmethod
    def analyze_user_behavior(user_id):
        """
        Comprehensive analysis of user behavior
        
        Args:
            user_id: User ID to analyze
        
        Returns:
            Dictionary with analysis results
        """
        try:
            conn = get_connection()
            cursor = conn.cursor()
            
            # Get user info
            cursor.execute("SELECT username, role_id, failed_login_attempts FROM users WHERE user_id = %s", (user_id,))
            user = cursor.fetchone()
            
            if not user:
                return {'error': 'User not found'}
            
            user = dict(user)
            
            # Get activity stats
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_actions,
                    COUNT(CASE WHEN operation = 'SELECT' THEN 1 END) as select_count,
                    COUNT(CASE WHEN operation = 'INSERT' THEN 1 END) as insert_count,
                    COUNT(CASE WHEN operation = 'UPDATE' THEN 1 END) as update_count,
                    COUNT(CASE WHEN operation = 'DELETE' THEN 1 END) as delete_count,
                    COUNT(CASE WHEN is_anomaly = TRUE THEN 1 END) as anomalous_actions,
                    MIN(timestamp) as first_action,
                    MAX(timestamp) as last_action
                FROM audit_logs
                WHERE user_id = %s
            """, (user_id,))
            
            stats = dict(cursor.fetchone())
            
            # Get recent anomalies
            cursor.execute("""
                SELECT anomaly_type, severity, description, detected_at
                FROM anomaly_detections
                WHERE user_id = %s AND resolved = FALSE
                ORDER BY detected_at DESC
                LIMIT 5
            """, (user_id,))
            
            recent_anomalies = [dict(a) for a in cursor.fetchall()]
            
            cursor.close()
            conn.close()
            
            # Calculate risk score (0-100)
            risk_score = 0
            risk_factors = []
            
            if user['failed_login_attempts'] >= 3:
                risk_score += 25
                risk_factors.append(f"Multiple failed logins: {user['failed_login_attempts']}")
            
            if stats['anomalous_actions'] > 0:
                risk_score += min(stats['anomalous_actions'] * 10, 30)
                risk_factors.append(f"Anomalous actions detected: {stats['anomalous_actions']}")
            
            if len(recent_anomalies) > 0:
                risk_score += len(recent_anomalies) * 15
                risk_factors.append(f"Unresolved anomalies: {len(recent_anomalies)}")
            
            risk_score = min(risk_score, 100)
            
            # Determine risk level
            if risk_score >= 70:
                risk_level = 'CRITICAL'
            elif risk_score >= 50:
                risk_level = 'HIGH'
            elif risk_score >= 30:
                risk_level = 'MEDIUM'
            else:
                risk_level = 'LOW'
            
            return {
                'user_id': user_id,
                'username': user['username'],
                'role_id': user['role_id'],
                'activity_stats': stats,
                'recent_anomalies': recent_anomalies,
                'risk_assessment': {
                    'risk_score': risk_score,
                    'risk_level': risk_level,
                    'risk_factors': risk_factors
                }
            }
            
        except Exception as e:
            print(f"Error analyzing user behavior: {e}")
            return {'error': str(e)}

# Test the anomaly detector
if __name__ == "__main__":
    print("Testing Anomaly Detector...")
    
    # Test failed login check
    is_anomaly, severity, desc = AnomalyDetector.check_failed_logins(1, 4)
    print(f"Failed Login Test: {is_anomaly} - {severity} - {desc}")
    
    # Test unusual time check
    is_anomaly, severity, desc = AnomalyDetector.check_unusual_access_time(datetime(2025, 1, 1, 23, 30))
    print(f"Unusual Time Test: {is_anomaly} - {severity} - {desc}")
