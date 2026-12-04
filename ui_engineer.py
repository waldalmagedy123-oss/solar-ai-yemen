import json
import streamlit as st
from config import ENG_NAME
from database import delete_product, fetch_orders_df, update_order_status


def render_engineer_portal(products_df, eng_password: str):
    st.header("👷‍♂️ لوحة تحكم المهندس: الطلبات والعمولات وإدارة المخزون")
    pwd = st.text_input("أدخل كلمة مرور المهندس:", type="password")
    if pwd != eng_password:
        st.info("هذه البوابة مخصصة للمهندس المشرف.")
        st.stop()

    orders_df = fetch_orders_df()
    st.subheader(f"📦 طلبات العملاء الواردة ({len(orders_df)})")

    if not orders_df.empty:
        tot_proj_val = orders_df["total_price_usd"].sum()
        tot_eng_earn = orders_df["eng_profit_usd"].sum()
        k1, k2, k3 = st.columns(3)
        k1.metric("إجمالي قيمة المشاريع", f"${tot_proj_val:,.0f}")
        k2.metric("إجمالي أتعابك وعمولاتك", f"${tot_eng_earn:,.1f}")
        k3.metric("عدد الطلبات", f"{len(orders_df)}")

        for _, row in orders_df.iterrows():
            with st.expander(
                f"طلب #{row['id']} | {row['client_name']} ({row['client_phone']}) -"
                f" {row['client_city']} | الإجمالي: ${row['total_price_usd']:,.0f}"
                f" | الحالة: {row['status']}"
            ):
                st.write(
                    f"**الاستهلاك اليومي:** {row['daily_kwh']} kWh/يوم | **أتعابك"
                    f" وعمولاتك من هذا الطلب:** `${row['eng_profit_usd']:,.1f}`"
                )
                summary = (
                    json.loads(row["system_summary"])
                    if isinstance(row["system_summary"], str)
                    else row["system_summary"]
                )
                st.json(summary)

                st_col1, st_col2 = st.columns([2, 1])
                with st_col1:
                    statuses = [
                        "جديد - بانتظار التواصل",
                        "تمت المعاينة الميدانية",
                        "جاري التوريد من الوكلاء",
                        "مكتمل التركيب والتشغيل",
                    ]
                    cur_idx = statuses.index(row["status"]) if row["status"] in statuses else 0
                    new_st = st.selectbox("تحديث حالة الطلب:", statuses, index=cur_idx, key=f"st_{row['id']}")
                with st_col2:
                    st.write("")
                    st.write("")
                    if st.button("حفظ الحالة", key=f"btn_st_{row['id']}"):
                        update_order_status(int(row["id"]), new_st)
                        st.success("تم تحديث الحالة!")
                        st.rerun()

                wa_msg = (
                    f"مرحباً أستاذ {row['client_name']}، معك {ENG_NAME} بخصوص"
                    f" منظومة الطاقة الشمسية في {row['client_city']} (الإجمالي"
                    f" ${row['total_price_usd']:,.0f}). متى يناسبك موعد المعاينة؟"
                )
                st.text_area("رسالة واتساب للعميل:", wa_msg, height=75, key=f"wa_{row['id']}")
    else:
        st.info("لا توجد طلبات مسجلة حتى الآن.")

    st.divider()
    st.subheader("📋 إدارة معدات الوكلاء والعمولات")
    st.dataframe(products_df.drop(columns=["image_base64"], errors="ignore"), use_container_width=True)

    if not products_df.empty:
        del_col1, del_col2 = st.columns([3, 1])
        with del_col1:
            del_id = st.selectbox(
                "اختر منتجاً لحذفه من السوق:",
                products_df["id"].tolist(),
                format_func=lambda x: (
                    f"#{x} - {products_df[products_df['id']==x]['brand_model'].values[0]}"
                    f" ({products_df[products_df['id']==x]['merchant_name'].values[0]})"
                ),
            )
        with del_col2:
            st.write("")
            st.write("")
            if st.button("🗑️ حذف المنتج"):
                delete_product(int(del_id))
                st.success("تم حذف المنتج.")
                st.rerun()
