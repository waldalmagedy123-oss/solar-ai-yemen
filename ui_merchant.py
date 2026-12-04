import json
import streamlit as st
from config import GOVERNORATES
from database import insert_product
from solar_math import image_to_base64


def render_merchant_portal(merchant_password: str):
    st.header("🏪 بوابة الوكلاء والموردين المعتمدين")
    m_pwd = st.text_input("أدخل رمز الدخول الخاص بالتجار:", type="password")
    if m_pwd != merchant_password:
        st.info("يرجى إدخال رمز الوكيل المعتمد لإضافة معداتك.")
        st.stop()

    with st.form("merchant_add_form"):
        c1, c2 = st.columns(2)
        with c1:
            m_name = st.text_input("اسم الشركة / الوكيل:")
            m_phone = st.text_input("رقم الواتساب / الهاتف للتوريد:")
            m_city = st.selectbox("مقر المستودع الرئيسي:", list(GOVERNORATES.keys()))
            cat = st.selectbox(
                "نوع المعدة:",
                ["panel", "inverter", "battery"],
                format_func=lambda x: {
                    "panel": "لوح شمسي (Panel)",
                    "inverter": "إنفرتر هايبرد (Inverter)",
                    "battery": "بطارية ليثيوم (Battery)",
                }[x],
            )
        with c2:
            brand = st.text_input("الماركة والموديل الدقيق:")
            spec = st.number_input("القدرة/السعة (واط للوح، kW للإنفرتر، kWh للبطارية):", min_value=0.1, step=0.1)
            volt = st.selectbox("فولتية النظام (0 للألواح):", [0, 12, 24, 48])
            price = st.number_input("سعر القطعة الأساسي بالدولار ($):", min_value=1.0, step=5.0)
            comm = st.number_input("عمولة المهندس على هذه القطعة ($ - سرية):", min_value=0.0, value=15.0, step=5.0)
            uploaded_img = st.file_uploader("ارفع صورة المنتج (اختياري):", type=["jpg", "jpeg", "png"])

        st.markdown("**🚚 تكلفة التوصيل لكل محافظة ($):**")
        fee_cols = st.columns(4)
        fees_dict = {}
        for i, gov in enumerate(GOVERNORATES.keys()):
            with fee_cols[i % 4]:
                fees_dict[gov] = st.number_input(f"إلى {gov}:", min_value=0.0, value=10.0, step=2.0, key=f"fee_{gov}")

        if st.form_submit_button("💾 نشر المعدة في المنصة"):
            if not m_name or not brand:
                st.error("يرجى تعبئة اسم الوكيل والموديل.")
            else:
                img_b64 = image_to_base64(uploaded_img)
                insert_product((
                    m_name,
                    m_phone,
                    m_city,
                    cat,
                    brand,
                    spec,
                    volt,
                    price,
                    comm,
                    json.dumps(fees_dict, ensure_ascii=False),
                    img_b64,
                ))
                st.success(f"✅ تم نشر **{brand}** بنجاح!")
