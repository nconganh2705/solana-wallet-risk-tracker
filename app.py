import requests
import streamlit as st
from analyzer import init_db, compute_risk, format_txs, get_history, flag_suspicious_memos

st.set_page_config(page_title="Solana Wallet Risk Tracker", layout="centered")
st.title("Solana Wallet Risk & Activity Tracker")
st.caption("Bản MVP phục vụ Superteam Vietnam Winter Challenge — Race Updates")

rpc_url = st.text_input("RPC URL:", value="https://api.mainnet-beta.solana.com")
address = st.text_input("Nhập địa chỉ ví Solana", placeholder="VD: 11111111111111111111111111111111")
limit = st.slider("Số giao dịch gần nhất", min_value=10, max_value=100, value=50, step=10)

if st.button("Kiểm tra ví") and address.strip():
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getSignaturesForAddress",
        "params": [address.strip(), {"limit": limit}],
    }
    try:
        res = requests.post(rpc_url.strip(), json=payload, timeout=15).json()
        if "error" in res:
            st.error(f"Lỗi RPC: {res['error']}")
        else:
            txs = res.get("result", [])
            metrics = compute_risk(txs)

            conn = init_db()
            conn.execute(
                "INSERT INTO checks (address, tx_count, failed_count, risk_score) VALUES (?, ?, ?, ?)",
                (address.strip(), metrics["tx_count"], metrics["failed_count"], metrics["risk_score"]),
            )
            conn.commit()
            conn.close()

            col1, col2, col3 = st.columns(3)
            col1.metric("Điểm rủi ro", f"{metrics['risk_score']}/100")
            col2.metric("Tỷ lệ giao dịch lỗi", f"{metrics['fail_rate']}%")
            col3.metric("Tổng TX kiểm tra", metrics["tx_count"])
            st.info(f"Đánh giá: **{metrics['label']}**")
            st.caption(f"Công thức: lỗi/mật độ + memo nghi ngờ (+{metrics['memo_penalty']} điểm từ {metrics['suspicious_count']} memo)")
            tx_df = format_txs(txs)
            
            preferred_cols = [
                c for c in ["time_vn", "err", "Status", "memo", "signature"]
                if c in tx_df.columns
            ]
            # (Nếu cột đang tên confirmationStatus thì đổi tên trước khi chọn)
            if "confirmationStatus" in tx_df.columns and "Status" not in tx_df.columns:
                tx_df = tx_df.rename(columns={"confirmationStatus": "Status"})

            other_cols = [c for c in tx_df.columns if c not in preferred_cols and c != "blockTime"]
            tx_df = tx_df[preferred_cols + other_cols]

            # Rút gọn signature để dễ soi lúc quay video (vẫn giữ đủ nhận diện)
            if "signature" in tx_df.columns:
                tx_df["signature"] = tx_df["signature"].astype(str).apply(
                    lambda s: f"{s[:6]}...{s[-4:]}" if len(s) > 12 else s
                )

            st.dataframe(
                tx_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "time_vn": st.column_config.TextColumn("Thời gian", width="medium"),
                    "err": st.column_config.TextColumn("Lỗi", width="small"),
                    "Status": st.column_config.TextColumn("Status", width="small"),
                    "memo": st.column_config.TextColumn("Memo", width="small"),
                    "signature": st.column_config.TextColumn("Signature", width="medium"),
                    "blockTime": None,
                },
            )
            flagged_df = flag_suspicious_memos(txs)
            if not flagged_df.empty:
                st.warning(f"⚠️ Phát hiện {len(flagged_df)} giao dịch có memo đáng ngờ")
                st.dataframe(flagged_df, use_container_width=True, hide_index=True)
            else:
                st.caption("Không phát hiện memo đáng ngờ trong lô giao dịch này.")
                
    except Exception as e:
        st.error(f"Không gọi được RPC: {e}")
st.divider()
st.subheader("Lịch sử kiểm tra ví (SQLite)")

try:
    history_df = get_history(limit=20)
    if history_df.empty:
        st.caption("Chưa có lịch sử kiểm tra nào. Hãy bấm **Kiểm tra ví** để lưu bản ghi đầu tiên.")
    else:
        history_df["Ví"] = history_df["Ví"].astype(str).apply(
            lambda s: f"{s[:6]}...{s[-4:]}" if len(s) > 12 else s
        )
        st.dataframe(history_df, use_container_width=True, hide_index=True)
except Exception as e:
    st.warning(f"Chưa đọc được lịch sử SQLite: {e}")