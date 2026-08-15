# MONITOR uzstādīšana — jauna SatNOGS stacija
## Secība
Vispirms izveido un pārbauda strādājošu SatNOGS Client staciju.
Pēc tam pievieno `monitor/` direktoriju ar `monitor.py`, `web/`
un pašreizējā ALFA versijā `orbit-src/python-sgp4`.
## Iestatījumi
Norāda stacijas sakni un vajadzības gadījumā
`SATNOGS_MONITOR_STATION_ID`. Noklusējuma ports ir 8080.
Dienas žurnāls ir atsevišķs izvēles papildinājums.
## Pārbaude
Palaiž `python3 monitor/monitor.py`, pārbauda `/api/health`,
stacijas datus, nākamo/aktīvo satelītu un AZ/ELEV.
Artifacts API nav nepieciešams MONITOR BASIC darbībai.
## Pašreizējais ierobežojums
Automātiska stacijas ID nolasīšana no SatNOGS konfigurācijas vēl ir plānota.
