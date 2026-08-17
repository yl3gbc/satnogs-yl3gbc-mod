# 2. SLĀNIS — PABEIGTS

Statuss: ALFA gatavs
Punkti: 11–21

## 11–19 TRACKER
- 11. Pilns AOS → MAX → LOS pārlidojums kartē.
- 12. Satelīta kustība kartē reāllaikā.
- 13. NOW / FULL PASS režīmi.
- 14. AOS / NOW / MAX / LOS laika līnija.
- 15. Pilna elevācijas līkne.
- 16. AZ / ELEV reāllaikā.
- 17. Pārlidojumu izvēle.
- 18. Pārlidojuma scrubber.
- 19. WATERFALL zem TRACKER: LIVE → WAITING → FINAL.

## 20. OBSERVATION CONTROL
- NEW SCHEDULE.
- FIND NEXT PASS.
- Aktuālais TLE no SatNOGS DB pēc NORAD.
- Stacijas min_horizon tiek ievērots.
- Automātiski AOS / MAX / LOS.
- Esošo observation konfliktu izlaišana.
- Transmitter, frekvences un payload priekšskatījums.
- ALFA · PREVIEW ONLY.
- SEND / EDIT / CANCEL ALFA versijā bloķēti.
- Backend reālu SEND bloķē ar ALFA PREVIEW ONLY.

## 21. ADMIN UN DROŠĪBA
- Lokāla ADMIN parole; plaintext netiek glabāts.
- PBKDF2 paroles hash failā ar 600 tiesībām.
- LOGIN / LOGOUT un HttpOnly SameSite=Strict sesijas cookie.
- ADMIN sesija: 8 stundas.
- 3 nepareizas paroles → 15 min ADMIN LOCKED.
- Interfeisā redzams atlikušais bloķēšanas laiks.
- Pareiza parole nodzēš kļūdu skaitītāju.
- Local daily log ON/OFF drīkst mainīt tikai ADMIN.
- WRITE ALFA versijā ir OFF.

## VALODAS
EN, LV, LT, ET, UK, PL, IT, ES, EL, RU

Visām 10 valodām:
- 138 tulkojumu atslēgas.
- TRŪKST = 0.
- EXTRA = 0.
- Lokālie SVG karogi.

## REZULTĀTS
2. SLĀNIS 11–21 ir pabeigts ALFA versijai.
Rokasgrāmata sagatavota LV/EN/RU formātā.
FAQ tiks veidots atsevišķi.
