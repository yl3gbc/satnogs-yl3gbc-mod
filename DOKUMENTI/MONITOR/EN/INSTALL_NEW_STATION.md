# MONITOR installation — new SatNOGS station
First install and verify a working SatNOGS Client station.
Then add `monitor/` with `monitor.py`, `web/` and current ALPHA
`orbit-src/python-sgp4`. Configure station root and station ID if needed.
Start `python3 monitor/monitor.py` and verify `/api/health`, station data,
next/active satellite and AZ/ELEV. Artifacts API is not required for BASIC.
