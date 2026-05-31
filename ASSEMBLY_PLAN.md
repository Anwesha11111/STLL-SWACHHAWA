# System Assembly Integration Plan

Overview: Four-week plan coordinating Engineers 1–3 to set up local dev, data ingestion, API & frontend, and end-to-end validation.

Week 1 — Core Setup (Foundational Environment Initialization)
- Engineer 3: Launch `docker-compose.yml` and verify services: Mosquitto, Kafka/Zookeeper, PostGIS, InfluxDB.
- Engineer 1: Create PostGIS schemas and test DB connections.
- Deliverables: Running compose stack, DB migrations skeleton, PostGIS sample tables.

Week 2 — Data Ingestion
- Engineer 3: Run `hardware_emulator.py` against local Mosquitto to stream telemetry.
- Engineer 1: Implement Kafka consumer to read MQTT->Kafka (or MQTT directly) and write to PostgreSQL and InfluxDB.
- Deliverables: Working ingestion pipeline, sample telemetry persisted in PostGIS and InfluxDB.

Week 3 — API Construction & Visual UI
- Engineer 1: Expose FastAPI endpoints `/map-nodes`, `/historical`, `/incidents` with DB integration.
- Engineer 2: Initialize Vite frontend, implement OSM map canvas, and query the API endpoints.
- Deliverables: Interactive map showing ingest nodes, historical charts, incident overlays.

Week 4 — End-to-End Validation
- Team: Run end-to-end tests and integration checks. Engineer 3 modifies emulator to test extreme events (e.g., PM2.5 > 350).
- Verify: Backend writes incidents, frontend updates, alerts are dispatched.
- Deliverables: Test reports, remediation notes, staging deployment to free tier.

Phase Notes & Guardrails
- Configuration: Keep secrets in environment and GitHub Actions secrets. Use `.env.example` as template.
- Security: Run OWASP ZAP in CI to scan builds. Introduce Vault or cloud KMS for production secrets.
- Observability: Capture logs from Kafka/Postgres/Influx and set up simple Grafana dashboards if desired.

Integration Checklist
- Compose services start cleanly: `docker-compose up --build`.
- Emulator publishes valid JSON to `stll/telemetry`.
- Kafka consumers process messages and persist to both databases.
- FastAPI endpoints return expected payloads and status codes.
- Frontend fetches and displays data within 30 seconds of ingestion.
