
import streamlit as st

st.set_page_config(
    page_title="服飾商品展示平台",
    page_icon="👕",
    layout="wide"
)

st.title("👕 服飾商品展示平台")
st.subheader("Clothing Database Dashboard")

st.write("歡迎來到服飾商品展示平台！")

st.info("下一階段將連接 TiDB Cloud，讀取 60 件服飾商品。")

st.markdown("---")

st.write("商品分類")
col1, col2, col3 = st.columns(3)

with col1:
    st.metric("商品總數", "60")

with col2:
    st.metric("商品分類", "6")

with col3:
    st.metric("資料庫", "TiDB Cloud")
