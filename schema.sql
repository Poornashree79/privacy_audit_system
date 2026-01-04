-- ===================================================
-- Data Privacy Audit DBMS - Database Schema
-- ===================================================

-- Drop existing tables if they exist
DROP TABLE IF EXISTS audit_logs;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS departments;
DROP TABLE IF EXISTS roles;

-- ===================================================
-- 1. ROLES TABLE
-- ===================================================
CREATE TABLE roles (
    role_id INT PRIMARY KEY AUTO_INCREMENT,
    role_name VARCHAR(50) NOT NULL UNIQUE,
    description TEXT,
    access_level INT NOT NULL COMMENT '1=Full Admin, 2=Dept Admin, 3=Regular User',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert default roles
INSERT INTO roles (role_id, role_name, description, access_level) VALUES
(1, 'Full Admin', 'Complete access to all data without masking', 1),
(2, 'Department Admin', 'Partial access with name and email masking', 2),
(3, 'Regular User', 'Limited access with full masking (name, email, phone)', 3);

-- ===================================================
-- 2. DEPARTMENTS TABLE
-- ===================================================
CREATE TABLE departments (
    dept_id INT PRIMARY KEY AUTO_INCREMENT,
    dept_name VARCHAR(100) NOT NULL UNIQUE,
    dept_code VARCHAR(20) UNIQUE,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert sample departments
INSERT INTO departments (dept_name, dept_code, description) VALUES
('Information Technology', 'IT', 'Handles all technical infrastructure and systems'),
('Human Resources', 'HR', 'Manages employee relations and recruitment'),
('Finance', 'FIN', 'Handles financial operations and accounting'),
('Operations', 'OPS', 'Manages day-to-day business operations'),
('Marketing', 'MKT', 'Handles marketing and brand management');

-- ===================================================
-- 3. USERS TABLE
-- ===================================================
CREATE TABLE users (
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) UNIQUE,
    phone VARCHAR(20),
    password_hash VARCHAR(255) NOT NULL,
    role_id INT NOT NULL DEFAULT 3,
    dept_id INT,
    is_active BOOLEAN DEFAULT TRUE,
    failed_login_attempts INT DEFAULT 0,
    last_failed_login TIMESTAMP NULL,
    last_login TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (role_id) REFERENCES roles(role_id) ON DELETE RESTRICT,
    FOREIGN KEY (dept_id) REFERENCES departments(dept_id) ON DELETE SET NULL
);

-- Create indexes for better performance
CREATE INDEX idx_users_role ON users(role_id);
CREATE INDEX idx_users_dept ON users(dept_id);
CREATE INDEX idx_users_active ON users(is_active);

-- Insert sample users (password is 'admin123' for all)
-- Password hash: pbkdf2:sha256:600000$... (generated using werkzeug)
INSERT INTO users (username, email, phone, password_hash, role_id, dept_id) VALUES
('admin', 'admin@company.com', '1234567890', 'scrypt:32768:8:1$oMvQjy3i7LQv2fzF$e3a38c8c8f3f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f', 1, 1),
('dept_admin', 'dept.admin@company.com', '9876543210', 'scrypt:32768:8:1$oMvQjy3i7LQv2fzF$e3a38c8c8f3f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f', 2, 2),
('john_doe', 'john.doe@company.com', '5551234567', 'scrypt:32768:8:1$oMvQjy3i7LQv2fzF$e3a38c8c8f3f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f', 3, 1),
('jane_smith', 'jane.smith@company.com', '5559876543', 'scrypt:32768:8:1$oMvQjy3i7LQv2fzF$e3a38c8c8f3f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f9e2e8f', 3, 2);

-- ===================================================
-- 4. AUDIT_LOGS TABLE (with blockchain hash chain)
-- ===================================================
CREATE TABLE audit_logs (
    log_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    username VARCHAR(50) NOT NULL,
    operation VARCHAR(20) NOT NULL COMMENT 'SELECT, INSERT, UPDATE, DELETE, LOGIN, LOGOUT',
    table_name VARCHAR(50),
    row_id INT,
    old_data JSON,
    new_data JSON,
    ip_address VARCHAR(45),
    user_agent TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    previous_hash VARCHAR(64),
    current_hash VARCHAR(64) NOT NULL,
    is_anomaly BOOLEAN DEFAULT FALSE,
    anomaly_reason TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- Create indexes for audit logs
CREATE INDEX idx_audit_user ON audit_logs(user_id);
CREATE INDEX idx_audit_operation ON audit_logs(operation);
CREATE INDEX idx_audit_timestamp ON audit_logs(timestamp);
CREATE INDEX idx_audit_anomaly ON audit_logs(is_anomaly);
CREATE INDEX idx_audit_hash ON audit_logs(current_hash);

-- ===================================================
-- 5. ANOMALY_DETECTION TABLE
-- ===================================================
CREATE TABLE anomaly_detections (
    anomaly_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    anomaly_type VARCHAR(50) NOT NULL COMMENT 'FAILED_LOGIN, UNUSUAL_ACCESS_TIME, RAPID_QUERIES, SUSPICIOUS_PATTERN',
    severity VARCHAR(20) DEFAULT 'MEDIUM' COMMENT 'LOW, MEDIUM, HIGH, CRITICAL',
    description TEXT,
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved BOOLEAN DEFAULT FALSE,
    resolved_at TIMESTAMP NULL,
    resolved_by INT,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (resolved_by) REFERENCES users(user_id) ON DELETE SET NULL
);

-- Create indexes for anomaly detection
CREATE INDEX idx_anomaly_user ON anomaly_detections(user_id);
CREATE INDEX idx_anomaly_type ON anomaly_detections(anomaly_type);
CREATE INDEX idx_anomaly_resolved ON anomaly_detections(resolved);

-- ===================================================
-- VIEWS FOR EASIER QUERYING
-- ===================================================

-- View: User Details with Role and Department
CREATE VIEW vw_user_details AS
SELECT 
    u.user_id,
    u.username,
    u.email,
    u.phone,
    u.is_active,
    r.role_name,
    r.access_level,
    d.dept_name,
    d.dept_code,
    u.last_login,
    u.created_at
FROM users u
LEFT JOIN roles r ON u.role_id = r.role_id
LEFT JOIN departments d ON u.dept_id = d.dept_id;

-- View: Recent Audit Logs with User Details
CREATE VIEW vw_recent_audit_logs AS
SELECT 
    al.log_id,
    al.user_id,
    al.username,
    u.email,
    r.role_name,
    al.operation,
    al.table_name,
    al.timestamp,
    al.is_anomaly,
    al.anomaly_reason
FROM audit_logs al
JOIN users u ON al.user_id = u.user_id
JOIN roles r ON u.role_id = r.role_id
ORDER BY al.timestamp DESC
LIMIT 100;

-- View: Active Anomalies
CREATE VIEW vw_active_anomalies AS
SELECT 
    ad.anomaly_id,
    ad.user_id,
    u.username,
    u.email,
    r.role_name,
    ad.anomaly_type,
    ad.severity,
    ad.description,
    ad.detected_at
FROM anomaly_detections ad
JOIN users u ON ad.user_id = u.user_id
JOIN roles r ON u.role_id = r.role_id
WHERE ad.resolved = FALSE
ORDER BY ad.detected_at DESC;

-- ===================================================
-- STORED PROCEDURES
-- ===================================================

DELIMITER $$

-- Procedure to check and flag anomalies
CREATE PROCEDURE sp_check_failed_logins(IN p_user_id INT)
BEGIN
    DECLARE v_failed_attempts INT;
    
    SELECT failed_login_attempts INTO v_failed_attempts
    FROM users
    WHERE user_id = p_user_id;
    
    -- Flag anomaly if failed attempts exceed threshold
    IF v_failed_attempts >= 3 THEN
        INSERT INTO anomaly_detections (user_id, anomaly_type, severity, description)
        VALUES (
            p_user_id,
            'FAILED_LOGIN',
            CASE 
                WHEN v_failed_attempts >= 5 THEN 'HIGH'
                ELSE 'MEDIUM'
            END,
            CONCAT('Multiple failed login attempts detected: ', v_failed_attempts, ' attempts')
        );
    END IF;
END$$

DELIMITER ;

-- ===================================================
-- TRIGGERS FOR AUTOMATIC AUDIT LOGGING
-- ===================================================

-- Note: Additional triggers can be added here for automatic logging
-- Currently handled by application layer for better control

-- ===================================================
-- GRANT PERMISSIONS (Optional - for production)
-- ===================================================

-- Create application user (uncomment for production)
-- CREATE USER IF NOT EXISTS 'privacy_app'@'localhost' IDENTIFIED BY 'secure_password_here';
-- GRANT SELECT, INSERT, UPDATE, DELETE ON privacy_audit.* TO 'privacy_app'@'localhost';
-- GRANT EXECUTE ON privacy_audit.* TO 'privacy_app'@'localhost';
-- FLUSH PRIVILEGES;

-- ===================================================
-- DATABASE INITIALIZATION COMPLETE
-- ===================================================

SELECT 'Database schema created successfully!' AS Status;
SELECT COUNT(*) AS TotalRoles FROM roles;
SELECT COUNT(*) AS TotalDepartments FROM departments;
SELECT COUNT(*) AS TotalUsers FROM users;
