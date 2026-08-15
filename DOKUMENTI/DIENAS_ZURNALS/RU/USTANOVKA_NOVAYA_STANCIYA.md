# Дневной журнал — новая SatNOGS станция
Сначала проверьте работу SatNOGS Client и получение observations.

Нужны `app/satnogs-snr.py`, `app/satnogs-post` и `logs/`.
Docker: `./logs` → `/satnogs-logs`.
Установите `SATNOGS_SIGNAL_LOG_PATH=/satnogs-logs`.
Настройте `SATNOGS_POST_OBSERVATION_SCRIPT` на `/app/satnogs-post`.

После observation проверьте `logs/signal-YYYY-MM-DD.txt`.
