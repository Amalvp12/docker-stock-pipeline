# Dockerized Stock Data Pipeline (Airflow + PostgreSQL)

Very simple, step‑by‑step version.

## 1. Requirements

- Docker Desktop installed and running
- Internet connection
- Alpha Vantage API key (free to create)

## 2. Files in this project

- `docker-compose.yml` – starts PostgreSQL + Airflow (webserver + scheduler)
- `.env` – stores passwords and API key
- `airflow/dags/stock_dag.py` – Airflow DAG (pipeline definition)
- `scripts/fetch_stock.py` – Python code that calls API and writes into DB

## 3. First time setup

1. Open this folder in a terminal (PowerShell):
   ```bash
   cd docker-stock-pipeline
   ```

2. Edit `.env` and **change**:
   ```bash
   STOCK_API_KEY=demo
   ```
   to your real Alpha Vantage key.

3. Start everything:
   ```bash
   docker compose up --build
   ```

4. Wait until you see in the logs:
   ```
   Listening at: http://0.0.0.0:8080
   ```
   and **no errors**.

## 4. Open Airflow UI

1. Open your browser and go to:
   - http://localhost:8080

2. Login:
   - Username: `admin`
   - Password: `admin`

3. You should see a DAG named:
   - `stock_data_pipeline`

4. Turn the DAG switch **ON** (right side).

5. Click the DAG name → click the **Play ▶ button** → `Trigger DAG` once.

## 5. Check the database

To quickly check data is in PostgreSQL:

```bash
docker exec -it stock_postgres psql -U airflow -d airflow
```

In the `psql` prompt:

```sql
SELECT * FROM stock_data ORDER BY date DESC LIMIT 5;
```

You should see recent rows for your stock symbol.

Type `\q` to exit `psql`.

## 6. Stopping everything

Press `Ctrl + C` in the terminal where `docker compose up` is running, then:

```bash
docker compose down
```

If you also want to delete the database data:

```bash
docker compose down --volumes
```

That's it. Every day the DAG will fetch the latest daily data and store it in PostgreSQL.
