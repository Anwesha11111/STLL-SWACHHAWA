import os
import logging
from datetime import datetime
from typing import Any, Dict

from influxdb_client import InfluxDBClient, Point, WritePrecision
from psycopg import connect
from psycopg.rows import dict_row

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

POSTGRES_HOST = os.environ.get("POSTGRES_HOST", "localhost")
POSTGRES_PORT = int(os.environ.get("POSTGRES_PORT", "5432"))
POSTGRES_USER = os.environ.get("POSTGRES_USER", "stll")
POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "stll_pass")
POSTGRES_DB = os.environ.get("POSTGRES_DB", "stll_db")

INFLUXDB_HOST = os.environ.get("INFLUXDB_HOST", "localhost")
INFLUXDB_PORT = os.environ.get("INFLUXDB_PORT", "8086")
INFLUXDB_ORG = os.environ.get("INFLUXDB_ORG", "stll")
INFLUXDB_BUCKET = os.environ.get("INFLUXDB_BUCKET", "stll_bucket")
INFLUXDB_TOKEN = os.environ.get("INFLUXDB_TOKEN", "stll-token")


def get_postgres_connection():
    dsn = (
        f"host={POSTGRES_HOST} port={POSTGRES_PORT} dbname={POSTGRES_DB} "
        f"user={POSTGRES_USER} password={POSTGRES_PASSWORD}"
    )
    return connect(dsn, row_factory=dict_row)


def init_postgres_schema() -> None:
    sql = """
    CREATE TABLE IF NOT EXISTS telemetry (
        id SERIAL PRIMARY KEY,
        device_id TEXT NOT NULL,
        timestamp TIMESTAMPTZ NOT NULL,
        pm25 DOUBLE PRECISION,
        pm10 DOUBLE PRECISION,
        temperature DOUBLE PRECISION
    );

    CREATE TABLE IF NOT EXISTS incidents (
        id SERIAL PRIMARY KEY,
        device_id TEXT NOT NULL,
        metric TEXT NOT NULL,
        value DOUBLE PRECISION NOT NULL,
        severity TEXT NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now()
    );
    """
    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()
    logging.info("Postgres schema verified")


def write_to_postgres(payload: Dict[str, Any]) -> None:
    metrics = payload.get("metrics", {})
    timestamp = payload.get("timestamp")
    try:
        timestamp_value = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except Exception:
        timestamp_value = datetime.utcnow()

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO telemetry (device_id, timestamp, pm25, pm10, temperature) VALUES (%s, %s, %s, %s, %s)",
                (
                    payload.get("device_id"),
                    timestamp_value,
                    metrics.get("pm25"),
                    metrics.get("pm10"),
                    metrics.get("temperature"),
                ),
            )
        conn.commit()
    logging.info("Telemetry written to Postgres for device %s", payload.get("device_id"))


def write_to_influx(payload: Dict[str, Any]) -> None:
    metrics = payload.get("metrics", {})
    timestamp = payload.get("timestamp")
    try:
        time_value = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except Exception:
        time_value = datetime.utcnow()

    url = f"http://{INFLUXDB_HOST}:{INFLUXDB_PORT}"
    with InfluxDBClient(url=url, token=INFLUXDB_TOKEN, org=INFLUXDB_ORG) as client:
        writer = client.write_api(write_options=WritePrecision.NS)
        point = (
            Point("air_quality")
            .tag("device_id", payload.get("device_id", "unknown"))
            .field("pm25", float(metrics.get("pm25", 0.0)))
            .field("pm10", float(metrics.get("pm10", 0.0)))
            .field("temperature", float(metrics.get("temperature", 0.0)))
            .time(time_value)
        )
        writer.write(bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG, record=point)
    logging.info("Telemetry written to InfluxDB for device %s", payload.get("device_id"))


def write_incident(payload: Dict[str, Any], metric: str, severity: str = "high") -> None:
    metrics = payload.get("metrics", {})
    value = metrics.get(metric)
    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO incidents (device_id, metric, value, severity) VALUES (%s, %s, %s, %s)",
                (payload.get("device_id"), metric, value, severity),
            )
        conn.commit()
    logging.info("Incident recorded in Postgres for device %s: %s=%s", payload.get("device_id"), metric, value)


def fetch_latest_incidents(limit: int = 10):
    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, device_id, metric, value, severity, created_at FROM incidents ORDER BY created_at DESC LIMIT %s",
                (limit,),
            )
            return cur.fetchall()
