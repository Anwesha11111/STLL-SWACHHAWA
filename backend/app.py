from fastapi import FastAPI
from backend.middleware import RequestMetricsMiddleware
from backend.data_store import fetch_latest_incidents

app = FastAPI(title="STLL Swachhawa API")
app.add_middleware(RequestMetricsMiddleware)


@app.get("/map-nodes")
def get_map_nodes():
    return {
        "nodes": [
            {
                "device_id": "MOCK-DELHI-04",
                "latitude": 28.6448,
                "longitude": 77.2167,
                "status": "active",
            }
        ]
    }


@app.get("/historical")
def get_historical():
    return {
        "history": [
            {"timestamp": "2026-05-31T00:00:00Z", "pm25": 120.5, "pm10": 240.3},
            {"timestamp": "2026-05-31T01:00:00Z", "pm25": 134.2, "pm10": 257.9},
        ]
    }


@app.get("/incidents")
def get_incidents():
    try:
        incidents = fetch_latest_incidents(limit=10)
        return {"incidents": incidents}
    except Exception:
        return {
            "incidents": [
                {
                    "id": 1,
                    "device_id": "MOCK-DELHI-04",
                    "severity": "high",
                    "metric": "pm25",
                    "value": 362.1,
                    "timestamp": "2026-05-31T03:20:00Z",
                }
            ],
            "warning": "Could not query incidents from database. Falling back to sample data.",
        }
