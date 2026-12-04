import os
import arabic_reshaper
from bidi.algorithm import get_display
from fpdf import FPDF
import requests


def _ar(text: str) -> str:
  if not text:
    return ""
  s = str(text)
  reshaped = arabic_reshaper.reshape(s)
  return get_display(reshaped)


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
    trade_in_credit: float = 0.0,
    grand_total: float = 0.0,
    payback_years: float = 0.0,
    has_existing_gear: bool = False,
    engineer_name: str = "م. علي المجيدي",
    engineer_phone: str = "772209781",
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
  pdf.set_font(font_family, size=15)
  pdf.set_xy(10, 7)
  pdf.cell(
      190,
      8,
      _ar("عرض سعر وتصميم منظومة طاقة شمسية ليثيوم (LiFePO4)"),
      align="R",
      new_x="LMARGIN",
      new_y="NEXT",
  )

  pdf.set_font(font_family, size=10)
  pdf.set_x(10)
  pdf.cell(
      190,
      6,
      _ar(f"إعداد وتنفيذ: {engineer_name} | للتواصل والتركيب: {engineer_phone}"),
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
      _ar("أولاً: بيانات العميل والمعطيات الهندسية والجدوى"),
      fill=True,
      align="R",
      new_x="LMARGIN",
      new_y="NEXT",
  )
  pdf.ln(2)

  pdf.set_font(font_family, size=10)
  c_label = client_name.strip() if client_name.strip() else "عميل كريم"
  p_label = client_phone.strip() if client_phone.strip() else "غير محدد"
  pdf.cell(
      190,
      7,
      _ar(
          f"العميل: {c_label}   |   رقم التواصل: {p_label}   |   المحافظة:"
          f" {city}"
      ),
      align="R",
      new_x="LMARGIN",
      new_y="NEXT",
  )
  pdf.cell(
      190,
      7,
      _ar(
          f"الاستهلاك اليومي: {daily_kwh:.2f} kWh/يوم   |   الذروة الشمسية:"
          f" {psh} ساعة   |   الاسترداد التقديري: {payback_years} سنة"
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
      _ar("ثانياً: المواصفات الفنية المقترحة والتكلفة التقديرية ($)"),
      fill=True,
      align="R",
      new_x="LMARGIN",
      new_y="NEXT",
  )
  pdf.ln(2)

  pdf.set_font(font_family, size=10)
  pdf.set_fill_color(220, 230, 242)
  pdf.cell(35, 8, _ar("ملاحظة فنية"), border=1, fill=True, align="C")
  pdf.cell(35, 8, _ar("الإجمالي ($)"), border=1, fill=True, align="C")
  pdf.cell(25, 8, _ar("الكمية"), border=1, fill=True, align="C")
  pdf.cell(
      95,
      8,
      _ar("البند والمواصفات"),
      border=1,
      fill=True,
      align="R",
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

  if trade_in_credit > 0:
    rows.append((
        "خصم تقييم البطارية القديمة (Trade-in)",
        "خصم",
        f"-${trade_in_credit:,.0f}",
        "تخفيض التكلفة",
    ))

  for desc, qty, cost, note in rows:
    pdf.cell(35, 8, _ar(note), border=1, align="C")
    pdf.cell(35, 8, _ar(cost), border=1, align="C")
    pdf.cell(25, 8, _ar(qty), border=1, align="C")
    pdf.cell(
        95, 8, _ar(desc), border=1, align="R", new_x="LMARGIN", new_y="NEXT"
    )

  pdf.set_font(font_family, size=11)
  pdf.set_fill_color(230, 245, 235)
  pdf.cell(
      70,
      9,
      _ar(f"${grand_total:,.0f}"),
      border=1,
      fill=True,
      align="C",
  )
  pdf.cell(
      120,
      9,
      _ar("الإجمالي النهائي للمنظومة جاهزة للتشغيل"),
      border=1,
      fill=True,
      align="R",
      new_x="LMARGIN",
      new_y="NEXT",
  )
  pdf.ln(6)

  pdf.set_font(font_family, size=12)
  pdf.set_fill_color(240, 244, 248)
  pdf.cell(
      190,
      8,
      _ar("ثالثاً: التوصيات الهندسية لترتيب المعدات وتمديد الأسلاك"),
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
          f" المسافة قصيرة (~{dist_bat}م) بكابل {cables_info['bat_mm2']}"
          " لتقليل هبوط الجهد."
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
  ]
  if has_existing_gear:
    notes.append(
        "• تنبيه الترقية: يُفضّل فصل البطاريات القديمة تماماً وعدم دمجها مع"
        " بطارية الليثيوم الجديدة، وفحص توافق الألواح الحالية قبل الدمج."
    )
  notes.append(
      "• الأسعار تقديرية ومرتبطة بتوفر المخزون لدى الوكلاء وأسعار النقل وقت"
      " التعميد النهائي."
  )

  for n in notes:
    pdf.cell(190, 7, _ar(n), align="R", new_x="LMARGIN", new_y="NEXT")

  out = pdf.output()
  return bytes(out) if isinstance(out, (bytearray, bytes)) else out
  
