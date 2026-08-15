# MONITOR uzstādīšana — strādājoša SatNOGS stacija
## Mērķis
Pievienot MONITOR, nemainot strādājošās SatNOGS stacijas uztveršanu.
## Nepieciešams
`monitor/monitor.py`, `monitor/web/` un pašreizējā ALFA versijā
`monitor/orbit-src/python-sgp4` AZ/ELEV aprēķiniem.
## Konfigurācija
`SATNOGS_MONITOR_STATION_ROOT` norāda stacijas sakni.
`SATNOGS_MONITOR_STATION_ID` ir stacijas ID override.
Noklusējuma ports ir 8080. Dienas žurnāls nav obligāts.
Lai to lietotu: `SATNOGS_MONITOR_SIGNAL_LOG=1`.
## Palaišana
No stacijas saknes: `python3 monitor/monitor.py`
Pārbaude: `/api/health` un MONITOR sākumlapa.
MONITOR izmanto SatNOGS Network/DB datus un nepiekļūst SDR vadībai.
