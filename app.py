import base64
import json
import math
from engine import (
    GOVERNORATES,
    calculate_cables,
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
# 1. بوابة العملاء (المستخدم العادي)
# ==========================================================
if role == "👤 بوابة العملاء (صمّم منظومتك)":
  st.header("☀️ صمّم منظومة الليثيوم لمنزلك واحصل على أفضل أسعار السوق")
  st.write(
      "أدخل بيانات موقعك واستهلاكك، وسيقوم المحرك الهندسي بحساب المواصفات"
      " والأسلاك والبحث عن أرخص الأسعار المعتمدة لدى الوكلاء."
  )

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
    elif calc_method == "الاستهلاك الشهري (kWh)":
      monthly_kwh = st.number_input(
          "الاستهلاك الشهري بالكيلوواط/ساعة:", min_value=0.0, value=100.0, step=5.0
      )
      base_daily_kwh = monthly_kwh / 30.0
    else:
      base_daily_kwh = st.number_input(
          "الاستهلاك اليومي بالكيلوواط/ساعة:", min_value=0.5, value=3.5, step=0.5
      )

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
    st.subheader("3️⃣ الأجهزة الإضافية بعد الاستغناء")
    ex_fridge = st.checkbox("ثلاجة منزلية موفرة (+1.2 kWh/يوم)", value=True)
    ex_washer = st.checkbox("غسالة ملابس أوتوماتيك (+0.8 kWh/يوم)", value=True)
    ex_ac = st.checkbox("مكيف إنفرتر 1.5 طن (+4.5 kWh/يوم)", value=False)
    peak_kw = st.number_input(
        "أعلى حمل متوقع يشتغل معاً في نفس اللحظة (kW):",
        min_value=0.5,
        value=3.8 if ex_ac else 2.5,
        step=0.2,
    )
    user_notes = st.text_input(
        "ملاحظاتك أو أجهزة أخرى (اختياري):",
        placeholder="مثال: لدي ماكينة خياطة أو مضخة ماء...",
    )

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

    eng_profit = round(hardware_subtotal * 0.12, 1)
    grand_total = round(hardware_subtotal + eng_profit, 0)

    st.divider()
    st.success(
        f"✅ تم تصميم المنظومة المثالية لمحافظة **{city}** لتغطية"
        f" **{total_daily_kwh:.1f} kWh/يوم**"
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("الإنفرتر الهجين", best_inv["brand_model"], f"نظام {sys_v}V")
    m2.metric(
        "بطارية الليثيوم",
        best_bat["brand_model"],
        f"{best_bat['spec_value']} kWh",
    )
    m3.metric(
        "الألواح الشمسية",
        f"{num_panels} × {best_panel['brand_model']}",
        f"إجمالي {total_pv_kw:.2f} kWp",
    )
    m4.metric("التكلفة الإجمالية الجاهزة للتشغيل", f"${grand_total:,.0f}")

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

    st.info(f"""
        **📐 الدليل الهندسي لترتيب المعدات وتمديد الأسلاك في منزلك:**
        1. **موقع الإنفرتر والبطارية:** يُثبّت الإنفرتر والبطارية في مكان مظلل وجيد التهوية قريباً من طبلون الكهرباء الرئيسي، وبمسافة لا تتجاوز **{dist_bat} متر** بينهما بكابل نحاسي **{cables_info['bat_mm2']}** لمنع هبوط الجهد.
        2. **كابل الألواح الشمسية من السطح:** بطول **{dist_pv} متر** (ذهاب وإياب) يُستخدم كابل شمسي **{cables_info['pv_mm2']}** مع ربط الألواح على التوالي (Series) لرفع الجهد وتقليل الفاقد.
        3. **الربط بطبلون المنزل:** كابل نحاسي **{cables_info['ac_mm2']}** بطول **{dist_ac} متر** مع قواطع حماية DC/AC ومانع صواعق.
        """)

    if st.button("🤖 اطلب تحليل المستشار الذكي (Gemini AI) لهذه المنظومة"):
      with st.spinner("جاري تحليل الأحمال والجدوى الاقتصادية لمحافظتك..."):
        ai_text = generate_ai_consultation(
            city,
            total_daily_kwh,
            peak_kw,
            best_inv["brand_model"],
            best_bat["brand_model"],
            num_panels,
            best_panel["brand_model"],
            grand_total,
            user_notes,
        )
        st.markdown(ai_text)

    st.subheader("📄 تحميل عرض السعر أو طلب التنفيذ (م. علي المجيدي)")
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
        eng_and_install_cost=eng_profit,
        grand_total=grand_total,
        engineer_name="م. علي المجيدي",
        engineer_phone="772209781",
    )

    btn_col1, btn_col2 = st.columns(2)
    with btn_col1:
      st.download_button(
          label="📄 تحميل عرض السعر والتقرير الهندسي (PDF)",
          data=pdf_bytes,
          file_name=f"عرض_سعر_طاقة_شمسية_{city}.pdf",
          mime="application/pdf",
      )
    with btn_col2:
      if st.button("✅ إرسال الطلب للمهندس للتنسيق والتركيب"):
        if not c_name.strip() or not c_phone.strip():
          st.error("يرجى إدخال الاسم ورقم الهاتف أعلاه لإرسال الطلب.")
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
              "cables_and_acc_usd": cables_and_acc_total,
          }
          insert_order(
              c_name.strip(),
              c_phone.strip(),
              city,
              round(total_daily_kwh, 2),
              order_summary,
              grand_total,
              eng_profit,
          )
          st.balloons()
          st.success(
              "تم تسجيل طلبك بنجاح! سيتواصل معك **م. علي المجيدي** قريباً"
              " للمعاينة وتوريد المعدات من الوكلاء المعتمدين."
          )
  else:
    st.warning(
        "لا تتوفر حالياً معدات مطابقة لهذه السعة الكبيرة في قاعدة البيانات."
        " تواصل مباشرة مع م. علي المجيدي للتصميم الخاص."
    )

