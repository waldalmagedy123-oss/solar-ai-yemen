import base64
import math
import urllib.parse
import streamlit as st
from ai_service import analyze_image_with_ai, generate_ai_consultation
from config import ENG_NAME, ENG_PHONE_INTL, ENG_PHONE_LOCAL, GOVERNORATES, OLD_BATTERY_VALUES
from database import insert_order
from diagrams import render_wiring_diagram_image
from pdf_quote import build_quotation_pdf
from solar_math import calculate_cables, fetch_pvgis_data, select_best_equipment


def render_client_portal(products_df):
    st.markdown(
        f"""
        <div class="hero-card">
            <h3 style="margin:0 0 6px 0; color:#fbbf24;">☀️ المستشار الهندسي وسوق منظومات الليثيوم في اليمن</h3>
            <p style="margin:0; font-size:14px; color:#e2e8f0;">
                إشراف وتنفيذ: <b>{ENG_NAME}</b> (مهندس اتصالات وإلكترونيات وأنظمة طاقة) —
                معاينة ميدانية • توريد من الوكلاء المعتمدين • تركيب وحماية هندسية متكاملة
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("📸 هل لديك صورة فاتورة كهرباء أو ملصق جهاز؟ ارفعها ليقرأها الذكاء الاصطناعي"):
        scan_img = st.file_uploader(
            "ارفع صورة الفاتورة أو لوحة مواصفات الجهاز (W / kWh):",
            type=["jpg", "jpeg", "png"],
            key="vision_scan",
        )
        if scan_img is not None:
            if st.button("🔍 استخراج البيانات من الصورة الآن"):
                with st.spinner("جاري قراءة الأرقام والمواصفات من الصورة..."):
                    scan_result = analyze_image_with_ai(scan_img)
                    st.info(scan_result)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.subheader("1️⃣ الموقع والاستهلاك")
        city = st.selectbox("📍 المحافظة:", list(GOVERNORATES.keys()))
        psh, worst_m, pvgis_msg = fetch_pvgis_data(city)
        st.caption(f"الإشعاع الشمسي الفعلي: **{psh} ساعة/يوم** (أقل شهر إنتاجاً: شهر {worst_m}) | {pvgis_msg}")

        calc_method = st.radio(
            "اختر طريقة الحساب:",
            ["قيمة الفاتورة الشهرية (ريال)", "الاستهلاك الشهري (kWh)", "الاستهلاك اليومي (kWh)"],
        )
        if calc_method == "قيمة الفاتورة الشهرية (ريال)":
            bill_yr = st.number_input("مبلغ الفاتورة الشهرية بالريال:", min_value=0, value=31200, step=1000)
            kw_price = st.number_input("سعر الكيلوواط التجاري (ريال):", min_value=1, value=312, step=10)
            base_daily_kwh = (bill_yr / kw_price) / 30.0
            monthly_bill_usd_est = bill_yr / 530.0
        elif calc_method == "الاستهلاك الشهري (kWh)":
            monthly_kwh = st.number_input("الاستهلاك الشهري بالكيلوواط/ساعة:", min_value=0.0, value=100.0, step=5.0)
            base_daily_kwh = monthly_kwh / 30.0
            monthly_bill_usd_est = (monthly_kwh * 312) / 530.0
        else:
            base_daily_kwh = st.number_input("الاستهلاك اليومي بالكيلوواط/ساعة:", min_value=0.5, value=3.5, step=0.5)
            monthly_bill_usd_est = (base_daily_kwh * 30 * 312) / 530.0

    with col2:
        st.subheader("2️⃣ أبعاد المبنى والأسلاك")
        floors = st.number_input("ارتفاع المبنى / عدد الطوابق للسطح (بالمتر):", min_value=3, value=12, step=3)
        dist_pv = st.number_input("المسافة من الألواح إلى موقع الإنفرتر (متر):", min_value=2.0, value=float(floors + 5), step=1.0)
        dist_bat = st.number_input("المسافة بين الإنفرتر والبطارية (متر):", min_value=0.5, value=1.5, step=0.5)
        dist_ac = st.number_input("المسافة من الإنفرتر إلى طبلون المنزل (متر):", min_value=1.0, value=5.0, step=1.0)

    with col3:
        st.subheader("3️⃣ الأجهزة والترقية والاستبدال")
        ex_fridge = st.checkbox("ثلاجة منزلية موفرة (+1.2 kWh/يوم)", value=True)
        ex_washer = st.checkbox("غسالة ملابس أوتوماتيك (+0.8 kWh/يوم)", value=True)
        ex_ac = st.checkbox("مكيف إنفرتر 1.5 طن (+4.5 kWh/يوم)", value=False)
        peak_kw = st.number_input(
            "أعلى حمل متوقع يشتغل معاً في نفس اللحظة (kW):",
            min_value=0.5,
            value=3.8 if ex_ac else 2.5,
            step=0.2,
        )
        old_bat_choice = st.selectbox("🔄 استبدال بطارية قديمة (اختياري):", list(OLD_BATTERY_VALUES.keys()))
        trade_in_credit = OLD_BATTERY_VALUES[old_bat_choice]
        has_existing_gear = st.checkbox("لدي ألواح أو منظومة قديمة أرغب بترقيتها/دمجها", value=False)
        user_notes = st.text_input("ملاحظات إضافية:", placeholder="مثال: لدي ماكينة خياطة...")

    total_daily_kwh = (
        base_daily_kwh
        + (1.2 if ex_fridge else 0)
        + (0.8 if ex_washer else 0)
        + (4.5 if ex_ac else 0)
    )

    req_inv_kw = peak_kw * 1.25
    sys_v = 24 if req_inv_kw <= 3.5 else 48
    req_bat_kwh = (total_daily_kwh * 1.15) / 0.85
    req_pv_watt = (total_daily_kwh * 1000) / (psh * 0.82)

    best_inv = select_best_equipment(products_df, "inverter", req_inv_kw, city, req_voltage=sys_v)
    best_bat = select_best_equipment(products_df, "battery", req_bat_kwh, city, req_voltage=sys_v)
    best_panel = select_best_equipment(products_df, "panel", 550, city)

    if best_inv is not None and best_bat is not None and best_panel is not None:
        num_panels = max(2, math.ceil(req_pv_watt / float(best_panel["spec_value"])))
        total_pv_kw = (num_panels * float(best_panel["spec_value"])) / 1000.0

        cables_info = calculate_cables(sys_v, float(best_inv["spec_value"]), dist_pv, dist_bat, dist_ac)
        protection_and_frames = 90.0 + (num_panels * 15.0)
        cables_and_acc_total = round(cables_info["total_cables_cost"] + protection_and_frames, 1)

        panels_cost = num_panels * float(best_panel["landed_price"])
        inv_cost = float(best_inv["landed_price"])
        bat_cost = float(best_bat["landed_price"])
        hardware_subtotal = panels_cost + inv_cost + bat_cost + cables_and_acc_total

        eng_labor_fee = round(hardware_subtotal * 0.12, 1)
        merchant_commissions = round(
            (num_panels * float(best_panel["commission_usd"]))
            + float(best_inv["commission_usd"])
            + float(best_bat["commission_usd"]),
            1,
        )
        total_eng_earnings = round(eng_labor_fee + merchant_commissions, 1)

        grand_total = max(100.0, round(hardware_subtotal + eng_labor_fee - trade_in_credit, 0))

        ideal_panels = num_panels + 2
        ideal_bat = select_best_equipment(products_df, "battery", req_bat_kwh * 1.4, city, req_voltage=sys_v)
        if ideal_bat is None:
            ideal_bat = best_bat
        ideal_hw = (
            (ideal_panels * float(best_panel["landed_price"]))
            + inv_cost
            + float(ideal_bat["landed_price"])
            + cables_and_acc_total
            + 30.0
        )
        ideal_total = max(100.0, round(ideal_hw * 1.12 - trade_in_credit, 0))

        est_monthly_savings = max(monthly_bill_usd_est * 1.2, 25.0)
        payback_years = round(grand_total / (est_monthly_savings * 12.0), 1)

        st.divider()
        st.success(f"✅ تم تصميم المنظومة لمحافظة **{city}** لتغطية **{total_daily_kwh:.1f} kWh/يوم**")

        st.subheader("⚖️ مقارنة الخيارات المتاحة لمنزلك")
        pkg1, pkg2 = st.columns(2)
        with pkg1:
            st.info(f"""
            **1️⃣ الخيار القياسي الاقتصادي: `${grand_total:,.0f}`**
            * **الإنفرتر:** {best_inv['brand_model']} ({sys_v}V)
            * **البطارية:** {best_bat['brand_model']} ({best_bat['spec_value']} kWh)
            * **الألواح:** {num_panels} ألواح ({total_pv_kw:.2f} kWp)
            * **فترة الاسترداد التقديرية:** ~{payback_years} سنة
            """)
        with pkg2:
            st.success(f"""
            **2️⃣ الخيار المثالي (راحة أعلى في الأيام الغائمة): `${ideal_total:,.0f}`**
            * **الإنفرتر:** {best_inv['brand_model']} ({sys_v}V)
            * **البطارية:** {ideal_bat['brand_model']} ({ideal_bat['spec_value']} kWh)
            * **الألواح:** {ideal_panels} ألواح ({(ideal_panels * float(best_panel['spec_value']))/1000:.2f} kWp)
            * **الميزة:** مخزون طاقة احتياطي أكبر وتحمل أفضل للغيوم والتوسع
            """)

        render_wiring_diagram_image(
            num_panels,
            float(best_panel["spec_value"]),
            cables_info["pv_mm2"],
            dist_pv,
            best_inv["brand_model"],
            sys_v,
            best_bat["brand_model"],
            float(best_bat["spec_value"]),
            cables_info["bat_mm2"],
            dist_bat,
            cables_info["ac_mm2"],
        )

        with st.expander("💳 حاسبة خطة الدفع / الأقساط التقديرية"):
            inst_c1, inst_c2, inst_c3 = st.columns(3)
            with inst_c1:
                down_pct = st.slider("نسبة الدفعة المقدمة (%):", 30, 80, 50, step=10)
            with inst_c2:
                months = st.selectbox("مدة التقسيط (بالأشهر):", [3, 6, 9, 12], index=1)
            with inst_c3:
                down_payment = round(grand_total * (down_pct / 100.0), 0)
                remaining = grand_total - down_payment
                monthly_installment = round(remaining / months, 1)
                st.metric("القسط الشهري التقديري", f"${monthly_installment:,.1f}/شهر", f"مقدم ${down_payment:,.0f}")

        if trade_in_credit > 0:
            st.caption(f"♻️ تم خصم **${trade_in_credit:,.0f}** قيمة تقديرية لاستبدال ({old_bat_choice}).")

        if has_existing_gear:
            st.warning(
                "⚠️ **ملاحظة الترقية والدمج:** لا يُنصح بخلط بطاريات قديمة"
                " (رصاص/جل) مع بطاريات الليثيوم الجديدة على نفس بنك التخزين؛ يُفضّل"
                " الاعتماد على الليثيوم كمنظومة تخزين مستقلة وفحص توافق الألواح"
                " القديمة مع جهد الـ MPPT أثناء المعاينة."
            )

        img_cols = st.columns(3)
        for idx, (title, item) in enumerate([
            ("الإنفرتر المختار", best_inv),
            ("بطارية الليثيوم المختارة", best_bat),
            ("اللوح الشمسي المختار", best_panel),
        ]):
            with img_cols[idx]:
                st.markdown(f"**{title}:** {item['brand_model']}")
                if item.get("image_base64"):
                    st.image(base64.b64decode(item["image_base64"]), use_container_width=True)

        if st.button("🤖 اطلب تحليل المستشار الذكي (Gemini AI) لهذه المنظومة"):
            with st.spinner("جاري تحليل الأحمال والجدوى الاقتصادية..."):
                ai_text = generate_ai_consultation(
                    city,
                    total_daily_kwh,
                    peak_kw,
                    best_inv["brand_model"],
                    best_bat["brand_model"],
                    num_panels,
                    best_panel["brand_model"],
                    grand_total,
                    payback_years,
                    user_notes,
                )
                st.markdown(ai_text)

        st.subheader(f"📄 تحميل عرض السعر أو التواصل المباشر ({ENG_NAME})")
        c_info1, c_info2 = st.columns(2)
        with c_info1:
            c_name = st.text_input("الاسم الكامل (يُطبع في عرض السعر):")
        with c_info2:
            c_phone = st.text_input("رقم الواتساب / الهاتف:")

        pdf_bytes = build_quotation_pdf(
            client_name=c_name,
            client_phone=c_phone,
            city=city,
            daily_kwh=total_daily_kwh,
            psh=psh,
            inv_model=best_inv["brand_model"],
            sys_v=sys_v,
            bat_model=best_bat["brand_model"],
            bat_kwh=float(best_bat["spec_value"]),
            num_panels=num_panels,
            panel_model=best_panel["brand_model"],
            total_pv_kw=total_pv_kw,
            cables_info=cables_info,
            dist_pv=dist_pv,
            dist_bat=dist_bat,
            dist_ac=dist_ac,
            panels_cost=panels_cost,
            inv_cost=inv_cost,
            bat_cost=bat_cost,
            cables_and_acc_cost=cables_and_acc_total,
            eng_and_install_cost=eng_labor_fee,
            trade_in_credit=trade_in_credit,
            grand_total=grand_total,
            payback_years=payback_years,
            has_existing_gear=has_existing_gear,
            engineer_name=ENG_NAME,
            engineer_phone=ENG_PHONE_LOCAL,
        )

        btn_col1, btn_col2, btn_col3 = st.columns(3)
        with btn_col1:
            st.download_button(
                label="📄 تحميل عرض السعر (PDF)",
                data=pdf_bytes,
                file_name=f"عرض_سعر_طاقة_شمسية_{city}.pdf",
                mime="application/pdf",
            )
        with btn_col2:
            wa_summary = (
                f"مرحباً {ENG_NAME}، صممت منظومة على المنصة:\n"
                f"- الاسم: {c_name if c_name else 'عميل'}\n"
                f"- المحافظة: {city}\n"
                f"- الاستهلاك اليومي: {total_daily_kwh:.1f} kWh\n"
                f"- المنظومة: {best_inv['brand_model']} + {best_bat['brand_model']} + {num_panels} ألواح\n"
                f"- التكلفة التقديرية: ${grand_total:,.0f}\n"
                "أرغب بالتنسيق للمعاينة والتركيب."
            )
            wa_link = f"https://wa.me/{ENG_PHONE_INTL}?text={urllib.parse.quote(wa_summary)}"
            st.markdown(
                f'<a href="{wa_link}" target="_blank" class="wa-btn">💬 إرسال الملخص للمهندس عبر واتساب</a>',
                unsafe_allow_html=True,
            )
        with btn_col3:
            if st.button("✅ تسجيل الطلب في المنصة"):
                if not c_name.strip() or not c_phone.strip():
                    st.error("يرجى إدخال الاسم ورقم الهاتف لإرسال الطلب.")
                else:
                    order_summary = {
                        "panel": f"{num_panels}x {best_panel['brand_model']} | التاجر: {best_panel['merchant_name']} ({best_panel['merchant_phone']}) | سعر الوحدة شامل التوصيل: ${best_panel['landed_price']}",
                        "inverter": f"{best_inv['brand_model']} | التاجر: {best_inv['merchant_name']} ({best_inv['merchant_phone']}) | السعر شامل التوصيل: ${best_inv['landed_price']}",
                        "battery": f"{best_bat['brand_model']} | التاجر: {best_bat['merchant_name']} ({best_bat['merchant_phone']}) | السعر شامل التوصيل: ${best_bat['landed_price']}",
                        "cables": f"PV: {dist_pv}m ({cables_info['pv_mm2']}) | Bat: {dist_bat}m ({cables_info['bat_mm2']}) | AC: {dist_ac}m ({cables_info['ac_mm2']})",
                        "old_battery_trade_in": f"{old_bat_choice} (-${trade_in_credit})",
                        "eng_labor_fee": f"${eng_labor_fee}",
                        "merchant_commissions": f"${merchant_commissions}",
                    }
                    insert_order(
                        c_name.strip(),
                        c_phone.strip(),
                        city,
                        round(total_daily_kwh, 2),
                        order_summary,
                        trade_in_credit,
                        grand_total,
                        total_eng_earnings,
                        merchant_commissions,
                    )
                    st.balloons()
                    st.success(f"تم تسجيل طلبك بنجاح! سيتواصل معك **{ENG_NAME}** قريباً للمعاينة والتركيب.")
    else:
        st.warning("لا تتوفر حالياً معدات مطابقة لهذه السعة الكبيرة في قاعدة البيانات.")
        
