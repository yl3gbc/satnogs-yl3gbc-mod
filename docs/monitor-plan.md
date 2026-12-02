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

## Status 2026-12-02
- Stage 1 done (ccd68d6): monitor build base copied into the add-ons image, checked: Python 3.15.2+dev, db_dev SELECT 42.
- Stage 2a written on the PC (not committed): addons/monitor/app/src/monitor/ config.py, db.py, collector.py.
  Network API observations -> DuckDB; Link rel="next" pagination; 90 days on an empty DB, then last 2 days every 5 min.
- Stage 2b open: h5py + numpy + HDF5 in the build base for .h5 SNR, or the daily journal first.

## Raspberry Pi 5 (arm64), built on the Pi 2026-12-02
- Base: upstream satnogs-client tag 2.2 (3638568), `sudo docker build -t satnogs-client:local .`
- Add-ons: this repo at 93a0995 (before the monitor), `git submodule update --init --recursive`,
  same ADDONS as the PC, SDRplay API 3.15.2 .run (SHA-256 3a97ca76...382fe3, contains ARM64).
- soniks-airspy/install.sh: `/usr/lib/*-linux-gnu/SoapySDR` instead of the x86_64 path (needed for arm64).
- Checked: aarch64, satnogs-client 2.2, all 16 add-ons, one Airspy and one SDRplay Soapy module.
- Not on Docker Hub yet: push amd64 + arm64 under the same :addons tag when the PC is on.
