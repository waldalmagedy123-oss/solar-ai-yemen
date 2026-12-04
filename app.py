import streamlit as st
from config import ENG_NAME
from database import fetch_products_df, get_db_mode, init_db
from ui_client import render_client_portal
from ui_engineer import render_engineer_portal
from ui_merchant import render_merchant_portal

st.set_page_config(
    page_title=f"المستشار الهندسي وسوق الطاقة الشمسية | {ENG_NAME}",
    page_icon="☀️",
    layout="wide",
)

st.markdown(
    """
<style>
    .stApp { direction: rtl; text-align: right; }
    div[data-testid="stMetricValue"] { direction: ltr; text-align: right; }
    .stButton>button, .stDownloadButton>button { width: 100%; border-radius: 8px; font-weight: bold; }
    .hero-card {
        background: linear-gradient(135deg, #102a43 0%, #243b53 100%);
        color: white;
        padding: 18px 22px;
        border-radius: 12px;
        margin-bottom: 16px;
        border-right: 6px solid #f59e0b;
    }
    .wa-btn {
        display: inline-block;
        background-color: #25D366;
        color: white !important;
        padding: 10px 18px;
        border-radius: 8px;
        text-decoration: none;
        font-weight: bold;
        text-align: center;
        width: 100%;
    }
</style>
""",
    unsafe_allow_html=True,
)

init_db()

try:
    ENG_PASSWORD = st.secrets.get("ENG_PASSWORD", "ali2026")
    MERCHANT_PASSWORD = st.secrets.get("MERCHANT_PASSWORD", "dealer2026")
except Exception:
    ENG_PASSWORD = "ali2026"
    MERCHANT_PASSWORD = "dealer2026"

with st.sidebar:
    st.title("☀️ الطاقة الشمسية الذكية")
    st.caption(f"تصميم وتنفيذ: **{ENG_NAME}**")
    role = st.radio(
        "اختر البوابة:",
        [
            "👤 بوابة العملاء (صمّم منظومتك)",
            "👷‍♂️ بوابة المهندس (إدارة الطلبات والتوريد)",
            "🏪 بوابة الوكلاء والتجار (إضافة المعدات)",
        ],
    )
    st.divider()
    db_status = (
        "سحابية دائمة (PostgreSQL) 🟢"
        if get_db_mode() == "postgres"
        else "محلية تجريبية (SQLite) 🟡"
    )
    st.caption(f"حالة قاعدة البيانات: {db_status}")

products_df = fetch_products_df()

if role == "👤 بوابة العملاء (صمّم منظومتك)":
    render_client_portal(products_df)
elif role == "👷‍♂️ بوابة المهندس (إدارة الطلبات والتوريد)":
    render_engineer_portal(products_df, ENG_PASSWORD)
elif role == "🏪 بوابة الوكلاء والتجار (إضافة المعدات)":
    render_merchant_portal(MERCHANT_PASSWORD)
