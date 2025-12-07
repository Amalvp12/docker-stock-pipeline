import os
import json
import requests
import psycopg2


def fetch_and_store_stock():
    """Fetch latest daily stock data from Alpha Vantage and insert into PostgreSQL."""

    print("[STEP] Starting stock fetch...")

    # 1. Read environment variables
    api_key = os.getenv("STOCK_API_KEY")
    symbol = os.getenv("STOCK_SYMBOL", "IBM")
    url = os.getenv("ALPHA_VANTAGE_URL")

    if not api_key:
        print("[ERROR] STOCK_API_KEY is missing (check your .env file)")
        return

    if not url:
        print("[ERROR] ALPHA_VANTAGE_URL is missing (check your .env file)")
        return

    # 2. Call Alpha Vantage API
    print("[STEP] Calling Alpha Vantage API...")
    params = {
        "function": "TIME_SERIES_DAILY",
        "symbol": symbol,
        "apikey": api_key,
    }

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
    except Exception as exc:
        print("[ERROR] Error while calling API:", exc)
        return

    # Handle common Alpha Vantage error messages
    if "Error Message" in data:
        print("[ERROR] API returned error:", data["Error Message"])
        return
    if "Note" in data:
        print("[ERROR] API limit reached or temporary issue:", data["Note"])
        return

    # 3. Parse JSON for latest day
    try:
        time_series = data["Time Series (Daily)"]
        # Keys are dates as strings. First one is usually the latest.
        latest_date = sorted(time_series.keys(), reverse=True)[0]
        record = time_series[latest_date]

        open_price = float(record["1. open"])
        high_price = float(record["2. high"])
        low_price = float(record["3. low"])
        close_price = float(record["4. close"])
        volume = int(record["5. volume"])
    except Exception as exc:
        print("[ERROR] Failed to parse JSON:", exc)
        print("[DEBUG] Raw API response:", json.dumps(data, indent=2))
        return

    print(f"[STEP] Fetched data for {symbol} on {latest_date}")

    # 4. Connect to PostgreSQL
    print("[STEP] Connecting to PostgreSQL...")
    try:
        conn = psycopg2.connect(
            dbname=os.getenv("POSTGRES_DB"),
            user=os.getenv("POSTGRES_USER"),
            password=os.getenv("POSTGRES_PASSWORD"),
            host="postgres",  # service name from docker-compose
            port=5432,
        )
        cur = conn.cursor()
    except Exception as exc:
        print("[ERROR] Could not connect to PostgreSQL:", exc)
        return

    # 5. Create table if it does not exist
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS stock_data (
        id SERIAL PRIMARY KEY,
        symbol VARCHAR(10) NOT NULL,
        date DATE NOT NULL,
        open NUMERIC,
        high NUMERIC,
        low NUMERIC,
        close NUMERIC,
        volume BIGINT,
        created_at TIMESTAMP DEFAULT NOW()
    );
    """

    # Optional: avoid duplicates for (symbol, date)
    add_unique_index_sql = """
    DO $$
    BEGIN
        IF NOT EXISTS (
            SELECT 1
            FROM   pg_indexes
            WHERE  schemaname = 'public'
            AND    indexname = 'idx_stock_unique'
        ) THEN
            CREATE UNIQUE INDEX idx_stock_unique
            ON stock_data (symbol, date);
        END IF;
    END
    $$;
    """

    # 6. Insert row (upsert style: insert and ignore on conflict)
    insert_sql = """
    INSERT INTO stock_data (symbol, date, open, high, low, close, volume)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (symbol, date) DO UPDATE
    SET open = EXCLUDED.open,
        high = EXCLUDED.high,
        low = EXCLUDED.low,
        close = EXCLUDED.close,
        volume = EXCLUDED.volume;
    """

    try:
        cur.execute(create_table_sql)
        cur.execute(add_unique_index_sql)
        cur.execute(
            insert_sql,
            (symbol, latest_date, open_price, high_price, low_price, close_price, volume),
        )
        conn.commit()
        print("[STEP] Stock data saved successfully!")
    except Exception as exc:
        conn.rollback()
        print("[ERROR] Failed to insert into DB:", exc)
    finally:
        cur.close()
        conn.close()
        print("[STEP] DB connection closed.")


if __name__ == "__main__":
    fetch_and_store_stock()
