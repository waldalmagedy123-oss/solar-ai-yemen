import os
from google import genai
from google.genai import types
import streamlit as st
from config import ENG_NAME


def _get_api_key() -> str:
    try:
        return st.secrets.get("GEMINI_API_KEY", os.getenv("GEMINI_API_KEY", ""))
    except Exception:
        return os.getenv("GEMINI_API_KEY", "")


def analyze_image_with_ai(uploaded_file) -> str:
    api_key = _get_api_key()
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
    city: str,
    daily_kwh: float,
    peak_kw: float,
    inv_name: str,
    bat_name: str,
    num_panels: int,
    panel_name: str,
    total_usd: float,
    payback_years: float,
    user_notes: str,
) -> str:
    api_key = _get_api_key()
    if not api_key:
        return "⚠️ لتفعيل التحليل الذكي التلقائي، أضف مفتاح `GEMINI_API_KEY` في إعدادات Streamlit Secrets."

    try:
        client = genai.Client(api_key=api_key)
        prompt = f"""
        أنت مهندس طاقة شمسية خبير في اليمن ({ENG_NAME}). قدّم تحليلاً هندسياً وتسويقياً مقنعاً ومختصراً باللغة العربية لعميل في محافظة ({city}):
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
        4. دعوة مهنية للتواصل مع {ENG_NAME} للمعاينة الميدانية والتركيب الهندسي المضمون.
        """
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite", contents=prompt
        )
        return response.text
    except Exception as e:
        return f"تعذر الاتصال بالمستشار الذكي حالياً: {e}"
