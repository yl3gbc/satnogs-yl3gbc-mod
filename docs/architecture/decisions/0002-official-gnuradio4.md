# ADR-0002: Oficiālais GNU Radio 4 SRC

Statuss: pieņemts.

## Lēmums

Visos SatNOGS-NG komponentos, kuros nepieciešama GNU Radio funkcionalitāte, izmanto tikai oficiālo GNU Radio 4 superrepozitoriju `https://github.com/gnuradio/gnuradio4.git`.

## Noteikumi

- GNU Radio 3.x netiek izmantots jaunajā arhitektūrā.
- Agrākais `fair-acc/gnuradio4` prototipa repozitorijs netiek importēts.
- GNU Radio 4 un tā komponentes būvē tikai no oficiālā SRC.
- Būve notiek izolētā SatNOGS-NG toolchain prefiksā bez sistēmas pakotņu pārvaldniekiem.
- Radio addoni paliek neatkarīgi; SatNOGS-NG kodols darbojas arī bez GNU Radio.
- Oficiālais GR4 superrepozitorijs nosaka komponenšu versijas un būves secību.
