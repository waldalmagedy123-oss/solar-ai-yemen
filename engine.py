import base64
from io import BytesIO
import json
import os
import sqlite3
from google import genai
from google.genai import types
import pandas as pd
from PIL import Image
import psycopg2
import requests
import streamlit as st

GOVERNORATES = {
    "إب": {"lat": 13.9759, "lon": 44.1709, "fallback_psh": 4.6},
    "صنعاء": {"lat": 15.3694, "lon": 44.1910, "fallback_psh": 5.3},
    "تعز": {"lat": 13.5789, "lon": 44.0130, "fallback_psh": 5.0},
    "عدن": {"lat": 12.7855, "lon": 45.0187, "fallback_psh": 5.6},
    "الحديدة": {"lat": 14.7978, "lon": 42.9545, "fallback_psh": 5.5},
    "ذمار": {"lat": 14.5426, "lon": 44.4051, "fallback_psh": 5.2},
    "حضرموت (المكلا)": {"lat": 14.5425, "lon": 49.1242, "fallback_psh": 5.7},
    "مأرب": {"lat": 15.4625, "lon": 45.3258, "fallback_psh": 5.9},
}

OLD_BATTERY_VALUES = {
    "لا يوجد بطارية قديمة": 0.0,
    "بطارية جل/رصاص 12V 100Ah (مستعملة)": 25.0,
    "بطارية جل/رصاص 12V 200Ah (مستعملة)": 45.0,
    "بطاريتان 12V 200Ah (نظام 24V مستعملة)": 90.0,
    "أربع بطاريات 12V 200Ah (نظام 48V مستعملة)": 180.0,
}


def get_db_mode():
  try:
    db_url = st.secrets.get("DATABASE_URL", os.getenv("DATABASE_URL", ""))
  except Exception:
    db_url = os.getenv("DATABASE_URL", "")
  return "postgres" if db_url else "sqlite"


def get_connection():
  try:
    db_url = st.secrets.get("DATABASE_URL", os.getenv("DATABASE_URL", ""))
  except Exception:
    db_url = os.getenv("DATABASE_URL", "")
  if db_url:
    return psycopg2.connect(db_url, sslmode="require")
  return sqlite3.connect("solar_local.db", check_same_thread=False)


def _ensure_columns(cur, mode):
  if mode == "sqlite":
    cur.execute("PRAGMA table_info(products)")
    p_cols = {r[1] for r in cur.fetchall()}
    if "commission_usd" not in p_cols:
      cur.execute(
          "ALTER TABLE products ADD COLUMN commission_usd REAL DEFAULT 0"
      )

    cur.execute("PRAGMA table_info(orders)")
    o_cols = {r[1] for r in cur.fetchall()}
    if "trade_in_credit_usd" not in o_cols:
      cur.execute(
          "ALTER TABLE orders ADD COLUMN trade_in_credit_usd REAL DEFAULT 0"
      )
    if "commission_total_usd" not in o_cols:
      cur.execute(
          "ALTER TABLE orders ADD COLUMN commission_total_usd REAL DEFAULT 0"
      )
  else:
    cur.execute(
        "ALTER TABLE products ADD COLUMN IF NOT EXISTS commission_usd DOUBLE"
        " PRECISION NOT NULL DEFAULT 0"
    )
    cur.execute(
        "ALTER TABLE orders ADD COLUMN IF NOT EXISTS trade_in_credit_usd"
        " DOUBLE PRECISION NOT NULL DEFAULT 0"
    )
    cur.execute(
        "ALTER TABLE orders ADD COLUMN IF NOT EXISTS commission_total_usd"
        " DOUBLE PRECISION NOT NULL DEFAULT 0"
    )


