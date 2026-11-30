import os
import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text

st.set_page_config(
    page_title="服飾商品展示平台",
    page_icon="👕",
    layout="wide",
)

# 卡片與圖片美化樣式
st.markdown(
    """
    <style>
    .cloth-card {
        border: 1px solid #e5e7eb;
        border-radius: 12px;
        padding: 12px;
        margin-bottom: 16px;
        background-color: #ffffff;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
    }
    .cloth-img {
        width: 100%;
        aspect-ratio: 4 / 5;
        object-fit: cover;
        border-radius: 8px;
        background-color: #f3f4f6;
        margin-bottom: 10px;
    }
    .cloth-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: #111827;
        margin-bottom: 4px;
    }
    .cloth-meta {
        font-size: 0.88rem;
        color: #4b5563;
        margin-bottom: 6px;
    }
    .cloth-price {
        font-size: 1rem;
        font-weight: 700;
        color: #1d4ed8;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def get_db_url() -> str:
    """優先從 Streamlit Secrets 讀取，其次從環境變數讀取。"""
    if "TIDB_URL" in st.secrets:
        return st.secrets["TIDB_URL"]
    return os.getenv("TIDB_URL", "")


@st.cache_resource
def get_engine(db_url: str):
    return create_engine(
        db_url,
        connect_args={"ssl": {"ssl_mode": "REQUIRED"}},
        pool_pre_ping=True,
    )


@st.cache_data(ttl=120)
def load_clothing_data(db_url: str) -> pd.DataFrame:
    engine = get_engine(db_url)
    query = text(
        """
        SELECT
            c.product_id,
            c.product_name,
            c.category_id,
            cat.category_name,
            c.brand_id,
            b.brand_name,
            b.country,
            c.color,
            c.size,
            c.price,
            c.stock_qty,
            c.listed_date,
            c.image_url
        FROM clothing AS c
        LEFT JOIN categories AS cat ON c.category_id = cat.category_id
        LEFT JOIN brands AS b ON c.brand_id = b.brand_id
        ORDER BY c.product_id
        """
    )
    with engine.connect() as conn:
        return pd.read_sql(query, conn)


def render_fallback_data() -> pd.DataFrame:
    """尚未設定連線字串時的示範資料，確保畫面仍可預覽。"""
    categories = ["上衣", "褲子", "裙子", "外套", "洋裝", "運動服"]
    rows = []
    for i in range(1, 61):
        cat_name = categories[(i - 1) % 6]
        rows.append(
            {
                "product_id": f"P{i:04d}",
                "product_name": f"示範服飾 {i:02d}款",
                "category_name": cat_name,
                "brand_name": "Urban Leaf",
                "color": "白色",
                "size": "M",
                "price": 600 + i * 20,
                "stock_qty": 10 + (i % 15),
                "image_url": "",
            }
        )
    return pd.DataFrame(rows)


st.title("👕 服飾商品展示平台")
st.subheader("Clothing Database Dashboard")
st.write("歡迎來到服飾商品展示平台！透過 TiDB Cloud 呈現商品目錄與分類資訊。")

db_url = get_db_url()
if db_url:
    try:
        df = load_clothing_data(db_url)
        st.success("已成功連接 TiDB Cloud 資料庫。")
    except Exception as e:
        st.error(f"連線 TiDB Cloud 失敗：{e}")
        df = render_fallback_data()
else:
    st.info("尚未設定 `TIDB_URL`（可在 Streamlit Secrets 或環境變數填入），目前顯示預覽資料。")
    df = render_fallback_data()

st.markdown("---")

# 頂部指標列
total_items = len(df)
total_categories = df["category_name"].nunique() if "category_name" in df.columns else 6
total_stock = int(df["stock_qty"].sum()) if "stock_qty" in df.columns else 0

m1, m2, m3, m4 = st.columns(4)
with m1:
    st.metric("商品總數", total_items)
with m2:
    st.metric("商品分類", total_categories)
with m3:
    st.metric("總庫存件數", total_stock)
with m4:
    st.metric("資料庫", "TiDB Cloud")

st.markdown("---")

# 篩選工具列
f1, f2, f3 = st.columns([2, 2, 3])
with f1:
    cat_options = ["全部"] + sorted(df["category_name"].dropna().unique().tolist())
    selected_cat = st.selectbox("選擇商品分類", cat_options)
with f2:
    brand_options = ["全部"] + sorted(df["brand_name"].dropna().unique().tolist())
    selected_brand = st.selectbox("選擇品牌", brand_options)
with f3:
    keyword = st.text_input("搜尋商品名稱或編號", placeholder="例如：T恤、外套、P0001")

filtered_df = df.copy()
if selected_cat != "全部":
    filtered_df = filtered_df[filtered_df["category_name"] == selected_cat]
if selected_brand != "全部":
    filtered_df = filtered_df[filtered_df["brand_name"] == selected_brand]
if keyword.strip():
    kw = keyword.strip().lower()
    filtered_df = filtered_df[
        filtered_df["product_name"].astype(str).str.lower().str.contains(kw, na=False)
        | filtered_df["product_id"].astype(str).str.lower().str.contains(kw, na=False)
    ]

st.caption(f"目前顯示 {len(filtered_df)} 件商品")

# 商品卡片網格（每列 4 張）
cols_per_row = 4
records = filtered_df.to_dict(orient="records")
fallback_img = "https://via.placeholder.com/400x500?text=No+Image"

for start in range(0, len(records), cols_per_row):
    row_cols = st.columns(cols_per_row)
    for idx, item in enumerate(records[start : start + cols_per_row]):
        img_src = item.get("image_url") or fallback_img
        price_val = item.get("price", 0)
        with row_cols[idx]:
            st.markdown(
                f"""
                <div class="cloth-card">
                    <img class="cloth-img" src="{img_src}" onerror="this.src='{fallback_img}';" alt="{item.get('product_name', '')}" />
                    <div class="cloth-title">{item.get('product_id', '')} · {item.get('product_name', '')}</div>
                    <div class="cloth-meta">類別：{item.get('category_name', '')} ｜ 品牌：{item.get('brand_name', '')}</div>
                    <div class="cloth-meta">顏色：{item.get('color', '-')} ｜ 尺寸：{item.get('size', '-')} ｜ 庫存：{item.get('stock_qty', 0)}</div>
                    <div class="cloth-price">NT$ {price_val}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
