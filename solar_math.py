import base64
from io import BytesIO
import json
from PIL import Image
import requests
import streamlit as st
from config import GOVERNORATES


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
            effective_psh = round(((yearly_e / 365.0) * 0.7 + worst_month["E_d"] * 0.3), 2)
            return effective_psh, worst_month["month"], "متصل بخوادم PVGIS الأوروبية ✅"
    except Exception:
        pass
    return fallback, 7, "بيانات مرجعية هندسية ⚡"


def select_best_equipment(df_products, category: str, min_spec: float, target_city: str, req_voltage=None):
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


def calculate_cables(sys_v: int, inv_kw: float, dist_pv: float, dist_bat: float, dist_ac: float) -> dict:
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


def image_to_base64(uploaded_file) -> str:
    if uploaded_file is None:
        return ""
    img = Image.open(uploaded_file)
    img.thumbnail((500, 500))
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=80)
    return base64.b64encode(buf.getvalue()).decode("utf-8")
