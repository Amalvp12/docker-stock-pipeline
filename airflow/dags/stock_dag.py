from datetime import datetime, timedelta
import sys

from airflow import DAG
from airflow.operators.python import PythonOperator

# Make sure Airflow can find our script
sys.path.append("/opt/airflow/scripts")
from fetch_stock import fetch_and_store_stock  # noqa: E402

default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="stock_data_pipeline",
    default_args=default_args,
    description="Fetch daily stock data from Alpha Vantage and store in PostgreSQL",
    schedule_interval="@daily",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["stocks", "alpha_vantage"],
) as dag:

    fetch_task = PythonOperator(
        task_id="fetch_and_store_stock",
        python_callable=fetch_and_store_stock,
    )

    fetch_task
