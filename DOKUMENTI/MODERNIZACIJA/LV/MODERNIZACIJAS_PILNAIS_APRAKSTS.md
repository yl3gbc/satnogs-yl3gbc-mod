# YL3GBC SatNOGS modernizācija — pilnais apraksts

## Mērķis
Projekta mērķis ir paplašināt strādājošu SatNOGS staciju,
saglabājot SatNOGS Client pamatdarbību un pievienojot papildu funkcijas.

## Galvenās daļas
- SatYAML un satelītu aprakstu papildinājumi;
- post-observation apstrāde;
- neatkarīgs dienas signāla žurnāls;
- YL3GBC SatNOGS MONITOR;
- satelītu attēlu un papilddatu apstrāde;
- WATERFALL / ARTIFACTS integrācijas iespējas;
- turpmākais TRACKER un ARHĪVS / VĒSTURE.

## Darbības princips
Modernizācija neaizstāj SatNOGS Client un SatNOGS Network.
Papildinājumi tiek veidoti ap strādājošo SatNOGS sistēmu tā,
lai pamata uztveršana turpinātu darboties arī bez izvēles papildinājumiem.

## Dienas žurnāls
Pēc observation var tikt aprēķināts SIGNAL, TROKSNIS, SNR un PAKETES.
Dati tiek glabāti lokāli pa dienām un sasaistīti ar Observation ID.
Žurnāls ir neatkarīgs un MONITOR darbībai nav obligāts.

## MONITOR
MONITOR ir trīs slāņu sistēma:
1. MONITOR — kas notiek tagad;
2. TRACKER — kur satelīts iet un ko stacija uztver;
3. ARHĪVS / VĒSTURE — kas notika agrāk un kāds bija rezultāts.

1. slānis MONITOR ir pabeigts.
Nākamais izstrādes darbs ir TRACKER 11. punkts —
pilna AOS → MAX → LOS pārlidojuma karte.

## Artifacts
Artifacts API nav obligāts BASIC modernizācijai.
Tas paredzēts HDF5 artifacts un paplašinātai RF/artifact analīzei.
Standarta SatNOGS waterfall un Artifacts nav viena un tā pati funkcija.

## Universāla izmantošana
Mērķis ir, lai modernizācija nebūtu piesaistīta tikai station 2729
un to varētu izmantot arī citas SatNOGS stacijas.

## Attīstības princips
Vecais ALFA plāns saglabā sākotnējo projekta ieceri.
Jaunais numurētais plāns nosaka pašreizējo darbu secību.
Tie tiek izmantoti kopā, nevis viens aizstāj otru.
