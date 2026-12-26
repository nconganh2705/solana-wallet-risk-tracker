import sqlite3
from datetime import datetime

DB_NAME = "wallet_history.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS checks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            wallet_address TEXT NOT NULL,
            checked_at TEXT NOT NULL,
            tx_count INTEGER,
            error_rate REAL,
            risk_score INTEGER,
            suspicious_memos INTEGER
        )
    """)
    conn.commit()
    conn.close()

def save_check(wallet_address, tx_count, error_rate, risk_score, suspicious_memos):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        INSERT INTO checks (wallet_address, checked_at, tx_count, error_rate, risk_score, suspicious_memos)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (wallet_address, now, tx_count, error_rate, risk_score, suspicious_memos))
    conn.commit()
    conn.close()

def get_recent_checks(limit=10):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT wallet_address, checked_at, tx_count, error_rate, risk_score, suspicious_memos
        FROM checks
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return rows