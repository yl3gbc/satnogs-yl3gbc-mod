# MONITOR installation — existing SatNOGS station
Add MONITOR without changing the working SatNOGS receiver setup.
Required: `monitor/monitor.py`, `monitor/web/` and, in the current ALPHA,
`monitor/orbit-src/python-sgp4` for AZ/ELEV calculations.
`SATNOGS_MONITOR_STATION_ROOT` points to the station root.
`SATNOGS_MONITOR_STATION_ID` is the station ID override.
Default port: 8080. The daily signal log is optional.
Start with `python3 monitor/monitor.py` and verify `/api/health`.
