# MONITOR — установка на работающую SatNOGS станцию
Добавьте MONITOR, не изменяя рабочую конфигурацию приёмника.
Нужны `monitor/monitor.py`, `monitor/web/` и в текущей ALPHA
`monitor/orbit-src/python-sgp4` для AZ/ELEV.
`SATNOGS_MONITOR_STATION_ID` используется как override. Порт: 8080.
Запуск: `python3 monitor/monitor.py`. Проверка: `/api/health`.
