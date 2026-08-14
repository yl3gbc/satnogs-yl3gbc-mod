# YL3GBC SatNOGS projekta statuss


## 2026-08-13 — MONITOR ALFA progress

Pabeigti MONITOR ALFA punkti 1–5.

- Staciju izvēle: noklusējuma, pagaidu un saglabātās stacijas.
- Var mainīt noklusējuma staciju un dzēst saglabātās stacijas.
- Nākamais/aktīvais pārlidojums ar satelīta nosaukumu, NORAD, Observation ID, attēlu, frekvenci un modi.
- Aktīvais pārlidojums tiek saglabāts lokāli līdz LOS arī tad, ja SatNOGS jobs pazūd.
- SGP4 aprēķini darbojas: AZ TAGAD, ELEV TAGAD, AOS/LOS un MAX elevācija.
- Automātiska pāreja NĀKAMAIS → ONLINE → LOS.
- Laiki: UTC, MANS LAIKS un STACIJAS LAIKS tikai tad, ja tas atšķiras.
- Stacijas laika zona tiek noteikta pēc koordinātēm.
- Valodu izvēlne paplašināta līdz 10 valodām.
- Novērojumu statusi tiek lokalizēti.
- Angļu valoda noteikta kā noklusējuma valoda.

## 2026-08-14 — 6. punkts — grafiki un dienas žurnāls

- STATUSS grafiks darbojas un ir pārbaudīts.
- PAKETES grafiks darbojas un ir pārbaudīts.
- ELEVĀCIJAS grafiks darbojas no SatNOGS max_altitude datiem.
- SNR grafiks darbojas no izvēles dienas žurnāla SNR P95 datiem.
- RF grafiks pievienots: SIGNĀLS un TROKSNIS.
- Dienas lokālais žurnāls ir izvēles papildinājums, nevis obligāta MONITOR daļa.
- Bez dienas žurnāla MONITOR turpina izmantot SatNOGS Network/API datus.
- Pievienots /api/signal-log un sasaistīšana pēc Observation ID.
- Izlabota SIGNAL/SNR kartīšu izvēles loģika: netiek izmantots nākotnes rows[0].
- Kartītes izvēlas jaunāko pabeigto novērojumu ar dienas žurnāla ierakstu.
- Ja žurnāla ieraksta nav, tiek izmantots jaunākais pabeigtais novērojums.
- Station2729 pārbaudīts: dienas žurnāls ir ieslēgts, pieejams un dod reālus datus.
- Publiskais MONITOR pārbaudīts arī bez lokālā dienas žurnāla.
- Tabulā pievienoti SIGNĀLS / TROKSNIS / SNR P95 / PAKETES dati.
- Dienas žurnāla IESLĒGTS/ATSLĒGTS statuss pieejams visās 10 valodās.
- 6. punkts: DAĻĒJI PABEIGTS.
- Atlicis: RF grafika publiskā pārbaude.
