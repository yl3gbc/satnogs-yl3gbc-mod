# ADR-0003: Saglabāt SatNOGS funkcionālo pamatu

Statuss: pieņemts.

## Lēmums

Oficiālā SatNOGS Client darbības loģika, novērojumu dzīves cikls, tīkla protokoli, datu nozīme un artefaktu savietojamība tiek saglabāta. Modernizācija nemaina SatNOGS funkcionālo būtību.

## Modernizācijas robežas

- Oficiālais SatNOGS SRC katalogā `upstream/satnogs-client` ir nemaināma atskaites kopija un netiek rediģēts.
- Jaunā realizācija izmanto Python 3.14 un 3.15, uv, C++23, oficiālo GNU Radio 4 SRC un jaunākās savietojamās bibliotēkas.
- Jaunais kods tiek veidots `packages`, `addons` un atsevišķos adapteru slāņos.
- Aparatūras atbalsts paliek neatkarīgos izvēles addonos.
- SatNOGS API uzvedība, novērojumu rezultāti un artefaktu formāti saglabā savietojamību.
- Nepieciešamas uzvedības izmaiņas drīkst ieviest tikai ar atsevišķu ADR un skaidru migrācijas aprakstu.

## Mērķis

Iegūt tehnoloģiski modernu, uzturamu un vairāku arhitektūru SatNOGS klientu, saglabājot pārbaudīto SatNOGS darbības modeli.
