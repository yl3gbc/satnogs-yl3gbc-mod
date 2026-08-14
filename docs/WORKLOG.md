

## 2026-08-13/14 — MONITOR ALFA

- Pabeigti ALFA punkti 1–5.
- Staciju izvēle un maināma noklusējuma stacija.
- Nākamais/aktīvais pārlidojums ar reāliem SatNOGS datiem.
- SGP4: AOS, LOS, MAX, AZ TAGAD un ELEV TAGAD.
- UTC, lietotāja un stacijas laika zonas.
- 10 valodu izvēlne; EN ir noklusējuma valoda.
- Publiska testa instance sagatavota VPS:
  https://api.ylff.id.lv/monitors/
- Publiskā instance neizmanto savienojumu ar lokālo mājas staciju.
- Sākts 6. punkts — grafiki.
- Pabeigti STATUSS, PAKETES un ELEVĀCIJAS pamata grafiki.
- Pievienots SNR grafiks no dienas žurnāla SNR P95 datiem.
- Pievienots RF grafiks ar SIGNĀLS un TROKSNIS līknēm.
- Dienas žurnāls pieslēdzams pēc izvēles; bez tā MONITOR turpina darboties.
- Pievienots /api/signal-log un Observation ID sasaistīšana.
- Atrasta kļūda: rows[0] varēja būt nākotnes observation, tāpēc SIGNAL/SNR bija tukšs.
- SIGNAL/SNR kartītes pārslēgtas uz jaunāko pabeigto observation ar žurnāla datiem.
- Station2729 lokālā dienas žurnāla API darbība pārbaudīta ar reāliem datiem.
- Publiskā MONITOR darbība bez lokālā dienas žurnāla ir pārbaudīta.
- Tabulā pieslēgti lokālie SIGNĀLS, TROKSNIS, SNR P95 un PAKETES dati.
- Pievienots dienas žurnāla IESLĒGTS statuss visās 10 valodās.
- 6. punkts vēl nav aizvērts: jāapstiprina RF publiskajā MONITOR un režīms bez žurnāla.
