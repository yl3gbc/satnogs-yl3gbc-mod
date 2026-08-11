# YL3GBC SatNOGS Monitor

SatNOGS monitor and independent signal-log addon.

## Monitor
Run: `python3 monitor/monitor.py`
Default port: `8080`

Includes MONITOR/TRACKER/ARCHIVE layers, LV/EN/PL/RU languages, SatNOGS DB satellite names, UTC/local time and chart selector.

## Signal log
`signal-log/` contains `satnogs-snr.py` and `satnogs-post`.
The monitor does not depend on local signal TXT files.
