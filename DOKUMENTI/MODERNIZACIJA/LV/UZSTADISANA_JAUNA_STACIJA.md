# YL3GBC SatNOGS modernizācija — jauna stacija
## Secība
Vispirms izveido strādājošu SatNOGS Client staciju un pārbauda SDR uztveršanu.
Tikai pēc tam pievieno YL3GBC modernizācijas komponentus.
## Konfigurācija
No `station.env.example` pārnes vajadzīgos parametrus uz savu `station.env`.
Obligāti ievada savu STATION ID, koordinātes un SDR konfigurāciju; slepenos API
tokenus nedrīkst publicēt vai ievietot Git.
## Modernizācijas pieslēgšana
Pievieno `app/`, vajadzīgos SatYAML datus, `logs/`, IQ direktoriju un `monitor/`.
Docker konfigurācijā `/app`, `/satnogs-logs`, SatYAML runtime un IQ mount ceļi
jāpielāgo konkrētās stacijas direktorijām, nevis akli jākopē station2729 ceļi.
## Post-observation
Iestata `SATNOGS_POST_OBSERVATION_SCRIPT=/app/satnogs-post {{ID}} {{FREQ}} {{TLE}} {{TIMESTAMP}} {{BAUD}} {{SCRIPT_NAME}}`.
Post-observation palaiž YL3GBC papildu apstrādi pēc observation.
## Izvēles funkcijas
Dienas žurnāls un MONITOR var darboties neatkarīgi. Artifacts API nav obligāts
BASIC darbībai. SSTV, METEOR, IQ un citas funkcijas ieslēdz pēc stacijas vajadzības.
## Gala pārbaude
Pārbauda SatNOGS observation, post-observation, SatYAML, izvēles žurnālu un MONITOR.
Vecais ALFA plāns nosaka sākotnējo ieceri, jaunais numurētais plāns — darba secību.
