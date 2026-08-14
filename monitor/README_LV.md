# YL3GBC SatNOGS Monitor

Vienots, tikai lasāms SatNOGS stacijas tīmekļa monitors.

## Pašreizējais darba solis

- **MONITOR** slānis ir pilnais V1 izkārtojuma pamats.
- **TRACKER** un **ARCHIVE** navigācijas vietas jau ir sagatavotas nākamajiem soļiem.
- Monitors **nelasa** lokālo `logs/signal-YYYY-MM-DD.txt` dienas signāla žurnālu.
- Lokālais dienas signāla žurnāls var turpināt darboties kā neatkarīgs papildinājums; monitors no tā nav atkarīgs.
- Stacijas un novērojumu saraksti tiek lasīti no publiskā SatNOGS Network pēc ievadītā Station ID.
- Signal/SNR/decoded-packets kartītes ir saglabātas V1 izkārtojumā, bet to jaunais SatNOGS artifacts datu avots tiks pieslēgts nākamajā solī.

## Slāņi

```text
MONITOR | TRACKER | ARCHIVE
```

Pašlaik MONITOR ir pilnais darba slānis. TRACKER un ARCHIVE ir sagatavotas vietas turpmākai integrācijai vienā un tajā pašā `monitor/` kodā.

## Palaišana

Monitora darba mape:

```text
/home/yl3gbc1/station2729/monitor
```

Noklusējuma ports ir `8080`.

```bash
cd /home/yl3gbc1/station2729 || exit 1
python3 monitor/monitor.py
```

Pārlūkā:

```text
http://<STACIJAS_IP>:8080
```

## Vides mainīgie

```text
SATNOGS_MONITOR_STATION_ROOT
SATNOGS_MONITOR_MANIFEST
SATNOGS_MONITOR_IMAGE_DIR
SATNOGS_MONITOR_STATION_ID
SATNOGS_MONITOR_HOST
SATNOGS_MONITOR_PORT
```

`SATNOGS_MONITOR_LOG_DIR` vairs netiek izmantots.

## Drošības robežas

Monitors neizmanto SDR/USB ierīces, nevada Docker, nemaina SatNOGS konfigurāciju un neprasa API tokenu.

---
YL3GBC — Arnis Armans, Latvija.

## ALFA pašreizējais stāvoklis

Pabeigti izstrādes punkti 1–5.

Monitors atbalsta saglabātas/pagaidu stacijas, maināmu
noklusējuma staciju, aktīvo pārlidojumu, SGP4 pozīciju,
AOS/LOS atskaiti, stacijas laika zonu un 10 valodas.

Noklusējuma valoda jaunam lietotājam ir angļu (EN).

Publiska testa versija:
https://api.ylff.id.lv/monitors/

Publiskā VPS instance nav savienota ar lokālo YL3GBC
SatNOGS staciju.

Nākamais ALFA darbs: 6. punkta grafiki.
