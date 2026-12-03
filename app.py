import base64
import json
import math
import urllib.parse
from engine import (
    GOVERNORATES,
    OLD_BATTERY_VALUES,
    analyze_image_with_ai,
    calculate_cables,
    delete_product,
    fetch_orders_df,
    fetch_pvgis_data,
    fetch_products_df,
    generate_ai_consultation,
    get_db_mode,
    image_to_base64,
    init_db,
    insert_order,
    insert_product,
    select_best_equipment,
    update_order_status,
)
from pdf_quote import build_quotation_pdf
import streamlit as st

st.set_page_config(
    page_title="المستشار الهندسي وسوق الطاقة الشمسية | م. علي المجيدي",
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

ENG_PHONE_INTL = "967772209781"
ENG_PHONE_LOCAL = "772209781"

try:
  ENG_PASSWORD = st.secrets.get("ENG_PASSWORD", "ali2026")
  MERCHANT_PASSWORD = st.secrets.get("MERCHANT_PASSWORD", "dealer2026")
except Exception:
  ENG_PASSWORD = "ali2026"
  MERCHANT_PASSWORD = "dealer2026"


def render_wiring_diagram_svg(
    num_panels, panel_w, pv_mm2, dist_pv, inv_model, sys_v, bat_model, bat_mm2, dist_bat, ac_mm2
):
  """مخطط هندسي بصري لتوزيع وتوصيل مكونات المنظومة"""
  svg_html = f"""
    <div style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:10px; padding:12px; margin:10px 0; text-align:center; direction:ltr;">
      <div style="font-weight:bold; color:#0f172a; margin-bottom:8px; direction:rtl;">🔌 المخطط التخطيطي لتوصيل وتوزيع المنظومة</div>
      <svg viewBox="0 0 820 210" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg">
        <!-- PV Array -->
        <rect x="15" y="25" width="160" height="75" rx="10" fill="#dbeafe" stroke="#2563eb" stroke-width="2"/>
        <text x="95" y="55" font-size="13" font-weight="bold" text-anchor="middle" fill="#1e3a8a">PV Solar Array</text>
        <text x="95" y="75" font-size="11" text-anchor="middle" fill="#1e40af">{num_panels}x {int(panel_w)}W (Series)</text>

        <!-- Line PV -> Inverter -->
        <line x1="175" y1="62" x2="310" y2="62" stroke="#dc2626" stroke-width="3"/>
        <rect x="200" y="38" width="85" height="20" rx="4" fill="#fee2e2"/>
        <text x="242" y="52" font-size="10" font-weight="bold" text-anchor="middle" fill="#991b1b">DC {pv_mm2} ({dist_pv}m)</text>
        <text x="242" y="78" font-size="9" text-anchor="middle" fill="#475569">DC Breaker + SPD</text>

        <!-- Hybrid Inverter -->
        <rect x="310" y="20" width="190" height="90" rx="12" fill="#fef3c7" stroke="#d97706" stroke-width="2.5"/>
        <text x="405" y="50" font-size="13" font-weight="bold" text-anchor="middle" fill="#92400e">Hybrid Inverter</text>
        <text x="405" y="70" font-size="10" text-anchor="middle" fill="#78350f">{inv_model[:24]}</text>
        <text x="405" y="88" font-size="10" font-weight="bold" text-anchor="middle" fill="#b45309">System: {sys_v}V DC</text>

        <!-- Line Inverter -> Home DB -->
        <line x1="500" y1="62" x2="640" y2="62" stroke="#16a34a" stroke-width="3"/>
        <rect x="525" y="38" width="90" height="20" rx="4" fill="#dcfce7"/>
        <text x="570" y="52" font-size="10" font-weight="bold" text-anchor="middle" fill="#166534">AC {ac_mm2} 220V</text>
        <text x="570" y="78" font-size="9" text-anchor="middle" fill="#475569">AC Breakers + ATS</text>

        <!-- Home Distribution Board -->
        <rect x="640" y="25" width="165" height="75" rx="10" fill="#dcfce7" stroke="#15803d" stroke-width="2"/>
        <text x="722" y="55" font-size="13" font-weight="bold" text-anchor="middle" fill="#14532d">Home Loads (DB)</text>
        <text x="722" y="75" font-size="11" text-anchor="middle" fill="#166534">220V AC + Earthing</text>

        <!-- Line Inverter <-> Battery -->
        <line x1="405" y1="110" x2="405" y2="145" stroke="#0284c7" stroke-width="4"/>
        <text x="515" y="132" font-size="10" font-weight="bold" text-anchor="middle" fill="#0369a1">Bat Cable: {bat_mm2} ({dist_bat}m) + DC Fuse</text>

        <!-- LiFePO4 Battery -->
        <rect x="295" y="145" width="220" height="55" rx="10" fill="#e0f2fe" stroke="#0284c7" stroke-width="2"/>
        <text x="405" y="168" font-size="12" font-weight="bold" text-anchor="middle" fill="#0c4a6e">LiFePO4 Battery + BMS</text>
        <text x="405" y="186" font-size="10" text-anchor="middle" fill="#0369a1">{bat_model[:28]}</text>
      </svg>
    </div>
    """
  st.markdown(svg_html, unsafe_allow_html=True)


with st.sidebar:
  st.title("☀️ الطاقة الشمسية الذكية")
  st.caption("تصميم وتنفيذ: **م. علي المجيدي**")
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

# ==========================================================
# 1. بوابة العملاء
# ==========================================================
if role == "👤 بوابة العملاء (صمّم منظومتك)":
  st.markdown(
      """
      <div class="hero-card">
          <h3 style="margin:0 0 6px 0; color:#fbbf24;">☀️ المستشار الهندسي وسوق منظومات الليثيوم في اليمن</h3>
          <p style="margin:0; font-size:14px; color:#e2e8f0;">
              إشراف وتنفيذ: <b>م. علي المجيدي</b> (مهندس اتصالات وإلكترونيات وأنظمة طاقة) —
              معاينة ميدانية • توريد من الوكلاء المعتمدين • تركيب وحماية هندسية متكاملة
          </p>
      </div>
      """,
      unsafe_allow_html=True,
  )

  # ميزة قراءة صورة الفاتورة أو ملصق الجهاز بالذكاء الاصطناعي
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
    st.caption(
        f"الإشعاع الشمسي الفعلي: **{psh} ساعة/يوم** (أقل شهر إنتاجاً: شهر"
        f" {worst_m}) | {pvgis_msg}"
    )

    calc_method = st.radio(
        "اختر طريقة الحساب:",
        [
            "قيمة الفاتورة الشهرية (ريال)",
            "الاستهلاك الشهري (kWh)",
            "الاستهلاك اليومي (kWh)",
        ],
    )
    if calc_method == "قيمة الفاتورة الشهرية (ريال)":
      bill_yr = st.number_input(
          "مبلغ الفاتورة الشهرية بالريال:", min_value=0, value=31200, step=1000
      )
      kw_price = st.number_input(
          "سعر الكيلوواط التجاري (ريال):", min_value=1, value=312, step=10
      )
      base_daily_kwh = (bill_yr / kw_price) / 30.0
      monthly_bill_usd_est = bill_yr / 530.0
    elif calc_method == "الاستهلاك الشهري (kWh)":
      monthly_kwh = st.number_input(
          "الاستهلاك الشهري بالكيلوواط/ساعة:", min_value=0.0, value=100.0, step=5.0
      )
      base_daily_kwh = monthly_kwh / 30.0
      monthly_bill_usd_est = (monthly_kwh * 312) / 530.0
    else:
      base_daily_kwh = st.number_input(
          "الاستهلاك اليومي بالكيلوواط/ساعة:", min_value=0.5, value=3.5, step=0.5
      )
      monthly_bill_usd_est = (base_daily_kwh * 30 * 312) / 530.0

  with col2:
    st.subheader("2️⃣ أبعاد المبنى والأسلاك")
    floors = st.number_input(
        "ارتفاع المبنى / عدد الطوابق للسطح (بالمتر):", min_value=3, value=12, step=3
    )
    dist_pv = st.number_input(
        "المسافة من الألواح إلى موقع الإنفرتر (متر):",
        min_value=2.0,
        value=float(floors + 5),
        step=1.0,
    )
    dist_bat = st.number_input(
        "المسافة بين الإنفرتر والبطارية (متر):", min_value=0.5, value=1.5, step=0.5
    )
    dist_ac = st.number_input(
        "المسافة من الإنفرتر إلى طبلون المنزل (متر):",
        min_value=1.0,
        value=5.0,
        step=1.0,
    )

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
    old_bat_choice = st.selectbox(
        "🔄 استبدال بطارية قديمة (اختياري):",
        list(OLD_BATTERY_VALUES.keys()),
    )
    trade_in_credit = OLD_BATTERY_VALUES[old_bat_choice]
    has_existing_gear = st.checkbox(
        "لدي ألواح أو منظومة قديمة أرغب بترقيتها/دمجها", value=False
    )
    user_notes = st.text_input(
        "ملاحظات إضافية:", placeholder="مثال: لدي ماكينة خياطة..."
    )

  total_daily_kwh = (
      base_daily_kwh
      + (1.2 if ex_fridge else 0)
      + (0.8 if ex_washer else 0)
      + (4.5 if ex_ac else 0)
  )

  # --- حساب الباقة الأساسية (الاقتصادية المدروسة) ---
  req_inv_kw = peak_kw * 1.25
  sys_v = 24 if req_inv_kw <= 3.5 else 48
  req_bat_kwh = (total_daily_kwh * 1.15) / 0.85
  req_pv_watt = (total_daily_kwh * 1000) / (psh * 0.82)

  best_inv = select_best_equipment(
      products_df, "inverter", req_inv_kw, city, req_voltage=sys_v
  )
  best_bat = select_best_equipment(
      products_df, "battery", req_bat_kwh, city, req_voltage=sys_v
  )
  best_panel = select_best_equipment(products_df, "panel", 550, city)

  if best_inv is not None and best_bat is not None and best_panel is not None:
    num_panels = max(2, math.ceil(req_pv_watt / float(best_panel["spec_value"])))
    total_pv_kw = (num_panels * float(best_panel["spec_value"])) / 1000.0

    cables_info = calculate_cables(
        sys_v, float(best_inv["spec_value"]), dist_pv, dist_bat, dist_ac
    )
    protection_and_frames = 90.0 + (num_panels * 15.0)
    cables_and_acc_total = round(
        cables_info["total_cables_cost"] + protection_and_frames, 1
    )

    panels_cost = num_panels * float(best_panel["landed_price"])
    inv_cost = float(best_inv["landed_price"])
    bat_cost = float(best_bat["landed_price"])
    hardware_subtotal = (
        panels_cost + inv_cost + bat_cost + cables_and_acc_total
    )

    eng_labor_fee = round(hardware_subtotal * 0.12, 1)
    merchant_commissions = round(
        (num_panels * float(best_panel["commission_usd"]))
        + float(best_inv["commission_usd"])
        + float(best_bat["commission_usd"]),
        1,
    )
    total_eng_earnings = round(eng_labor_fee + merchant_commissions, 1)

    grand_total = max(
        100.0, round(hardware_subtotal + eng_labor_fee - trade_in_credit, 0)
    )

    # --- حساب الباقة المثالية الموسعة (للمقارنة جنباً إلى جنب) ---
    ideal_panels = num_panels + 2
    ideal_bat = select_best_equipment(
        products_df, "battery", req_bat_kwh * 1.4, city, req_voltage=sys_v
    )
    if ideal_bat is None:
      ideal_bat = best_bat
    ideal_hw = (
        (ideal_panels * float(best_panel["landed_price"]))
        + inv_cost
        + float(ideal_bat["landed_price"])
        + cables_and_acc_total
        + 30.0
    )
    ideal_total = max(
        100.0, round(ideal_hw * 1.12 - trade_in_credit, 0)
    )

    est_monthly_savings = max(monthly_bill_usd_est * 1.2, 25.0)
    payback_years = round(grand_total / (est_monthly_savings * 12.0), 1)

    st.divider()
    st.success(
        f"✅ تم تصميم المنظومة لمحافظة **{city}** لتغطية"
        f" **{total_daily_kwh:.1f} kWh/يوم**"
    )

    # مقارنة بين الباقة الاقتصادية والباقة المثالية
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

    # المخطط التخطيطي لتوصيل وتوزيع المنظومة
    render_wiring_diagram_svg(
        num_panels,
        best_panel["spec_value"],
        cables_info["pv_mm2"],
        dist_pv,
        best_inv["brand_model"],
        sys_v,
        best_bat["brand_model"],
        cables_info["bat_mm2"],
        dist_bat,
        cables_info["ac_mm2"],
    )

    # حاسبة خطة الدفع / الأقساط الميسّرة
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
      st.caption(
          f"♻️ تم خصم **${trade_in_credit:,.0f}** قيمة تقديرية لاستبدال"
          f" ({old_bat_choice})."
      )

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
          st.image(
              base64.b64decode(item["image_base64"]), use_container_width=True
          )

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

    st.subheader("📄 تحميل عرض السعر أو التواصل المباشر (م. علي المجيدي)")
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
        engineer_name="م. علي المجيدي",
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
          f"مرحباً م. علي المجيدي، صممت منظومة على المنصة:\n"
          f"- الاسم: {c_name if c_name else 'عميل'}\n"
          f"- المحافظة: {city}\n"
          f"- الاستهلاك اليومي: {total_daily_kwh:.1f} kWh\n"
          f"- المنظومة: {best_inv['brand_model']} + {best_bat['brand_model']} + {num_panels} ألواح\n"
          f"- التكلفة التقديرية: ${grand_total:,.0f}\n"
          f"أرغب بالتنسيق للمعاينة والتركيب."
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
              "panel": (
                  f"{num_panels}x {best_panel['brand_model']} | التاجر:"
                  f" {best_panel['merchant_name']}"
                  f" ({best_panel['merchant_phone']}) | سعر الوحدة شامل التوصيل:"
                  f" ${best_panel['landed_price']}"
              ),
              "inverter": (
                  f"{best_inv['brand_model']} | التاجر:"
                  f" {best_inv['merchant_name']} ({best_inv['merchant_phone']})"
                  f" | السعر شامل التوصيل: ${best_inv['landed_price']}"
              ),
              "battery": (
                  f"{best_bat['brand_model']} | التاجر:"
                  f" {best_bat['merchant_name']} ({best_bat['merchant_phone']})"
                  f" | السعر شامل التوصيل: ${best_bat['landed_price']}"
              ),
              "cables": (
                  f"PV: {dist_pv}m ({cables_info['pv_mm2']}) | Bat:"
                  f" {dist_bat}m ({cables_info['bat_mm2']}) | AC: {dist_ac}m"
                  f" ({cables_info['ac_mm2']})"
              ),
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
          st.success(
              "تم تسجيل طلبك بنجاح! سيتواصل معك **م. علي المجيدي** قريباً"
              " للمعاينة والتركيب."
          )
  else:
    st.warning(
        "لا تتوفر حالياً معدات مطابقة لهذه السعة الكبيرة في قاعدة البيانات."
    )

elif role == "👷‍♂️ بوابة المهندس (إدارة الطلبات والتوريد)":
  st.header("👷‍♂️ لوحة تحكم المهندس: الطلبات والعمولات وإدارة المخزون")
  pwd = st.text_input("أدخل كلمة مرور المهندس:", type="password")
  if pwd != ENG_PASSWORD:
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
          cur_idx = (
              statuses.index(row["status"]) if row["status"] in statuses else 0
          )
          new_st = st.selectbox(
              "تحديث حالة الطلب:", statuses, index=cur_idx, key=f"st_{row['id']}"
          )
        with st_col2:
          st.write("")
          st.write("")
          if st.button("حفظ الحالة", key=f"btn_st_{row['id']}"):
            update_order_status(int(row["id"]), new_st)
            st.success("تم تحديث الحالة!")
            st.rerun()

        wa_msg = (
            f"مرحباً أستاذ {row['client_name']}، معك م. علي المجيدي بخصوص"
            f" منظومة الطاقة الشمسية في {row['client_city']} (الإجمالي"
            f" ${row['total_price_usd']:,.0f}). متى يناسبك موعد المعاينة؟"
        )
        st.text_area(
            "رسالة واتساب للعميل:", wa_msg, height=75, key=f"wa_{row['id']}"
        )
  else:
    st.info("لا توجد طلبات مسجلة حتى الآن.")

  st.divider()
  st.subheader("📋 إدارة معدات الوكلاء والعمولات")
  st.dataframe(
      products_df.drop(columns=["image_base64"], errors="ignore"),
      use_container_width=True,
  )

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

elif role == "🏪 بوابة الوكلاء والتجار (إضافة المعدات)":
  st.header("🏪 بوابة الوكلاء والموردين المعتمدين")
  m_pwd = st.text_input("أدخل رمز الدخول الخاص بالتجار:", type="password")
  if m_pwd != MERCHANT_PASSWORD:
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
      spec = st.number_input(
          "القدرة/السعة (واط للوح، kW للإنفرتر، kWh للبطارية):",
          min_value=0.1,
          step=0.1,
      )
      volt = st.selectbox("فولتية النظام (0 للألواح):", [0, 12, 24, 48])
      price = st.number_input(
          "سعر القطعة الأساسي بالدولار ($):", min_value=1.0, step=5.0
      )
      comm = st.number_input(
          "عمولة المهندس على هذه القطعة ($ - سرية):",
          min_value=0.0,
          value=15.0,
          step=5.0,
      )
      uploaded_img = st.file_uploader(
          "ارفع صورة المنتج (اختياري):", type=["jpg", "jpeg", "png"]
      )

    st.markdown("**🚚 تكلفة التوصيل لكل محافظة ($):**")
    fee_cols = st.columns(4)
    fees_dict = {}
    for i, gov in enumerate(GOVERNORATES.keys()):
      with fee_cols[i % 4]:
        fees_dict[gov] = st.number_input(
            f"إلى {gov}:", min_value=0.0, value=10.0, step=2.0, key=f"fee_{gov}"
        )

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

