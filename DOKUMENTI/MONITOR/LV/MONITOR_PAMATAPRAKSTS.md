# YL3GBC SatNOGS MONITOR — pamatapraksts

## Kas ir MONITOR
YL3GBC SatNOGS MONITOR ir SatNOGS staciju tīmekļa pārraudzības sistēma.
Tā paredzēta savas vai citas izvēlētas SatNOGS stacijas novērojumu apskatei.

MONITOR neaizstāj SatNOGS Network vai SatNOGS Client.
Tas apkopo un attēlo SatNOGS datus ērtākā vienotā saskarnē.

## Datu avoti
Pamata dati tiek saņemti no SatNOGS Network/API.
Papildus var izmantot YL3GBC lokālo dienas žurnālu.
Dienas žurnāls nav obligāts — MONITOR darbojas arī bez tā.

## Stacijas izvēle
Atbalstīta NOKLUSĒJUMA, PAGAIDU un SAGLABĀTA stacija.
Sistēma nav paredzēta tikai YL3GBC station 2729.

## Pašreiz pabeigtais MONITOR
- nākamais un aktīvais satelīts;
- NORAD, Observation ID, frekvence, režīms un satelīta attēls;
- AOS, LOS, MAX ELEV, AZ TAGAD un ELEV TAGAD;
- automātiska NĀKAMAIS → AKTĪVAIS → LOS → NĀKAMAIS pāreja;
- STATUSS, PAKETES, ELEVĀCIJA, SNR un RF;
- pabeigto observation tabula bez nākotnes observation;
- izvēles lokālā žurnāla SIGNAL, TROKSNIS, SNR un PAKETES;
- datu sasaistīšana pēc Observation ID;
- 10 interfeisa valodas.

## Pakešu dati
Ja pieejams gan SatNOGS Network, gan lokālais žurnāls,
MONITOR neļauj lokālai 0 vērtībai pārrakstīt lielāku Network pakešu skaitu.

## Sistēmas uzbūve
MONITOR ir 1. slānis trīs slāņu sistēmā.
2. slānis ir TRACKER, bet 3. slānis — ARHĪVS / VĒSTURE.
Slānis nav versija, bet atsevišķa vienas sistēmas darba vide.

## Statuss
1. slānis MONITOR ir PABEIGTS.
Nākamais darbs sākas ar 11. punktu — TRACKER AOS → MAX → LOS karti.
