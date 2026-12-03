import os
from fpdf import FPDF
import requests


def _ensure_arabic_font():
  font_path = "Amiri-Regular.ttf"
  if not os.path.exists(font_path):
    try:
      url = "https://github.com/google/fonts/raw/main/ofl/amiri/Amiri-Regular.ttf"
      r = requests.get(url, timeout=10)
      if r.status_code == 200:
        with open(font_path, "wb") as f:
          f.write(r.content)
    except Exception:
      pass
  return font_path if os.path.exists(font_path) else None


def build_quotation_pdf(
    client_name: str,
    client_phone: str,
    city: str,
    daily_kwh: float,
    psh: float,
    inv_model: str,
    sys_v: int,
    bat_model: str,
    bat_kwh: float,
    num_panels: int,
    panel_model: str,
    total_pv_kw: float,
    cables_info: dict,
    dist_pv: float,
    dist_bat: float,
    dist_ac: float,
    panels_cost: float,
    inv_cost: float,
    bat_cost: float,
    cables_and_acc_cost: float,
    eng_and_install_cost: float,
    grand_total: float,
    engineer_name: str = "م. علي المجيدي",
    engineer_phone: str = "77XXXXXXX",
) -> bytes:
  pdf = FPDF(orientation="P", unit="mm", format="A4")
  pdf.add_page()
  pdf.set_auto_page_break(auto=True, margin=15)

  font_file = _ensure_arabic_font()
  if font_file:
    pdf.add_font("ArabicFont", "", font_file)
    font_family = "ArabicFont"
  else:
    font_family = "Helvetica"

  pdf.set_fill_color(20, 60, 110)
  pdf.rect(0, 0, 210, 32, style="F")

  pdf.set_text_color(255, 255, 255)
  pdf.set_font(font_family, size=16)
  pdf.set_xy(10, 7)
  pdf.cell(
      190,
      8,
      "عرض سعر وتصميم منظومة طاقة شمسية ليثيوم (LiFePO4)",
      align="R",
      new_x="LMARGIN",
      new_y="NEXT",
  )

  pdf.set_font(font_family, size=10)
  pdf.set_x(10)
  pdf.cell(
      190,
      6,
      f"إعداد وتنفيذ: {engineer_name} | للتواصل والتركيب: {engineer_phone}",
      align="R",
      new_x="LMARGIN",
      new_y="NEXT",
  )

  pdf.ln(10)
  pdf.set_text_color(30, 30, 30)

  pdf.set_font(font_family, size=12)
  pdf.set_fill_color(240, 244, 248)
  pdf.cell(
      190,
      8,
      "أولاً: بيانات العميل والمعطيات الهندسية للموقع",
      fill=True,
      align="R",
      new_x="LMARGIN",
      new_y="NEXT",
  )
  pdf.ln(2)

  pdf.set_font(font_family, size=11)
  c_label = client_name.strip() if client_name.strip() else "عميل كريم"
  p_label = client_phone.strip() if client_phone.strip() else "غير محدد"
  pdf.cell(
      190,
      7,
      f"العميل: {c_label}   |   رقم التواصل: {p_label}   |   المحافظة: {city}",
      align="R",
      new_x="LMARGIN",
      new_y="NEXT",
  )
  pdf.cell(
      190,
      7,
      (
          f"الاستهلاك اليومي المستهدف: {daily_kwh:.2f} kWh/يوم   |   ساعات"
          f" الذروة المعتمدة: {psh} ساعة/يوم"
      ),
      align="R",
      new_x="LMARGIN",
      new_y="NEXT",
  )
  pdf.ln(5)

  pdf.set_font(font_family, size=12)
  pdf.set_fill_color(240, 244, 248)
  pdf.cell(
      190,
      8,
      "ثانياً: المواصفات الفنية المقترحة والتكلفة التقديرية ($)",
      fill=True,
      align="R",
      new_x="LMARGIN",
      new_y="NEXT",
  )
  pdf.ln(2)

  pdf.set_font(font_family, size=10)
  pdf.set_fill_color(220, 230, 242)
  pdf.cell(95, 8, "البند والمواصفات", border=1, fill=True, align="R")
  pdf.cell(25, 8, "الكمية", border=1, fill=True, align="C")
  pdf.cell(35, 8, "الإجمالي ($)", border=1, fill=True, align="C")
  pdf.cell(
      35,
      8,
      "ملاحظة فنية",
      border=1,
      fill=True,
      align="C",
      new_x="LMARGIN",
      new_y="NEXT",
  )

  rows = [
      (
          f"ألواح شمسية: {panel_model}",
          f"{num_panels} لوح",
          f"${panels_cost:,.0f}",
          f"إجمالي {total_pv_kw:.2f} kWp",
      ),
      (
          f"إنفرتر هجين: {inv_model}",
          "1 جهاز",
          f"${inv_cost:,.0f}",
          f"نظام {sys_v}V MPPT",
      ),
      (
          f"بطارية ليثيوم: {bat_model}",
          "1 وحدة",
          f"${bat_cost:,.0f}",
          f"سعة {bat_kwh} kWh",
      ),
      (
          "كوابل وقواطع حماية وتأريض وقواعد",
          "طقم كامل",
          f"${cables_and_acc_cost:,.0f}",
          f"PV:{cables_info['pv_mm2']} Bat:{cables_info['bat_mm2']}",
      ),
      (
          "أتعاب الهندسة والتركيب والبرمجة",
          "تنفيذ كامل",
          f"${eng_and_install_cost:,.0f}",
          "فحص وتشغيل",
      ),
  ]

  for desc, qty, cost, note in rows:
    pdf.cell(95, 8, desc, border=1, align="R")
    pdf.cell(25, 8, qty, border=1, align="C")
    pdf.cell(35, 8, cost, border=1, align="C")
    pdf.cell(
        35, 8, note, border=1, align="C", new_x="LMARGIN", new_y="NEXT"
    )

  pdf.set_font(font_family, size=12)
  pdf.set_fill_color(230, 245, 235)
  pdf.cell(
      120,
      9,
      "الإجمالي النهائي للمنظومة جاهزة للتشغيل",
      border=1,
      fill=True,
      align="R",
  )
  pdf.cell(
      70,
      9,
      f"${grand_total:,.0f}",
      border=1,
      fill=True,
      align="C",
      new_x="LMARGIN",
      new_y="NEXT",
  )
  pdf.ln(6)

  pdf.set_font(font_family, size=12)
  pdf.set_fill_color(240, 244, 248)
  pdf.cell(
      190,
      8,
      "ثالثاً: التوصيات الهندسية لترتيب المعدات وتمديد الأسلاك",
      fill=True,
      align="R",
      new_x="LMARGIN",
      new_y="NEXT",
  )
  pdf.ln(2)

  pdf.set_font(font_family, size=10)
  notes = [
      (
          f"• تثبيت الإنفرتر والبطارية في مكان مظلل وجيد التهوية، مع إبقاء"
          f" المسافة بينهما قصيرة (~{dist_bat}م) بكابل"
          f" {cables_info['bat_mm2']} لمنع هبوط الجهد."
      ),
      (
          f"• تمديد كابل الألواح من السطح (~{dist_pv}م) بمقطع"
          f" {cables_info['pv_mm2']} وتوصيل الألواح على التوالي لرفع جهد"
          " المدخل الشمسي."
      ),
      (
          f"• ربط خرج الإنفرتر بطبلون المنزل (~{dist_ac}م) بكابل"
          f" {cables_info['ac_mm2']} مع قواطع حماية DC/AC وتأريض سليم."
      ),
      (
          "• الأسعار تقديرية ومرتبطة بتوفر المخزون لدى الوكلاء وأسعار النقل"
          " وقت التعميد النهائي."
      ),
  ]
  for n in notes:
    pdf.cell(190, 7, n, align="R", new_x="LMARGIN", new_y="NEXT")

  out = pdf.output()
  return bytes(out) if isinstance(out, (bytearray, bytes)) else out
  
