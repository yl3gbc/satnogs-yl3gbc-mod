# SatNOGS monitor — plan

Monitor is an add-on inside the same single image `yl3gbc/satnogs-client:addons`.
Listens on 127.0.0.1:8080. Same technology as the SONIKS monitor (FastAPI + DuckDB via db_dev), no MQTT.
Data: SatNOGS Network API (observations) + SatNOGS DB artifacts .h5 (signal/SNR, uses SATNOGS_ARTIFACTS_API_TOKEN from station.env).
Daily journal like SONIKS. Design: original SONIKS variant with inner menus (screenshot pending).
Compose port `127.0.0.1:8080:8080` is added only when the new monitor is ready: the old satnogs-monitor.service holds 8080.

## Stages
1. Build base: DuckDB, Python 3.15, uv, FastAPI/uvicorn, sgp4, db_dev in a separate Docker stage.
2. Data collection: Network API + DB artifacts into DuckDB.
3. Daily journal.
4. Pages: overview, satellites, history, orbit, image gallery, inner menus.
5. Offline test.
6. Compose port, stop old monitor service, Docker Hub push, manual.

## SONIKS monitor reference (yl3gbc-radio-addons, branch monitor)
- Code: addons/monitor/app/src/monitor/ (web, db, collector, journal, history, modes, offline, orbit, portal, satellite, archive, config) + static/.
- portal.py (SONIKS portal) is replaced by the SatNOGS Network API; collector MQTT publishing is dropped.
- Build (~1 h): DuckDB core e08224d653fcade680e471709e9a9035223989df -> /opt/duckdb/lib/libduckdb.so;
  CPython 3.15 from git -> /opt/python; Rust + uv (main) from git;
  venv /opt/monitor: FastAPI master, uvicorn main, sgp4, all from source;
  db_dev from ~/soniks-client-new/libs/db_dev2.1.0 (C API over ctypes).
- Runtime: PATH=/opt/monitor/bin:/opt/python/bin, DB_DEV_LIBRARY=/opt/duckdb/lib/libduckdb.so, PYTHONUNBUFFERED=1.

## Open questions
- db_dev source: build context from ~/soniks-client-new/libs/db_dev2.1.0 (private) or copied into this public repo.
- Separate build stage for the monitor (keeps the 1 h build cached): to confirm.
- SGP4_REF and other build args from the SONIKS docker-compose.build.yml.
- Screenshot of the original inner-menu design.
