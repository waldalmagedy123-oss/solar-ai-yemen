# ☀️ المستشار الهندسي وسوق الطاقة الشمسية في اليمن (Solar AI Yemen)

منصة هندسية وتجارية متكاملة لتصميم منظومات الطاقة الشمسية وبطاريات الليثيوم ($	ext{LiFePO}_4$) في المحافظات اليمنية، إشراف وتنفيذ **م. علي المجيدي**.

## 🗂️ هيكلية المشروع (Project Structure)

```text
solar-ai-yemen/
├── app.py                  # نقطة الدخول والتوجيه بين البوابات
├── config.py               # الإعدادات العامة، المحافظات، وأسعار استبدال البطاريات
├── database.py             # إدارة قاعدة البيانات (SQLite / PostgreSQL)
├── solar_math.py           # الحسابات الهندسية، PVGIS، واختيار المعدات والكوابل
├── ai_service.py           # التكامل مع Gemini AI للاستشارات وقراءة الفواتير بالرؤية
├── diagrams.py             # توليد المخطط الهندسي التخطيطي بصيغة PNG عبر Pillow
├── pdf_quote.py            # توليد عروض الأسعار والتقارير الهندسية PDF بالعربية
├── ui_client.py            # واجهة بوابة العملاء
├── ui_engineer.py          # واجهة بوابة المهندس
├── ui_merchant.py          # واجهة بوابة الوكلاء والتجار
├── requirements.txt        # المكتبات المطلوبة
└── .streamlit/
    └── secrets.toml.example
```

## 🚀 التشغيل المحلي والنشر على Streamlit Cloud

1. ثبّت المكتبات:
   ```bash
   pip install -r requirements.txt
   ```
2. شغّل المنصة:
   ```bash
   streamlit run app.py
   ```
3. في إعدادات **Streamlit Cloud Secrets** أضف:
   - `GEMINI_API_KEY`
   - `ENG_PASSWORD`
   - `MERCHANT_PASSWORD`
   - `DATABASE_URL` (اختياري لقاعدة بيانات PostgreSQL السحابية)
