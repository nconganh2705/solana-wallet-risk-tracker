import sqlite3
import pandas as pd

def init_db(db_path="wallets_history.db"):
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS checks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            address TEXT,
            tx_count INTEGER,
            failed_count INTEGER,
            risk_score INTEGER,
            checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    return conn

def get_history(db_path="wallets_history.db", limit=20) -> pd.DataFrame:
    conn = sqlite3.connect(db_path)
    query = """
        SELECT
            address AS "Ví",
            checked_at AS "Thời gian kiểm tra",
            tx_count AS "Số TX",
            failed_count AS "TX lỗi",
            risk_score AS "Điểm rủi ro"
        FROM checks
        ORDER BY id DESC
        LIMIT ?
    """
    df = pd.read_sql_query(query, conn, params=(limit,))
    conn.close()
    return df
def format_txs(tx_list: list[dict]) -> pd.DataFrame:
    if not tx_list:
        return pd.DataFrame()
    df = pd.DataFrame(tx_list)
    if "blockTime" in df.columns:
        dt_vn = pd.to_datetime(df["blockTime"], unit="s", utc=True, errors="coerce").dt.tz_convert("Asia/Ho_Chi_Minh")
        df.insert(1, "time_vn", dt_vn.dt.strftime("%Y-%m-%d %H:%M:%S"))
    return df
SUSPICIOUS_KEYWORDS = [
    "claim",
    "airdrop",
    "reward",
    "free",
    "urgent",
    "verify",
    "seed",
    "private key",
    "drain",
    "http://",
    "https://",
    "t.me/",
    "discord.gg",
]

def flag_suspicious_memos(tx_list: list[dict]) -> pd.DataFrame:
    if not tx_list:
        return pd.DataFrame(columns=["memo", "flag_reason"])

    df = pd.DataFrame(tx_list)
    if "memo" not in df.columns:
        return pd.DataFrame(columns=["memo", "flag_reason"])

    rows = []
    for _, row in df.iterrows():
        memo_raw = row.get("memo")
        if memo_raw is None or (isinstance(memo_raw, float) and pd.isna(memo_raw)):
            continue

        memo_str = str(memo_raw).strip()
        if not memo_str or memo_str.lower() == "none":
            continue

        memo_lower = memo_str.lower()
        reasons = [kw for kw in SUSPICIOUS_KEYWORDS if kw in memo_lower]

        # Cờ phụ: memo quá dài hoặc chứa ký tự điều khiển/mã hóa lạ
        if len(memo_str) > 180:
            reasons.append("memo_too_long")

        if reasons:
            rows.append({
                "signature": str(row.get("signature", ""))[:10] + "...",
                "memo": memo_str,
                "flag_reason": ", ".join(reasons),
            })

    return pd.DataFrame(rows)

def compute_risk(tx_list: list[dict]) -> dict:
    if not tx_list:
        return {
            "tx_count": 0,
            "failed_count": 0,
            "fail_rate": 0.0,
            "suspicious_count": 0,
            "memo_penalty": 0,
            "risk_score": 0,
            "label": "Không có dữ liệu",
        }

    df = pd.DataFrame(tx_list)
    tx_count = len(df)
    failed_count = int((df["err"].notna()).sum()) if "err" in df.columns else 0
    fail_rate = (failed_count / tx_count) * 100

    # Đếm memo đáng ngờ & cộng điểm có trần (mỗi memo +10, tối đa +30)
    flagged_df = flag_suspicious_memos(tx_list)
    suspicious_count = len(flagged_df)
    memo_penalty = min(30, suspicious_count * 10)

    # Quy tắc minh bạch: tỷ lệ lỗi cao + mật độ dày + cảnh báo memo
    base_score = fail_rate * 1.5 + (tx_count / 100) * 20
    score = min(100, int(base_score + memo_penalty))

    if score >= 60:
        label = "Rủi ro cao (nhiều lỗi/bất thường)"
    elif score >= 30:
        label = "Trung bình (cần soi thêm)"
    else:
        label = "Thấp / Bình thường"

    return {
        "tx_count": tx_count,
        "failed_count": failed_count,
        "fail_rate": round(fail_rate, 2),
        "suspicious_count": suspicious_count,
        "memo_penalty": memo_penalty,
        "risk_score": score,
        "label": label,
    }