# MONITOR — установка на новую SatNOGS станцию
Сначала установите и проверьте SatNOGS Client.
Затем добавьте `monitor/`, `monitor.py`, `web/` и `orbit-src/python-sgp4`.
Запустите `python3 monitor/monitor.py` и проверьте `/api/health`,
данные станции, следующий/активный спутник и AZ/ELEV.
Artifacts API для BASIC-режима MONITOR не обязателен.
