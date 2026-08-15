# YL3GBC SatNOGS modernizācija — strādājoša stacija
## Mērķis
Pievienot modernizāciju jau strādājošai SatNOGS stacijai, nesabojājot tās pamata darbu.
## Pirms izmaiņām
Pārbauda, ka SatNOGS Client saņem observation un esošā SDR konfigurācija darbojas.
Esošo `station.env` nepārraksta akli — YL3GBC parametrus pievieno esošajai konfigurācijai.
## Modernizācijas daļas
`app/` satur post-observation apstrādi, SatYAML papildinājumus, attēlu, SSTV,
METEOR, IQ un citas papildfunkcijas. `monitor/` ir neatkarīga MONITOR sistēma.
`logs/` paredzēts izvēles dienas signāla žurnālam.
## Docker
`app/` konteinerā jābūt pieejamam kā `/app`, `logs/` kā `/satnogs-logs`.
SatYAML runtime tiek piesaistīts SatNOGS satyml direktorijai.
Station2729 izmantotais otrais `/home/yl3gbc1/station2729/app` mount ir konkrētās
stacijas ceļš un universālā instalācijā jāpielāgo faktiskajai stacijas vietai.
## station.env
Jāsaglabā savs STATION ID, koordinātes, SDR draiveris un gain iestatījumi.
Post-observation izmanto `/app/satnogs-post {{ID}} {{FREQ}} {{TLE}} {{TIMESTAMP}} {{BAUD}} {{SCRIPT_NAME}}`.
Artifacts, SSTV, IQ un citas papildfunkcijas ieslēdz tikai tad, ja tās nepieciešamas.
## Pārbaude
Pēc modernizācijas vispirms pārbauda SatNOGS Client, pēc tam post-observation
funkcijas, dienas žurnālu un MONITOR. Vienas papildfunkcijas kļūme nedrīkst
automātiski nozīmēt visas stacijas pamata uztveršanas kļūmi.
