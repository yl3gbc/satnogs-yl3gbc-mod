# Daily signal log — existing SatNOGS station
Add the YL3GBC daily signal log without replacing a working SatNOGS setup.

Required: `app/satnogs-snr.py`, `app/satnogs-post`, `logs/`.
Docker must mount `./logs` to `/satnogs-logs`.
Set `SATNOGS_SIGNAL_LOG_PATH=/satnogs-logs`.
The existing post-observation chain must call `/app/satnogs-post`.

After a completed observation verify:
`logs/signal-YYYY-MM-DD.txt`
