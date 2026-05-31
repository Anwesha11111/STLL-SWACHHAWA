#!/usr/bin/env python3
"""hardware_emulator.py

Emulates a small fleet of edge sensors by publishing JSON payloads
to an MQTT broker (Mosquitto) every 5 seconds. Uses paho-mqtt.
"""
import os
import time
import json
import random
import argparse
from datetime import datetime, timezone

try:
    import paho.mqtt.client as mqtt
except Exception:
    mqtt = None


BROKER_HOST = os.environ.get("MQTT_HOST", "localhost")
BROKER_PORT = int(os.environ.get("MQTT_PORT", 1883))
MQTT_USER = os.environ.get("MOSQ_USER", "devuser")
MQTT_PASS = os.environ.get("MOSQ_PASS", "devpass")
TOPIC = os.environ.get("MQTT_TOPIC", "stll/telemetry")
DEVICE_ID = os.environ.get("DEVICE_ID", "MOCK-DELHI-04")


def make_payload(device_id: str) -> str:
    payload = {
        "device_id": device_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "metrics": {
            "pm25": round(random.uniform(10.0, 250.0), 1),
            "pm10": round(random.uniform(20.0, 400.0), 1),
            "temperature": round(random.uniform(15.0, 45.0), 1),
        },
    }
    return json.dumps(payload)


def main():
    parser = argparse.ArgumentParser(description="Hardware emulator")
    parser.add_argument("--dry-run", action="store_true", help="Write payloads to local JSONL instead of MQTT")
    parser.add_argument("--out", default="emulator_output.jsonl", help="Output file for --dry-run")
    args = parser.parse_args()

    if args.dry_run:
        print(f"Running in dry-run mode, writing to {args.out}")
        try:
            with open(args.out, "a", encoding="utf-8") as fh:
                while True:
                    payload = make_payload(DEVICE_ID)
                    fh.write(payload + "\n")
                    fh.flush()
                    print(f"Wrote payload: {payload}")
                    time.sleep(5)
        except KeyboardInterrupt:
            print("Dry-run emulator stopped by user")
        return

    if mqtt is None:
        raise RuntimeError("paho-mqtt is not available; install it or use --dry-run")

    client = mqtt.Client()
    if MQTT_USER:
        client.username_pw_set(MQTT_USER, MQTT_PASS)

    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
    client.loop_start()

    try:
        while True:
            payload = make_payload(DEVICE_ID)
            client.publish(TOPIC, payload)
            print(f"Published to {TOPIC}: {payload}")
            time.sleep(5)
    except KeyboardInterrupt:
        print("Shutting down emulator")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
