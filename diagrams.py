from PIL import Image, ImageDraw
import streamlit as st


def render_wiring_diagram_image(
    num_panels: int,
    panel_w: float,
    pv_mm2: str,
    dist_pv: float,
    inv_model: str,
    sys_v: int,
    bat_model: str,
    bat_kwh: float,
    bat_mm2: str,
    dist_bat: float,
    ac_mm2: str,
):
    w, h = 960, 340
    img = Image.new("RGB", (w, h), "#f8fafc")
    draw = ImageDraw.Draw(img)

    total_pv_kw = round((num_panels * float(panel_w)) / 1000.0, 2)

    # 1. صندوق الألواح الشمسية (PV)
    draw.rounded_rectangle([20, 35, 240, 140], radius=12, fill="#dbeafe", outline="#2563eb", width=3)
    draw.text((38, 52), "PV Solar Array", fill="#1e3a8a")
    draw.text((38, 78), f"{num_panels}x {int(panel_w)}W ({total_pv_kw} kWp)", fill="#1e40af")
    draw.text((38, 104), "Series / MPPT Input", fill="#1d4ed8")

    # خط الألواح -> الإنفرتر
    draw.line([(240, 88), (375, 88)], fill="#dc2626", width=5)
    draw.text((252, 54), f"DC {pv_mm2} ({dist_pv}m)", fill="#991b1b")
    draw.text((248, 102), "DC Breaker + SPD", fill="#475569")

    # 2. صندوق الإنفرتر الهجين
    draw.rounded_rectangle([375, 25, 615, 150], radius=14, fill="#fef3c7", outline="#d97706", width=3)
    draw.text((392, 45), "Hybrid Inverter", fill="#92400e")
    draw.text((392, 75), str(inv_model)[:34], fill="#78350f")
    draw.text((392, 105), f"System Voltage: {sys_v}V DC", fill="#b45309")

    # خط الإنفرتر -> طبلون المنزل
    draw.line([(615, 88), (740, 88)], fill="#16a34a", width=5)
    draw.text((626, 54), f"AC {ac_mm2} 220V", fill="#166534")
    draw.text((622, 102), "AC Breaker + ATS", fill="#475569")

    # 3. صندوق أحمال المنزل
    draw.rounded_rectangle([740, 35, 940, 140], radius=12, fill="#dcfce7", outline="#15803d", width=3)
    draw.text((758, 52), "Home Loads (DB)", fill="#14532d")
    draw.text((758, 78), "220V AC Output", fill="#166534")
    draw.text((758, 104), "Earthing + RCD", fill="#15803d")

    # خط الإنفرتر <-> البطارية
    draw.line([(495, 150), (495, 215)], fill="#0284c7", width=6)
    draw.text((510, 172), f"Bat: {bat_mm2} ({dist_bat}m) + DC Fuse", fill="#0369a1")

    # 4. صندوق بطارية الليثيوم
    draw.rounded_rectangle([345, 215, 645, 315], radius=12, fill="#e0f2fe", outline="#0284c7", width=3)
    draw.text((362, 232), "LiFePO4 Battery + BMS", fill="#0c4a6e")
    draw.text((362, 258), str(bat_model)[:42], fill="#0369a1")
    draw.text((362, 284), f"Capacity: {bat_kwh} kWh | {sys_v}V", fill="#075985")

    st.image(img, caption="المخطط الهندسي لتوصيل وتوزيع المنظومة", use_container_width=True)
