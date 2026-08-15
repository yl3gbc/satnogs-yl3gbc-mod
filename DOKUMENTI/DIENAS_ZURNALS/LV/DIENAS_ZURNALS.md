# YL3GBC SatNOGS dienas žurnāls

## Statuss
Dienas žurnāls ir neatkarīgs izvēles papildinājums.
Tas nav obligāta MONITOR sastāvdaļa.
MONITOR darbojas arī bez dienas žurnāla.

## Pielietojums
Dienas žurnāls lokāli uzkrāj observation signāla datus:
- Observation ID
- SIGNAL
- TROKSNIS
- SNR P95
- PAKETES
- observation laiks

## Uzstādīšana
Dokumentācijā paredzēti divi varianti:
1. pievienošana jau strādājošai SatNOGS stacijai;
2. uzstādīšana kopā ar jaunu SatNOGS staciju.

## Žurnāla faili
Faili tiek veidoti pa dienām:
`logs/signal-YYYY-MM-DD.txt`

## MONITOR pieslēgums
MONITOR žurnālu izmanto tikai pēc izvēles.
Ieslēgšana:
`SATNOGS_MONITOR_SIGNAL_LOG=1`

API:
`/api/signal-log`

Sasaistīšana notiek pēc Observation ID.

## Darbība bez žurnāla
Ja žurnāls nav pieejams, MONITOR turpina izmantot
SatNOGS Network/API datus un nepārtrauc darbu.

## Pakešu loģika
Lokālā vērtība 0 nedrīkst pārrakstīt lielāku
SatNOGS Network pakešu skaitu.

## Datu saglabāšana pirms sistēmas pārinstalēšanas

Ja SatNOGS stacija tiek pārinstalēta vai pārcelta uz citu sistēmu,
dienas žurnāla vēsturiskos datus pirms tam jāsaglabā.

Jāsaglabā visa žurnālu direktorija:

`logs/`

Tajā atrodas dienu faili:

`signal-YYYY-MM-DD.txt`

## Datu atjaunošana jaunajā sistēmā

Pēc SatNOGS un dienas žurnāla uzstādīšanas:

1. aptur dienas žurnāla rakstīšanu;
2. atjauno saglabāto `logs/` direktoriju;
3. saglabā oriģinālos failu nosaukumus;
4. pārbauda failu pieejamību;
5. ieslēdz dienas žurnālu;
6. pārbauda MONITOR `/api/signal-log`.

Vecie dati pēc atjaunošanas paliek sasaistāmi ar
SatNOGS observation pēc Observation ID.

## Ieteikums

Pirms sistēmas pārinstalēšanas dienas žurnāla direktoriju
ieteicams saglabāt atsevišķā datu nesējā vai citā datorā.

Dienas žurnāla arhīvs nav atkarīgs no MONITOR instalācijas,
tāpēc to var pārvietot uz jaunu SatNOGS sistēmu.
