# Дневной журнал — работающая SatNOGS станция
Добавьте журнал YL3GBC, не заменяя рабочую конфигурацию.

Нужны `app/satnogs-snr.py`, `app/satnogs-post` и `logs/`.
Docker: `./logs` → `/satnogs-logs`.
Установите `SATNOGS_SIGNAL_LOG_PATH=/satnogs-logs`.
Post-observation должен вызывать `/app/satnogs-post`.

После observation проверьте `logs/signal-YYYY-MM-DD.txt`.
