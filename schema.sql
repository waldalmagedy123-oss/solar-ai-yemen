CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    merchant_name TEXT NOT NULL,
    merchant_phone TEXT NOT NULL,
    merchant_city TEXT NOT NULL,
    category TEXT NOT NULL,
    brand_model TEXT NOT NULL,
    spec_value DOUBLE PRECISION NOT NULL,
    voltage INTEGER NOT NULL DEFAULT 0,
    price_usd DOUBLE PRECISION NOT NULL,
    delivery_fees JSONB NOT NULL DEFAULT '{}'::jsonb,
    image_base64 TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    client_name TEXT NOT NULL,
    client_phone TEXT NOT NULL,
    client_city TEXT NOT NULL,
    daily_kwh DOUBLE PRECISION NOT NULL,
    system_summary JSONB NOT NULL,
    total_price_usd DOUBLE PRECISION NOT NULL,
    eng_profit_usd DOUBLE PRECISION NOT NULL,
    status TEXT DEFAULT 'جديد - بانتظار التواصل',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