# ==========================================================
# 2. بوابة المهندس (م. علي المجيدي)
# ==========================================================
elif role == "👷‍♂️ بوابة المهندس (إدارة الطلبات والتوريد)":
  st.header("👷‍♂️ لوحة تحكم المهندس: الطلبات وخطة الشراء من التجار")
  pwd = st.text_input("أدخل كلمة مرور المهندس:", type="password")
  if pwd != ENG_PASSWORD:
    st.info("هذه البوابة مخصصة للمهندس المشرف لإدارة الطلبات والتنسيق مع التجار.")
    st.stop()

  orders_df = fetch_orders_df()
  st.subheader(f"📦 طلبات العملاء الواردة ({len(orders_df)})")
  if orders_df.empty:
    st.info("لا توجد طلبات مسجلة حتى الآن.")
  else:
    for _, row in orders_df.iterrows():
      with st.expander(
          f"طلب #{row['id']} | العميل: {row['client_name']}"
          f" ({row['client_phone']}) - {row['client_city']} | الإجمالي:"
          f" ${row['total_price_usd']:,.0f}"
      ):
        st.write(
            f"**الاستهلاك اليومي:** {row['daily_kwh']} kWh/يوم | **صافي أتعاب"
            f" وأرباح المهندس:** `${row['eng_profit_usd']:,.1f}`"
        )
        summary = (
            json.loads(row["system_summary"])
            if isinstance(row["system_summary"], str)
            else row["system_summary"]
        )
        st.json(summary)

        wa_msg = (
            f"مرحباً أستاذ {row['client_name']}، معك م. علي المجيدي بخصوص"
            f" منظومة الطاقة الشمسية في {row['client_city']} (تكلفة تقديرية"
            f" ${row['total_price_usd']:,.0f}). متى يناسبك موعد المعاينة الميدانية؟"
        )
        st.text_area(
            "رسالة متابعة سريعة للعميل (واتساب):",
            wa_msg,
            height=80,
            key=f"wa_{row['id']}",
        )

  st.divider()
  st.subheader("📋 جميع المعدات والأسعار المسجلة من الوكلاء")
  st.dataframe(
      products_df.drop(columns=["image_base64"], errors="ignore"),
      use_container_width=True,
  )

# ==========================================================
# 3. بوابة الوكلاء والتجار
# ==========================================================
elif role == "🏪 بوابة الوكلاء والتجار (إضافة المعدات)":
  st.header("🏪 بوابة الوكلاء والموردين المعتمدين")
  m_pwd = st.text_input("أدخل رمز الدخول الخاص بالتجار:", type="password")
  if m_pwd != MERCHANT_PASSWORD:
    st.info("يرجى إدخال رمز الوكيل المعتمد لإضافة أو تحديث أسعار معداتك.")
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
      brand = st.text_input(
          "الماركة والموديل الدقيق (مثال: Deye 5kW أو Longi 600W):"
      )
      spec = st.number_input(
          "القدرة/السعة (واط للوح، kW للإنفرتر، kWh للبطارية):",
          min_value=0.1,
          step=0.1,
      )
      volt = st.selectbox("فولتية النظام (اختر 0 للألواح):", [0, 12, 24, 48])
      price = st.number_input(
          "سعر القطعة الأساسي بالدولار ($):", min_value=1.0, step=5.0
      )
      uploaded_img = st.file_uploader(
          "ارفع صورة المنتج أو البطاقة الفنية (اختياري):",
          type=["jpg", "jpeg", "png"],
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
            json.dumps(fees_dict, ensure_ascii=False),
            img_b64,
        ))
        st.success(
            f"✅ تم نشر **{brand}** في المنصة! سيقوم النظام بترشيحه تلقائياً"
            " للعملاء عندما يكون هو الخيار الأنسب سعراً."
      )
    
