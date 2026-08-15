# Dienas žurnāls — jauna SatNOGS stacija

## Mērķis
Uzstādīt YL3GBC dienas signāla žurnālu kopā ar jaunu SatNOGS staciju.
Vispirms SatNOGS Client stacijai jādarbojas un jāsaņem observation darbi.

## Nepieciešamās daļas
- `app/satnogs-snr.py`
- `app/satnogs-post`
- stacijas `logs/` direktorija
- Docker bind mount `./logs` → `/satnogs-logs`

## 1. Sagatavo failus
YL3GBC modifikācijas `app/` direktorijā jābūt
`satnogs-snr.py` un `satnogs-post`.
Abiem izpildāmajiem failiem jābūt ar izpildes tiesībām.

## 2. Sagatavo žurnālu
Stacijas direktorijā izveido `logs/`.
Konteinerā žurnāla ceļš ir `/satnogs-logs`.

## 3. Docker konfigurācija
`satnogs_client` videi pievieno:
`SATNOGS_SIGNAL_LOG_PATH=/satnogs-logs`
un bind mount `./logs:/satnogs-logs`.
`app/` jābūt pieejamam konteinerā kā `/app`.

## 4. Post-observation
SatNOGS konfigurācijā izmanto:
`SATNOGS_POST_OBSERVATION_SCRIPT=/app/satnogs-post {{ID}} {{FREQ}} {{TLE}} {{TIMESTAMP}} {{BAUD}} {{SCRIPT_NAME}}`

## 5. Darbība
Pēc observation `satnogs-post` izsauc `satnogs-snr.py`.
Tas nolasa waterfall datus, aprēķina SIGNAL, TROKSNI un SNR
un pieraksta rezultātu dienas failā.

## 6. Pārbaude
Pēc pirmā pabeigtā observation pārbauda:
`logs/signal-YYYY-MM-DD.txt`

Ja fails ir izveidots, dienas žurnāls darbojas.