def init_db():
  mode = get_db_mode()
  conn = get_connection()
  cur = conn.cursor()

  if mode == "sqlite":
    cur.execute("""CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            merchant_name TEXT, merchant_phone TEXT, merchant_city TEXT,
            category TEXT, brand_model TEXT, spec_value REAL, voltage INTEGER,
            price_usd REAL, commission_usd REAL DEFAULT 0,
            delivery_fees TEXT, image_base64 TEXT
        )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_name TEXT, client_phone TEXT, client_city TEXT,
            daily_kwh REAL, system_summary TEXT,
            trade_in_credit_usd REAL DEFAULT 0,
            total_price_usd REAL, eng_profit_usd REAL,
            commission_total_usd REAL DEFAULT 0,
            status TEXT DEFAULT 'جديد - بانتظار التواصل',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
    conn.commit()

  _ensure_columns(cur, mode)
  conn.commit()

  cur.execute("SELECT COUNT(*) FROM products")
  count = cur.fetchone()[0]
  if count == 0:
    ibb_fees = json.dumps({g: (0 if g == "إب" else 10) for g in GOVERNORATES})
    sanaa_fees = json.dumps({g: (0 if g == "صنعاء" else 12) for g in GOVERNORATES})
    seed = [
        (
            "شركة النور للطاقة - صنعاء",
            "777000111",
            "صنعاء",
            "panel",
            "Longi Hi-MO 6 600W Bifacial",
            600,
            0,
            92.0,
            5.0,
            sanaa_fees,
            "",
        ),
        (
            "مؤسسة إب للطاقة الحديثة",
            "777000222",
            "إب",
            "panel",
            "Jinko Tiger Neo 585W N-Type",
            585,
            0,
            95.0,
            5.0,
            ibb_fees,
            "",
        ),
        (
            "وكيل Solax & Deye - صنعاء",
            "777000333",
            "صنعاء",
            "inverter",
            "Solax X1 Hybrid 5kW 48V",
            5.0,
            48,
            540.0,
            30.0,
            sanaa_fees,
            "",
        ),
        (
            "مؤسسة إب للطاقة الحديثة",
            "777000222",
            "إب",
            "inverter",
            "Deye SUN-5K-SG03LP1 5kW 48V",
            5.0,
            48,
            680.0,
            35.0,
            ibb_fees,
            "",
        ),
        (
            "وكيل Must & Felicity - إب",
            "777000444",
            "إب",
            "inverter",
            "Must PV1800 3.5kW 24V",
            3.5,
            24,
            290.0,
            20.0,
            ibb_fees,
            "",
        ),
        (
            "وكيل Solax & Deye - صنعاء",
            "777000333",
            "صنعاء",
            "inverter",
            "Deye SUN-8K-SG01LP1 8kW 48V",
            8.0,
            48,
            1150.0,
            50.0,
            sanaa_fees,
            "",
        ),
        (
            "وكيل Solax & Deye - صنعاء",
            "777000333",
            "صنعاء",
            "battery",
            "Solax Triple Power 5.12kWh 51.2V",
            5.12,
            48,
            1120.0,
            50.0,
            sanaa_fees,
            "",
        ),
        (
            "مؤسسة إب للطاقة الحديثة",
            "777000222",
            "إب",
            "battery",
            "Felicity LPBF48200 10.24kWh 51.2V",
            10.24,
            48,
            1950.0,
            70.0,
            ibb_fees,
            "",
        ),
        (
            "وكيل Must & Felicity - إب",
            "777000444",
            "إب",
            "battery",
            "Felicity LPBA24100 2.56kWh 25.6V",
            2.56,
            24,
            560.0,
            25.0,
            ibb_fees,
            "",
        ),
        (
            "وكيل Solax & Deye - صنعاء",
            "777000333",
            "صنعاء",
            "battery",
            "Deye RW-M6.1 6.14kWh 51.2V",
            6.14,
            48,
            1280.0,
            55.0,
            sanaa_fees,
            "",
        ),
    ]
    ph = "%s" if mode == "postgres" else "?"
    sql = (
        "INSERT INTO products (merchant_name, merchant_phone, merchant_city,"
        " category, brand_model, spec_value, voltage, price_usd,"
        " commission_usd, delivery_fees, image_base64) VALUES"
        f" ({','.join([ph]*11)})"
    )
    cur.executemany(sql, seed)
    conn.commit()
  conn.close()


def fetch_products_df():
  conn = get_connection()
  df = pd.read_sql_query("SELECT * FROM products ORDER BY id DESC", conn)
  conn.close()
  if "commission_usd" not in df.columns:
    df["commission_usd"] = 0.0
  df["commission_usd"] = df["commission_usd"].fillna(0.0)
  return df


def insert_product(data: tuple):
  mode = get_db_mode()
  conn = get_connection()
  cur = conn.cursor()
  ph = "%s" if mode == "postgres" else "?"
  sql = (
      "INSERT INTO products (merchant_name, merchant_phone, merchant_city,"
      " category, brand_model, spec_value, voltage, price_usd,"
      f" commission_usd, delivery_fees, image_base64) VALUES ({','.join([ph]*11)})"
  )
  cur.execute(sql, data)
  conn.commit()
  conn.close()


def delete_product(product_id: int):
  mode = get_db_mode()
  conn = get_connection()
  cur = conn.cursor()
  ph = "%s" if mode == "postgres" else "?"
  cur.execute(f"DELETE FROM products WHERE id = {ph}", (int(product_id),))
  conn.commit()
  conn.close()


def insert_order(
    client_name,
    client_phone,
    client_city,
    daily_kwh,
    summary_dict,
    trade_in_usd,
    total_usd,
    profit_usd,
    commission_usd,
):
  mode = get_db_mode()
  conn = get_connection()
  cur = conn.cursor()
  ph = "%s" if mode == "postgres" else "?"
  sql = (
      "INSERT INTO orders (client_name, client_phone, client_city, daily_kwh,"
      " system_summary, trade_in_credit_usd, total_price_usd, eng_profit_usd,"
      f" commission_total_usd) VALUES ({','.join([ph]*9)})"
  )
  cur.execute(
      sql,
      (
          client_name,
          client_phone,
          client_city,
          daily_kwh,
          json.dumps(summary_dict, ensure_ascii=False),
          trade_in_usd,
          total_usd,
          profit_usd,
          commission_usd,
      ),
  )
  conn.commit()
  conn.close()


def update_order_status(order_id: int, new_status: str):
  mode = get_db_mode()
  conn = get_connection()
  cur = conn.cursor()
  ph = "%s" if mode == "postgres" else "?"
  cur.execute(
      f"UPDATE orders SET status = {ph} WHERE id = {ph}",
      (new_status, int(order_id)),
  )
  conn.commit()
  conn.close()


def fetch_orders_df():
  conn = get_connection()
  df = pd.read_sql_query("SELECT * FROM orders ORDER BY id DESC", conn)
  conn.close()
  return df


@st.cache_data(ttl=86400)
def fetch_pvgis_data(city_name: str):
  info = GOVERNORATES[city_name]
  lat, lon, fallback = info["lat"], info["lon"], info["fallback_psh"]
  try:
    url = f"https://re.jrc.ec.europa.eu/api/v5_2/PVcalc?lat={lat}&lon={lon}&peakpower=1&loss=14&angle=16&aspect=0&outputformat=json"
    r = requests.get(url, timeout=6)
    if r.status_code == 200:
      data = r.json()
      yearly_e = data["outputs"]["totals"]["fixed"]["E_y"]
      monthly = data["outputs"]["monthly"]["fixed"]
      worst_month = min(monthly, key=lambda x: x["E_d"])
      effective_psh = round(
          ((yearly_e / 365.0) * 0.7 + worst_month["E_d"] * 0.3), 2
      )
      return effective_psh, worst_month["month"], "متصل بخوادم PVGIS الأوروبية ✅"
  except Exception:
    pass
  return fallback, 7, "بيانات مرجعية هندسية ⚡"


def select_best_equipment(
    df_products, category, min_spec, target_city, req_voltage=None
):
  sub = df_products[
      (df_products["category"] == category)
      & (df_products["spec_value"] >= min_spec)
  ].copy()
  if req_voltage is not None:
    sub = sub[sub["voltage"] == req_voltage]
  if sub.empty:
    return None

  def get_total_item_cost(row):
    fees = row["delivery_fees"]
    if isinstance(fees, str):
      fees = json.loads(fees)
    deliv = float(fees.get(target_city, 15.0))
    return float(row["price_usd"]) + deliv, deliv

  res = sub.apply(get_total_item_cost, axis=1)
  sub["landed_price"] = [x[0] for x in res]
  sub["delivery_fee"] = [x[1] for x in res]
  return sub.sort_values(by="landed_price").iloc[0]


def calculate_cables(sys_v, inv_kw, dist_pv, dist_bat, dist_ac):
  pv_mm2 = "6mm²" if dist_pv > 15 else "4mm²"
  pv_price_m = 1.75 if pv_mm2 == "6mm²" else 1.25
  pv_cost = round(dist_pv * 2 * pv_price_m, 1)

  max_bat_amp = (inv_kw * 1000) / sys_v
  if max_bat_amp <= 100:
    bat_mm2, bat_price_m = "25mm²", 6.5
  elif max_bat_amp <= 150:
    bat_mm2, bat_price_m = "35mm²", 8.5
  else:
    bat_mm2, bat_price_m = "50mm²", 11.5
  bat_cost = round(dist_bat * 2 * bat_price_m, 1)

  ac_mm2 = "10mm²" if inv_kw >= 6 else "6mm²"
  ac_cost = round(dist_ac * (3.2 if ac_mm2 == "10mm²" else 2.2), 1)

  return {
      "pv_mm2": pv_mm2,
      "pv_cost": pv_cost,
      "bat_mm2": bat_mm2,
      "bat_cost": bat_cost,
      "ac_mm2": ac_mm2,
      "ac_cost": ac_cost,
      "total_cables_cost": round(pv_cost + bat_cost + ac_cost, 1),
  }


def image_to_base64(uploaded_file):
  if uploaded_file is None:
    return ""
  img = Image.open(uploaded_file)
  img.thumbnail((500, 500))
  buf = BytesIO()
  img.save(buf, format="JPEG", quality=80)
  return base64.b64encode(buf.getvalue()).decode("utf-8")


def analyze_image_with_ai(uploaded_file):
  """قراءة صورة فاتورة كهرباء أو ملصق جهاز واستخراج الاستهلاك بالذكاء الاصطناعي"""
  try:
    api_key = st.secrets.get("GEMINI_API_KEY", os.getenv("GEMINI_API_KEY", ""))
  except Exception:
    api_key = os.getenv("GEMINI_API_KEY", "")

  if not api_key:
    return "⚠️ أضف مفتاح `GEMINI_API_KEY` لتفعيل قراءة الصور بالذكاء الاصطناعي."

  try:
    client = genai.Client(api_key=api_key)
    img_bytes = uploaded_file.getvalue()
    mime_type = uploaded_file.type or "image/jpeg"
    prompt = """
        افحص هذه الصورة (قد تكون فاتورة كهرباء أو ملصق مواصفات جهاز كهربائي أو بطارية/لوح).
        استخرج باختصار ووضوح بالعربية:
        1. نوع الصورة (فاتورة أم ملصق جهاز).
        2. الأرقام المهمة الظاهرة (القدرة بالواط W، أو الاستهلاك بالكيلوواط/ساعة kWh، أو المبلغ، أو الجهد V والتيار A).
        3. كم يضيف هذا الجهاز أو هذه الفاتورة تقريباً من استهلاك يومي (kWh/يوم) حتى يدخله المستخدم في الحاسبة.
        """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=[
            types.Part.from_bytes(data=img_bytes, mime_type=mime_type),
            prompt,
        ],
    )
    return response.text
  except Exception as e:
    return f"تعذر تحليل الصورة حالياً: {e}"


def generate_ai_consultation(
    city,
    daily_kwh,
    peak_kw,
    inv_name,
    bat_name,
    num_panels,
    panel_name,
    total_usd,
    payback_years,
    user_notes,
):
  try:
    api_key = st.secrets.get("GEMINI_API_KEY", os.getenv("GEMINI_API_KEY", ""))
  except Exception:
    api_key = os.getenv("GEMINI_API_KEY", "")

  if not api_key:
    return (
        "⚠️ لتفعيل التحليل الذكي التلقائي، أضف مفتاح `GEMINI_API_KEY` في إعدادات"
        " Streamlit Secrets."
    )

  try:
    client = genai.Client(api_key=api_key)
    prompt = f"""
        أنت مهندس طاقة شمسية خبير في اليمن (م. علي المجيدي). قدّم تحليلاً هندسياً وتسويقياً مقنعاً ومختصراً باللغة العربية لعميل في محافظة ({city}):
        - الاستهلاك اليومي المستهدف: {daily_kwh:.2f} kWh/يوم
        - أقصى حمل لحظي متوقع: {peak_kw} kW
        - فترة الاسترداد التقديرية: {payback_years} سنة
        - ملاحظات العميل: {user_notes if user_notes else "يريد الاستغناء عن الكهرباء التجارية"}
        - المنظومة المختارة له: إنفرتر ({inv_name})، بطارية ليثيوم ({bat_name})، عدد ({num_panels}) ألواح ({panel_name}).
        - التكلفة الإجمالية النهائية: {total_usd:,.0f} دولار.

        المطلوب في 4 نقاط مركزة:
        1. لماذا هذه المواصفات مناسبة تماماً لطبيعة جو محافظة {city} وأحمال العميل؟
        2. نصيحة ذهبية لإدارة تشغيل الأجهزة الثقيلة (الغسالة/المكواة/المكيف) لإطالة عمر بطارية الليثيوم 10 سنوات.
        3. قراءة عملية لجدوى الاسترداد والتوفير مقارنة بدفع فواتير الكهرباء التجارية المرتفعة.
        4. دعوة مهنية للتواصل مع م. علي المجيدي للمعاينة الميدانية والتركيب الهندسي المضمون.
        """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite", contents=prompt
    )
    return response.text
  except Exception as e:
    return f"تعذر الاتصال بالمستشار الذكي حالياً: {e}"
      
