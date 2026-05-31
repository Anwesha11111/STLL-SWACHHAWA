import json
import logging
import os
import time

from backend.data_store import init_postgres_schema, write_incident, write_to_influx, write_to_postgres

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

KAFKA_BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
KAFKA_TOPIC = os.environ.get("KAFKA_TOPIC", "stll_telemetry")
KAFKA_GROUP_ID = os.environ.get("KAFKA_GROUP_ID", "stll_consumer_group")
DRY_RUN = os.environ.get("KAFKA_DRY_RUN", "true").lower() in ("1", "true", "yes")

INCIDENT_THRESHOLD_PM25 = float(os.environ.get("INCIDENT_THRESHOLD_PM25", "350"))


def process_payload(payload: dict) -> None:
    logging.info("Received payload: %s", payload)
    if DRY_RUN:
        logging.info("Dry-run mode enabled; skipping writes")
        return

    write_to_postgres(payload)
    write_to_influx(payload)

    metrics = payload.get("metrics", {})
    pm25 = metrics.get("pm25")
    if pm25 is not None and float(pm25) > INCIDENT_THRESHOLD_PM25:
        write_incident(payload, metric="pm25", severity="critical")
        logging.warning("Incident threshold breached: pm25=%s", pm25)


def consume() -> None:
    init_postgres_schema()
    try:
        from kafka import KafkaConsumer
    except ImportError as exc:
        raise RuntimeError(
            "kafka-python is required to run the Kafka consumer. Install with `pip install kafka-python`."
        ) from exc

    logging.info("Starting Kafka consumer for topic %s", KAFKA_TOPIC)
    consumer = KafkaConsumer(
        KAFKA_TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS.split(","),
        group_id=KAFKA_GROUP_ID,
        auto_offset_reset="earliest",
        enable_auto_commit=True,
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
    )

    for record in consumer:
        if DRY_RUN:
            logging.info("Dry-run mode enabled; parsing only")
        try:
            payload = record.value
            process_payload(payload)
        except Exception as exc:
            logging.exception("Failed to process Kafka message: %s", exc)
        time.sleep(0.1)


if __name__ == "__main__":
    consume()
