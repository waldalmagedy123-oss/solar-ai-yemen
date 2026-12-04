import json
import os
import sqlite3
import pandas as pd
import psycopg2
import streamlit as st
from config import GOVERNORATES


def get_db_mode() -> str:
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


def _ensure_columns(cur, mode: str):
    if mode == "sqlite":
        cur.execute("PRAGMA table_info(products)")
        p_cols = {r[1] for r in cur.fetchall()}
        if "commission_usd" not in p_cols:
            cur.execute("ALTER TABLE products ADD COLUMN commission_usd REAL DEFAULT 0")

        cur.execute("PRAGMA table_info(orders)")
        o_cols = {r[1] for r in cur.fetchall()}
        if "trade_in_credit_usd" not in o_cols:
            cur.execute("ALTER TABLE orders ADD COLUMN trade_in_credit_usd REAL DEFAULT 0")
        if "commission_total_usd" not in o_cols:
            cur.execute("ALTER TABLE orders ADD COLUMN commission_total_usd REAL DEFAULT 0")
    else:
        cur.execute("ALTER TABLE products ADD COLUMN IF NOT EXISTS commission_usd DOUBLE PRECISION NOT NULL DEFAULT 0")
        cur.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS trade_in_credit_usd DOUBLE PRECISION NOT NULL DEFAULT 0")
        cur.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS commission_total_usd DOUBLE PRECISION NOT NULL DEFAULT 0")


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
            ("شركة النور للطاقة - صنعاء", "777000111", "صنعاء", "panel", "Longi Hi-MO 6 600W Bifacial", 600, 0, 92.0, 5.0, sanaa_fees, ""),
            ("مؤسسة إب للطاقة الحديثة", "777000222", "إب", "panel", "Jinko Tiger Neo 585W N-Type", 585, 0, 95.0, 5.0, ibb_fees, ""),
            ("وكيل Solax & Deye - صنعاء", "777000333", "صنعاء", "inverter", "Solax X1 Hybrid 5kW 48V", 5.0, 48, 540.0, 30.0, sanaa_fees, ""),
            ("مؤسسة إب للطاقة الحديثة", "777000222", "إب", "inverter", "Deye SUN-5K-SG03LP1 5kW 48V", 5.0, 48, 680.0, 35.0, ibb_fees, ""),
            ("وكيل Must & Felicity - إب", "777000444", "إب", "inverter", "Must PV1800 3.5kW 24V", 3.5, 24, 290.0, 20.0, ibb_fees, ""),
            ("وكيل Solax & Deye - صنعاء", "777000333", "صنعاء", "inverter", "Deye SUN-8K-SG01LP1 8kW 48V", 8.0, 48, 1150.0, 50.0, sanaa_fees, ""),
            ("وكيل Solax & Deye - صنعاء", "777000333", "صنعاء", "battery", "Solax Triple Power 5.12kWh 51.2V", 5.12, 48, 1120.0, 50.0, sanaa_fees, ""),
            ("مؤسسة إب للطاقة الحديثة", "777000222", "إب", "battery", "Felicity LPBF48200 10.24kWh 51.2V", 10.24, 48, 1950.0, 70.0, ibb_fees, ""),
            ("وكيل Must & Felicity - إب", "777000444", "إب", "battery", "Felicity LPBA24100 2.56kWh 25.6V", 2.56, 24, 560.0, 25.0, ibb_fees, ""),
            ("وكيل Solax & Deye - صنعاء", "777000333", "صنعاء", "battery", "Deye RW-M6.1 6.14kWh 51.2V", 6.14, 48, 1280.0, 55.0, sanaa_fees, ""),
        ]
        ph = "%s" if mode == "postgres" else "?"
        sql = (
            "INSERT INTO products (merchant_name, merchant_phone, merchant_city,"
            " category, brand_model, spec_value, voltage, price_usd,"
            f" commission_usd, delivery_fees, image_base64) VALUES ({','.join([ph]*11)})"
        )
        cur.executemany(sql, seed)
        conn.commit()
    conn.close()


def fetch_products_df() -> pd.DataFrame:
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
    client_name: str,
    client_phone: str,
    client_city: str,
    daily_kwh: float,
    summary_dict: dict,
    trade_in_usd: float,
    total_usd: float,
    profit_usd: float,
    commission_usd: float,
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
    cur.execute(f"UPDATE orders SET status = {ph} WHERE id = {ph}", (new_status, int(order_id)))
    conn.commit()
    conn.close()


def fetch_orders_df() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM orders ORDER BY id DESC", conn)
    conn.close()
    return df
