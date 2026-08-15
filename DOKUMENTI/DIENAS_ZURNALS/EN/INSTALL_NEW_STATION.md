# Daily signal log — new SatNOGS station
First verify that SatNOGS Client works and receives observations.

Provide `app/satnogs-snr.py`, `app/satnogs-post` and `logs/`.
Mount `./logs` to `/satnogs-logs`.
Set `SATNOGS_SIGNAL_LOG_PATH=/satnogs-logs`.
Configure `SATNOGS_POST_OBSERVATION_SCRIPT` to call `/app/satnogs-post`.

Verify `logs/signal-YYYY-MM-DD.txt` after an observation.
