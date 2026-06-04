import streamlit as st
import duckdb
import pandas as pd
import plotly.express as px

# --- 1. 配置项定义 (确保在最顶部) ---
DUCKDB_PATH = "app_logs.db"

# 设置页面配置
st.set_page_config(page_title="TModBase 全鏈路監控看板", layout="wide")

# CSS 注入让 UI 更具工业感
st.markdown("""
    <style>
    .stMetric { background-color: #f8fafc; padding: 15px; border-radius: 10px; border: 1px solid #e2e8f0; }
    </style>
""", unsafe_allow_html=True)

st.title("🚀 TModBase 全鏈路查詢日誌實時監控")

@st.cache_data(ttl=10)
def get_data():
    # 💡 引用外部定义的 DUCKDB_PATH
    con = duckdb.connect(DUCKDB_PATH, read_only=True) 
    try:
        query = """
            SELECT 
                event,
                trace_id,
                session_id,
                latency_ms,
                status,
                timestamp,
                COALESCE(
                    json_extract_string(metadata, '$.dataset'),
                    json_extract_string(metadata, '$.payload.dataset')
                ) as dataset,
                CASE 
                    WHEN event LIKE 'rest_%' OR event LIKE '%_query' THEN '后端 (Server)'
                    ELSE '前端 (Client)'
                END as source,
                metadata
            FROM unified_logs 
            ORDER BY timestamp DESC
        """
        df = con.execute(query).df()
    finally:
        con.close()
    return df

try:
    df = get_data()

    if df.empty:
        st.warning("目前 DuckDB 中還沒有日誌數據。")
    else:
        # --- 顶部统计卡片 ---
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("總請求數", len(df))
        
        avg_svr = df[df['source'] == '后端 (Server)']['latency_ms'].mean()
        col2.metric("平均後端耗時", f"{avg_svr:.2f} ms")
        col3.metric("獨立用戶 (Sessions)", df['session_id'].nunique())
        
        err_rate = (len(df[df['status'] != 'success']) / len(df)) * 100
        col4.metric("請求異常率", f"{err_rate:.1f}%")

        st.divider()

        # --- 核心可视化：全链路耗时对比 ---
        st.subheader("🔗 全鏈路 TraceID 耗時對比 (Network vs DB)")
        
        # 过滤掉 N/A 的 ID，并展示最近的 10 个链路
        recent_traces = df[df['trace_id'] != 'N/A']['trace_id'].unique()[:10]
        comp_df = df[df['trace_id'].isin(recent_traces)]
        
        if not comp_df.empty:
            fig_comp = px.bar(
                comp_df, 
                x="trace_id", 
                y="latency_ms", 
                color="source",
                barmode="group",
                text_auto=True,  # 💡 修复：改为布尔值，兼容性最强
                title="同一 TraceID 下：前端總耗時 vs 後端處理耗時",
                labels={"latency_ms": "耗時 (ms)", "trace_id": "Trace ID"}
            )
            st.plotly_chart(fig_comp, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            st.subheader("🔥 熱門事件分佈")
            event_counts = df['event'].value_counts().reset_index()
            # 兼容不同版本的列名
            names_col = 'event' if 'event' in event_counts.columns else 'index'
            st.plotly_chart(px.pie(event_counts, names=names_col, values='count', hole=0.4), use_container_width=True)

        with c2:
            st.subheader("⏱️ 響應趨勢圖")
            st.plotly_chart(px.scatter(df, x="timestamp", y="latency_ms", color="source"), use_container_width=True)

        # --- 原始数据明细 ---
        st.divider()
        st.subheader("📜 全鏈路明細表格")
        
        search_query = st.text_input("🔍 搜索 TraceID / Dataset / Event")
        display_df = df.copy()
        if search_query:
            display_df = display_df[
                display_df['trace_id'].str.contains(search_query, case=False, na=False) | 
                display_df['dataset'].str.contains(search_query, case=False, na=False) |
                display_df['event'].str.contains(search_query, case=False, na=False)
            ]

        st.dataframe(
            display_df.drop(columns=['metadata']), 
            column_config={
                "trace_id": st.column_config.TextColumn("Trace ID"),
                "latency_ms": st.column_config.NumberColumn("耗時(ms)", format="%.1f"),
                "timestamp": st.column_config.DatetimeColumn("時間", format="MM-DD HH:mm:ss"),
            },
            hide_index=True,
            use_container_width=True
        )

except Exception as e:
    st.error(f"看板運行出錯: {e}")

with st.sidebar:
    st.header("⚙️ 設置")
    st.write(f"數據庫路徑: `{DUCKDB_PATH}`")
    if st.button('🔄 立即刷數據'):
        st.rerun()
