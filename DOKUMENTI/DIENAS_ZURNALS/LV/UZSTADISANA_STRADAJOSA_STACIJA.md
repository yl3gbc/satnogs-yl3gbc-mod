# Dienas žurnāls — strādājoša SatNOGS stacija

## Mērķis
Pievienot YL3GBC dienas signāla žurnālu jau strādājošai stacijai,
neizjaucot esošo SatNOGS konfigurāciju.

## Nepieciešamās daļas
- `app/satnogs-snr.py`
- izsaukums no `app/satnogs-post`
- stacijas `logs/` direktorija
- Docker piesaiste `./logs:/satnogs-logs`

## 1. Sagatavo žurnāla direktoriju
Stacijas direktorijā izveido `logs/`.

## 2. Post-observation pieslēgums
Esošo post-observation skriptu nedrīkst akli pārrakstīt.
Tam jāizsauc `satnogs-snr.py`.

## 3. Docker piesaiste
Konteinerā izmanto `/satnogs-logs`,
kas piesaistīts stacijas `./logs` direktorijai.

## 4. SatNOGS konfigurācija
Jābūt ieslēgtam `SATNOGS_POST_OBSERVATION_SCRIPT`.

## 5. Pārbaude
Pēc observation jāparādās:
`logs/signal-YYYY-MM-DD.txt`
