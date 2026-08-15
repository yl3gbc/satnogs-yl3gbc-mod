# YL3GBC SatNOGS modernizācija — darba plāns

## 1. slānis — MONITOR — PABEIGTS
1. Stacijas izvēle: noklusējuma / pagaidu / saglabāta.
2. Stacijas un SatNOGS informācijas iegūšana.
3. Nākamais un aktīvais pārlidojums ar NORAD, OBS, FREQ, MODE un attēlu.
4. AZ TAGAD, ELEV TAGAD, AOS, LOS un MAX ELEV.
5. Automātiska NĀKAMAIS → AKTĪVAIS/TIEŠSAISTĒ → LOS → NĀKAMAIS pāreja.
6. STATUSS, PAKETES, ELEVĀCIJA, SNR un RF grafiki.
7. Izvēles dienas žurnāls: SIGNAL, TROKSNIS, SNR, PAKETES pēc Observation ID.
8. MONITOR darbojas arī bez dienas žurnāla.
9. Pabeigto observation tabulas bez nākotnes observation; pareizs pakešu skaits.
10. 10 valodu atbalsts.

## 2. slānis — TRACKER — NĀKAMAIS DARBS
11. Pilna AOS → MAX → LOS pārlidojuma karte.
12. Satelīta kustība kartē reālā laikā.
13. Režīmi TAGAD un PILNS PĀRLIDOJUMS.
14. AOS / TAGAD / MAX / LOS laika josla.
15. Pilna elevācijas līkne.
16. AZ / ELEV reāllaika panelis.
17. Nākamo pārlidojumu izvēle.
18. Pārlidojuma skruberis.
19. WATERFALL zem TRACKER konkrētajam Observation ID.
20. UZLIKT / LABOT / ATCELT observation, ja SatNOGS API to atļauj.
21. Rakstīšanas autentifikācija tikai servera pusē.

## 3. slānis — ARHĪVS / VĒSTURE
22. ŠODIENA un ARHĪVS.
23. Meklēšana pēc Observation ID, satelīta un NORAD.
24. Filtri: datums, satelīts, NORAD, vērtējums, 0 packets, UNKNOWN.
25. Pilna observation detaļu lapa.
26. WATERFALL un ARTIFACTS.
27. SatNOGS un lokālā žurnāla datu avotu nodalīšana.
28. 0 packets automātiski nenozīmē BAD.
29. Observation labošana, neejot uz SatNOGS mājaslapu.
30. Dienas kopsavilkums un statistika.

## Kopējie darbi
31. Automātiski nolasīt stacijas ID no SatNOGS konfigurācijas.
32. SATNOGS_MONITOR_STATION_ID saglabāt kā override.
33. MONITOR nedrīkst būt piesaistīts tikai station 2729.
34. Viena stacijas izvēle visiem trim slāņiem.
35. Vienoti SatNOGS API dati visiem slāņiem.
36. Saglabāt 10 valodu atbalstu.

## BETA
37. Footprint. 38. Dienas/nakts terminators. 39. Vairāki satelīti.
40. Vairāku orbītu trase. 41. Pilnīgāki SNR/RF/PAKETES grafiki.
42. Doplera līkne. 43. Observation salīdzināšana.
44. Kalendārs un ilgtermiņa statistika.
45. Plašāks WATERFALL / ARTIFACTS skats.

## Dokumentācijas darbi

### DIENAS ŽURNĀLS
- [x] LV pamata apraksts.
- [x] LV instalācija strādājošai stacijai.
- [x] LV instalācija jaunai stacijai.
- [x] EN abas instalācijas.
- [x] RU abas instalācijas.
- [x] Datu saglabāšana pirms sistēmas pārinstalēšanas.

### MONITOR
- [x] Pamatapraksts.
- [x] Paskaidrots jēdziens "slānis".
- [x] 1./2./3. slāņa nozīme.
- [x] LV ALFA pilnais apraksts.
- [x] LV visas sistēmas pilnais apraksts.
- [x] EN ALFA un pilnais apraksts.
- [x] RU ALFA pilnais apraksts.
- [x] RU visas sistēmas pilnais apraksts.
- [x] MONITOR instalācija strādājošai stacijai — LV/EN/RU.
- [x] MONITOR instalācija jaunai stacijai — LV/EN/RU.
- [x] Atjaunot MONITOR README ar visu dokumentu sarakstu.

Dokumentācija nedrīkst mainīt darba punktu numerāciju.
Nākamais programmas izstrādes darbs paliek 11. punkts — TRACKER.

### MODERNIZĀCIJA
- [x] LV pilnais modernizācijas apraksts.
- [x] EN pilnais modernizācijas apraksts.
- [x] RU pilnais modernizācijas apraksts.
- [x] Artifacts API apraksts.
- [x] MODERNIZACIJA README.
- [x] Modernizācijas instalācija strādājošai stacijai — LV/EN/RU.
- [x] Modernizācijas instalācija jaunai stacijai — LV/EN/RU.
- [x] Atjaunot MODERNIZACIJA README ar abu instalāciju instrukcijām.
