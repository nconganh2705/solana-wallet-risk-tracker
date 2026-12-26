# Solana Wallet Risk Tracker

Streamlit dashboard for checking recent Solana wallet signatures, scoring risk with transparent heuristics, flagging suspicious memos, and persisting check history locally in SQLite. Built iteratively for the **Superteam Vietnam Winter Challenge (Race Updates)**.

## Features
- **RPC Ingestion**: Fetches recent transactions via `getSignaturesForAddress` (configurable RPC URL and transaction limit).
- **VN Timezone Formatting**: Converts Unix `blockTime` to `Asia/Ho_Chi_Minh` (`time_vn`) for readable timelines.
- **Heuristic Risk Scoring**: Combines failed transaction rate, transaction density, and a capped penalty from suspicious memos.
- **Memo Flagging**: Highlights memos containing phishing/promo keywords (e.g., `airdrop`, `claim`, `https://`) or excessive length.
- **SQLite History**: Logs wallet checks into `wallets_history.db` (`checks` table) so results persist across runs.

## Project Structure
- `app.py` — Streamlit UI, RPC call, metrics, tables, and history view.
- `analyzer.py` — SQLite init/query helpers, risk scoring, memo flagging, and DataFrame formatting.
- `db.py` — Standalone database setup/helper module.
- `wallets_history.db` — Local SQLite database (auto-created on first run; safe to ignore/reset).

## Quick Start
```bash
pip install streamlit requests pandas
streamlit run app.py
```

## Disclaimer
Memo flags and risk scores are **heuristic triage signals**, not definitive scam or compliance labels. Always verify transactions independently.
