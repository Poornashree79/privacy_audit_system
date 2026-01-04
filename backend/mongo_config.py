"""
MongoDB Configuration for Audit Metadata Storage
This stores detailed audit logs, query logs, and unstructured metadata
"""
from pymongo import MongoClient
from datetime import datetime
import json
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# MongoDB Connection Settings
MONGO_HOST = os.getenv("MONGO_HOST", "localhost")
MONGO_PORT = int(os.getenv("MONGO_PORT", 27017))
MONGO_DB = os.getenv("MONGO_DB", "privacy_audit_metadata")

def get_mongo_connection():
    """
    Get MongoDB connection
    Returns MongoDB database instance
    """
    try:
        client = MongoClient(
            host=MONGO_HOST,
            port=MONGO_PORT,
            serverSelectionTimeoutMS=5000  # 5 second timeout
        )
        # Test connection
        client.server_info()
        db = client[MONGO_DB]
        return db
    except Exception as e:
        print(f"MongoDB Connection Error: {e}")
        return None

def log_to_mongodb(collection_name, data):
    """
    Log data to MongoDB
    
    Args:
        collection_name: Name of the collection (e.g., 'audit_metadata', 'query_logs')
        data: Dictionary of data to store
    """
    try:
        db = get_mongo_connection()
        if db is None:
            return False
        
        collection = db[collection_name]
        
        # Add timestamp if not present
        if 'timestamp' not in data:
            data['timestamp'] = datetime.utcnow()
        
        result = collection.insert_one(data)
        return result.inserted_id is not None
    except Exception as e:
        print(f"MongoDB Insert Error: {e}")
        return False

def store_audit_metadata(log_id, user_id, operation, metadata):
    """
    Store detailed audit metadata in MongoDB
    
    Args:
        log_id: Reference to audit_logs table log_id
        user_id: User who performed the action
        operation: Type of operation
        metadata: Detailed metadata (dict)
    """
    data = {
        'log_id': log_id,
        'user_id': user_id,
        'operation': operation,
        'metadata': metadata,
        'timestamp': datetime.utcnow()
    }
    return log_to_mongodb('audit_metadata', data)

def store_query_log(user_id, query, query_type, execution_time, result_count):
    """
    Store query execution logs in MongoDB
    
    Args:
        user_id: User who executed the query
        query: SQL query or operation description
        query_type: Type of query (SELECT, INSERT, UPDATE, DELETE)
        execution_time: Time taken to execute (milliseconds)
        result_count: Number of rows affected/returned
    """
    data = {
        'user_id': user_id,
        'query': query,
        'query_type': query_type,
        'execution_time_ms': execution_time,
        'result_count': result_count,
        'timestamp': datetime.utcnow()
    }
    return log_to_mongodb('query_logs', data)

def store_system_event(event_type, description, severity='INFO', metadata=None):
    """
    Store system events in MongoDB
    
    Args:
        event_type: Type of event (e.g., 'STARTUP', 'ERROR', 'WARNING')
        description: Description of the event
        severity: Severity level (INFO, WARNING, ERROR, CRITICAL)
        metadata: Additional metadata (dict)
    """
    data = {
        'event_type': event_type,
        'description': description,
        'severity': severity,
        'metadata': metadata or {},
        'timestamp': datetime.utcnow()
    }
    return log_to_mongodb('system_events', data)

def get_audit_metadata(log_id):
    """
    Retrieve audit metadata from MongoDB
    
    Args:
        log_id: Reference to audit_logs table log_id
    
    Returns:
        Dictionary of metadata or None
    """
    try:
        db = get_mongo_connection()
        if db is None:
            return None
        
        collection = db['audit_metadata']
        result = collection.find_one({'log_id': log_id})
        
        if result:
            # Convert ObjectId to string for JSON serialization
            result['_id'] = str(result['_id'])
        
        return result
    except Exception as e:
        print(f"MongoDB Query Error: {e}")
        return None

def get_recent_query_logs(user_id=None, limit=100):
    """
    Get recent query logs from MongoDB
    
    Args:
        user_id: Optional user filter
        limit: Maximum number of logs to return
    
    Returns:
        List of query logs
    """
    try:
        db = get_mongo_connection()
        if db is None:
            return []
        
        collection = db['query_logs']
        
        query = {}
        if user_id:
            query['user_id'] = user_id
        
        results = collection.find(query).sort('timestamp', -1).limit(limit)
        
        logs = []
        for result in results:
            result['_id'] = str(result['_id'])
            logs.append(result)
        
        return logs
    except Exception as e:
        print(f"MongoDB Query Error: {e}")
        return []

def get_system_events(severity=None, limit=100):
    """
    Get system events from MongoDB
    
    Args:
        severity: Optional severity filter
        limit: Maximum number of events to return
    
    Returns:
        List of system events
    """
    try:
        db = get_mongo_connection()
        if db is None:
            return []
        
        collection = db['system_events']
        
        query = {}
        if severity:
            query['severity'] = severity
        
        results = collection.find(query).sort('timestamp', -1).limit(limit)
        
        events = []
        for result in results:
            result['_id'] = str(result['_id'])
            events.append(result)
        
        return events
    except Exception as e:
        print(f"MongoDB Query Error: {e}")
        return []

def initialize_mongodb():
    """
    Initialize MongoDB collections and indexes
    """
    try:
        db = get_mongo_connection()
        if db is None:
            print("Failed to connect to MongoDB")
            return False
        
        # Create indexes for better performance
        db['audit_metadata'].create_index([('log_id', 1)])
        db['audit_metadata'].create_index([('timestamp', -1)])
        db['query_logs'].create_index([('user_id', 1)])
        db['query_logs'].create_index([('timestamp', -1)])
        db['system_events'].create_index([('severity', 1)])
        db['system_events'].create_index([('timestamp', -1)])
        
        print("MongoDB initialized successfully")
        return True
    except Exception as e:
        print(f"MongoDB Initialization Error: {e}")
        return False

# Test MongoDB connection on import
if __name__ == "__main__":
    print("Testing MongoDB connection...")
    db = get_mongo_connection()
    if db is not None:
        print("✅ MongoDB connected successfully!")
        initialize_mongodb()
    else:
        print("❌ MongoDB connection failed!")
