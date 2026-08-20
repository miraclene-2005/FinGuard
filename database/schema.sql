-- FinGuard Unified Database Schema
-- Compatible with SQLite and MySQL

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id VARCHAR(50) NOT NULL,
    account_id VARCHAR(50) NOT NULL,
    receiver_id VARCHAR(100) NOT NULL,
    amount DECIMAL(12, 2) NOT NULL,
    transaction_type VARCHAR(30) NOT NULL DEFAULT 'UPI',
    category VARCHAR(50) NOT NULL DEFAULT 'general',
    location VARCHAR(100) NOT NULL DEFAULT 'Online',
    transaction_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) NOT NULL DEFAULT 'NORMAL'
);

CREATE TABLE IF NOT EXISTS fraud_alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id VARCHAR(50) NOT NULL,
    transaction_id VARCHAR(50) NOT NULL,
    velocity_score REAL NOT NULL,
    risk_score REAL NOT NULL,
    risk_level VARCHAR(20) NOT NULL,
    reason TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id VARCHAR(64) NOT NULL,
    risk_level VARCHAR(20) NOT NULL,
    score INTEGER NOT NULL,
    modalities TEXT NOT NULL,
    summary TEXT NOT NULL,
    details_json TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
