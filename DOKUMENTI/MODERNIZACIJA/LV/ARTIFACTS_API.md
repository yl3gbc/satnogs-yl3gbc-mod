# SatNOGS Artifacts API

## Kas tas ir
SatNOGS Artifacts API tiek izmantots HDF5 artifacts
ģenerēšanai un augšupielādei uz SatNOGS DB.

Tas nav tas pats, kas SatNOGS Network API.

## Obligātums

### BASIC režīms
Artifacts API nav obligāts.

Bez tā turpina darboties:
- SatNOGS stacija;
- MONITOR pamatfunkcijas;
- TRACKER orbitālā daļa;
- AOS / LOS / AZ / ELEV;
- SatNOGS Network observation dati;
- neatkarīgais DIENAS ŽURNĀLS.

### FULL MODIFICATION režīms
Pilnai YL3GBC SatNOGS modifikācijas funkcionalitātei
Artifacts API ir ieteicams un artifacts funkcijām nepieciešams.

Tas paredzēts:
- HDF5 artifacts;
- paplašinātai RF analīzei;
- artifacts apskatei ARHĪVĀ;
- turpmākām RF un signāla analīzes iespējām.

## SatNOGS konfigurācija
Artifacts funkciju ieslēdz ar:

`SATNOGS_ARTIFACTS_ENABLED=True`

Noklusējuma API:

`SATNOGS_ARTIFACTS_API_URL=https://db.satnogs.org/api/`

Nepieciešams SatNOGS DB lietotāja API token:

`SATNOGS_ARTIFACTS_API_TOKEN=...`

API tokens ir slepens un to nedrīkst publicēt GitHub.

## Svarīgi
Parastais waterfall PNG un SatNOGS output faili nav tas pats,
kas HDF5 artifacts. SatNOGS Client tos apstrādā atsevišķi.

Tāpēc Artifacts API trūkums nedrīkst apturēt visu MONITOR.
Sistēmai jāprot darboties gan BASIC, gan FULL režīmā.
