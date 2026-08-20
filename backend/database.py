"""Database layer for FinGuard.

Provides dual-engine storage:
1. SQLite (default, zero-configuration, instant local file storage)
2. MySQL (optional enterprise setup via environment variables)
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent
SQLITE_DB_PATH = BASE_DIR / "finguard.db"


def get_sqlite_connection() -> sqlite3.Connection:
    """Return an SQLite connection with dictionary row access."""
    conn = sqlite3.connect(str(SQLITE_DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def is_mysql_configured() -> bool:
    """Check if MySQL environment variables are provided."""
    return bool(os.getenv("USE_MYSQL") and os.getenv("USE_MYSQL").lower() in ("1", "true", "yes"))


def get_connection():
    """Get active database connection (MySQL if requested/available, else SQLite)."""
    if is_mysql_configured():
        try:
            import mysql.connector
            return mysql.connector.connect(
                host=os.getenv("MYSQL_HOST", "localhost"),
                port=int(os.getenv("MYSQL_PORT", "3306")),
                user=os.getenv("MYSQL_USER", "root"),
                password=os.getenv("MYSQL_PASSWORD", "mysql"),
                database=os.getenv("MYSQL_DATABASE", "finguard"),
            )
        except Exception as e:
            print(f"[FinGuard DB] MySQL connection failed ({e}), falling back to SQLite.")
            return get_sqlite_connection()
    return get_sqlite_connection()


def init_db() -> None:
    """Initialize database tables for transactions, fraud alerts, and audit scans."""
    conn = get_sqlite_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT NOT NULL,
                account_id TEXT NOT NULL,
                receiver_id TEXT NOT NULL,
                amount REAL NOT NULL,
                transaction_type TEXT NOT NULL DEFAULT 'UPI',
                category TEXT NOT NULL DEFAULT 'general',
                location TEXT NOT NULL DEFAULT 'Online',
                transaction_time TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'NORMAL'
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fraud_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_id TEXT NOT NULL,
                transaction_id TEXT NOT NULL,
                velocity_score REAL NOT NULL,
                risk_score REAL NOT NULL,
                risk_level TEXT NOT NULL,
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS audit_scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_id TEXT NOT NULL,
                risk_level TEXT NOT NULL,
                score INTEGER NOT NULL,
                modalities TEXT NOT NULL,
                summary TEXT NOT NULL,
                details_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()
    finally:
        conn.close()


def save_transaction(
    transaction_id: str,
    account_id: str,
    receiver_id: str,
    amount: float,
    transaction_type: str = "UPI",
    category: str = "general",
    location: str = "Online",
    status: str = "NORMAL",
    timestamp: Optional[str] = None,
) -> Dict[str, Any]:
    """Persist a transaction record."""
    tx_time = timestamp or datetime.now().isoformat()
    conn = get_connection()
    try:
        cursor = conn.cursor()
        if isinstance(conn, sqlite3.Connection):
            cursor.execute(
                """
                INSERT INTO transactions 
                (transaction_id, account_id, receiver_id, amount, transaction_type, category, location, transaction_time, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (transaction_id, account_id, receiver_id, float(amount), transaction_type, category, location, tx_time, status),
            )
        else:
            cursor.execute(
                """
                INSERT INTO transactions 
                (transaction_id, account_id, receiver_id, amount, transaction_type, category, location, transaction_time, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (transaction_id, account_id, receiver_id, float(amount), transaction_type, category, location, tx_time, status),
            )
        conn.commit()
        return {
            "transaction_id": transaction_id,
            "account_id": account_id,
            "receiver_id": receiver_id,
            "amount": amount,
            "transaction_type": transaction_type,
            "category": category,
            "location": location,
            "transaction_time": tx_time,
            "status": status,
        }
    finally:
        cursor.close()
        conn.close()


def get_recent_transactions_for_account(account_id: str, minutes: int = 5) -> List[Dict[str, Any]]:
    """Fetch transactions for a given account within a recent rolling window."""
    conn = get_sqlite_connection()
    try:
        cursor = conn.cursor()
        cutoff_time = (datetime.now() - timedelta(minutes=minutes)).isoformat()
        cursor.execute(
            """
            SELECT transaction_id, account_id, receiver_id, amount, transaction_type, category, location, transaction_time, status
            FROM transactions
            WHERE account_id = ? AND transaction_time >= ?
            ORDER BY transaction_time ASC
            """,
            (account_id, cutoff_time),
        )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def save_fraud_alert(
    account_id: str,
    transaction_id: str,
    velocity_score: float,
    risk_score: float,
    risk_level: str,
    reason: str,
) -> None:
    """Record an official fraud alert."""
    created_at = datetime.now().isoformat()
    conn = get_connection()
    try:
        cursor = conn.cursor()
        if isinstance(conn, sqlite3.Connection):
            cursor.execute(
                """
                INSERT INTO fraud_alerts (account_id, transaction_id, velocity_score, risk_score, risk_level, reason, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (account_id, transaction_id, float(velocity_score), float(risk_score), risk_level, reason, created_at),
            )
        else:
            cursor.execute(
                """
                INSERT INTO fraud_alerts (account_id, transaction_id, velocity_score, risk_score, risk_level, reason, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (account_id, transaction_id, float(velocity_score), float(risk_score), risk_level, reason, created_at),
            )
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def get_all_transactions(limit: int = 50) -> List[Dict[str, Any]]:
    """Retrieve recent recorded transactions."""
    conn = get_sqlite_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, transaction_id, account_id, receiver_id, amount, transaction_type, category, location, transaction_time, status
            FROM transactions
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_all_fraud_alerts(limit: int = 50) -> List[Dict[str, Any]]:
    """Retrieve recorded fraud alerts."""
    conn = get_sqlite_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, account_id, transaction_id, velocity_score, risk_score, risk_level, reason, created_at
            FROM fraud_alerts
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def save_audit_scan(
    scan_id: str,
    risk_level: str,
    score: int,
    modalities: List[str],
    summary: str,
    details: Dict[str, Any],
) -> None:
    """Save an audit scan record."""
    created_at = datetime.now().isoformat()
    conn = get_sqlite_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO audit_scans (scan_id, risk_level, score, modalities, summary, details_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (scan_id, risk_level, int(score), ",".join(modalities), summary, json.dumps(details), created_at),
        )
        conn.commit()
    finally:
        conn.close()


def get_all_audit_scans(limit: int = 50) -> List[Dict[str, Any]]:
    """Fetch scan history logs."""
    conn = get_sqlite_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, scan_id, risk_level, score, modalities, summary, details_json, created_at
            FROM audit_scans
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        )
        rows = cursor.fetchall()
        result = []
        for row in rows:
            d = dict(row)
            try:
                d["details"] = json.loads(d["details_json"])
            except Exception:
                d["details"] = {}
            del d["details_json"]
            result.append(d)
        return result
    finally:
        conn.close()


def check_db_health() -> Dict[str, Any]:
    """Verify database operational status."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        cursor.close()
        conn.close()
        return {
            "status": "healthy",
            "engine": "MySQL" if is_mysql_configured() else "SQLite",
            "database": "finguard",
        }
    except Exception as e:
        return {
            "status": "degraded",
            "engine": "SQLite",
            "error": str(e),
        }


# Auto-initialize on import
init_db()
