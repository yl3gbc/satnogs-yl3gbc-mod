# YL3GBC SatNOGS MONITOR — pilnais apraksts

## Sistēmas mērķis
Vienota SatNOGS stacijas pārraudzības, satelīta pārlidojuma sekošanas un observation vēstures sistēma. Tā neaizstāj SatNOGS Client, Network vai DB.

## Slāņi
Slānis nav versija, bet vienas sistēmas darba vide. 1. MONITOR — kas notiek tagad. 2. TRACKER — kur satelīts iet un ko stacija uztver. 3. ARHĪVS/VĒSTURE — kas notika agrāk un kāds bija rezultāts.

## 1. slānis — MONITOR
PABEIGTS. Rāda staciju, aktīvo/nākamo satelītu, observation, AOS/LOS, AZ/ELEV, frekvenci, režīmu, statusu, paketes, SNR un RF.

## 2. slānis — TRACKER
Pilna AOS→MAX→LOS karte, reāllaika kustība, laika josla, elevācijas līkne, AZ/ELEV panelis, pārlidojumu izvēle, skruberis, WATERFALL un observation pārvaldība.

## 3. slānis — ARHĪVS / VĒSTURE
ŠODIENA/ARHĪVS, meklēšana, filtri, observation detaļas, WATERFALL, ARTIFACTS un statistika.

## Kopējais princips
Visiem slāņiem viena stacijas izvēle un vienoti SatNOGS dati. Dienas žurnāls ir izvēles papildinājums. Artifacts API vajadzīgs tikai artifacts funkcijām. Sistēma nedrīkst būt piesaistīta tikai station 2729.

## Statuss
MONITOR pabeigts. TRACKER ir nākamais darbs no 11. punkta. ARHĪVS/VĒSTURE sekos pēc tam.
