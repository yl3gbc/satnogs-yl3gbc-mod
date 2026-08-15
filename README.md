[English](#english) | [Latviešu](#latviesu) | [Русский](#russian)

<a id="english"></a>

# YL3GBC SatNOGS Client Modification

<!-- STATUS-EN-START -->
## Current project status
- Layer 1 — MONITOR: **COMPLETED**.
- Layer 2 — TRACKER: next development stage.
- Layer 3 — ARCHIVE / HISTORY: planned.
- 10 interface languages are supported.
- The daily signal log is an independent optional add-on; MONITOR works without it.
- Artifacts API is optional for BASIC operation and required only for functions using SatNOGS artifacts.

## Authors and credits
YL3GBC modification, integration, testing and documentation: **Arnis Armans — YL3GBC, Latvia**.
The project also uses or integrates SatNOGS Client/Network/DB, gr-satellites, SatDump, SONIKS, R2cloud, sats-receiver, Launches, KENSAT, sstv2satno and usb2ogg.
Original authorship and licences remain with the respective upstream projects. See `THIRD_PARTY_NOTICES.md`.
<!-- STATUS-EN-END -->



Private field-test modification maintained by **YL3GBC — Arnis Armans**.

This repository is an add-on layer for a Docker-based SatNOGS Client station. It does not replace SatNOGS Network, SatNOGS Client, gr-satellites, SatDump, Hamlib, or the projects used as satellite-definition sources. Their original licences, authorship, and project rules remain in force.

## What this modification adds

- Airspy-compatible SatNOGS flowgraphs with unsupported hardware PPM calls disabled.
- Post-observation SNR reporting with average, burst/P95, and peak/P99 values.
- One UTC signal log file per day with observation and SNR data.
- Optional IQ RAW recording on external storage and automatic cleanup after processing.
- Meteor M2-3/M2-4 post-processing through SatDump when SatDump is installed.
- SSTV, SSDV, and Geoscan image-processing integration.
- Image archiving on external storage for later access over SFTP.
- A merged SatYAML runtime assembled from several maintained sources.
- Automatic exclusion of satellites confirmed as re-entered or dead.
- Preservation of satellites that are alive but transmit only irregularly or currently have inactive transmitters.
- Daily source/status/runtime updates through a systemd timer.
- Reviewed SatYAML descriptions received from private contributors or non-public technical archives.

The tested YL3GBC station uses an Airspy receiver. Other SDR hardware requires its own device, sample-rate, gain, flowgraph, and PPM settings.

## Satellite-definition sources

The runtime builder uses local clones of these upstream repositories:

- [gr-satellites](https://github.com/daniestevez/gr-satellites.git), branch `main`
- [SONIKS SatYAML](https://gitlab.com/space-education-development/soniks/soniks-satyaml.git), branch `main`
- [sats-receiver](https://github.com/baskiton/sats-receiver.git), branch `main`
- [Launches](https://github.com/janvgils/Launches.git), branch `main`
- [KENSAT](https://github.com/kenchangh/kensat.git), branch `main`

The repository also contains reviewed/generated R2cloud definitions. Source priority, duplicate NORAD handling, and the exclusion list are implemented by `app/build-satyaml-runtime.py`.

### Additional reviewed SatYAML descriptions

The repository includes selected descriptions received from private contributors or non-public technical archives. The original private archives are not published. Before activation, every entry must be checked for satellite status, the correct NORAD ID, radio parameters, and decoder initialization.

Currently included: BRO-19, BUSANSAT, Connecta-T2.1, Connecta-T3.1, Connecta-T3.2, DRISHTI, ION-SCV-005, ION-SCV-009, ION-SCV-GALACTIC, ION-SCV-STELLAR, OrigamiSat-2, QUBE2, and UNKNOWN-1.

## Before starting

You need:

- a Linux host supported by your chosen SatNOGS Client image;
- Docker and Docker Compose;
- a registered SatNOGS station, station ID, Network API token, and Artifacts API token;
- an SDR supported by the selected flowgraphs;
- enough local storage, preferably a dedicated external disk for IQ recording;
- access to this private repository.

Never commit `station.env`. Only `station.env.example` belongs in Git.

## Installation A — new station

### 1. Establish a working base station

Install and verify a standard Docker-based SatNOGS station first. The base layout used by this project follows the Libre Space Community guide:

<https://community.libre.space/t/tutorial-how-to-install-satnogs-groundstation-for-newbie-pro-for-static-and-rotator/14200>

Confirm that Docker can see the SDR and that the station reaches SatNOGS Network before adding this modification.

### 2. Clone the private modification repository

```bash
cd ~
git clone https://github.com/yl3gbc/satnogs-yl3gbc-mod.git
cd satnogs-yl3gbc-mod
```

GitHub access is required because the repository is private.

### 3. Clone the dynamic SatYAML sources

```bash
git clone --depth 1 --branch main https://github.com/daniestevez/gr-satellites.git app/gr-satellites-source
git clone --depth 1 --branch main https://gitlab.com/space-education-development/soniks/soniks-satyaml.git app/soniks-satyaml-source
git clone --depth 1 --branch main https://github.com/baskiton/sats-receiver.git app/sats-receiver-source
git clone --depth 1 --branch main https://github.com/janvgils/Launches.git app/launches-satyaml-source
git clone --depth 1 --branch main https://github.com/kenchangh/kensat.git app/kensat-source
```

Geoscan image reconstruction additionally expects the SONIKS client scripts:

```bash
git clone --depth 1 --branch soniks https://gitlab.com/space-education-development/soniks/soniks-client-new.git app/soniks-client-new-source
```

### 4. Create the private station configuration

```bash
cp station.env.example station.env
nano station.env
```

Replace every `<YOUR_...>` placeholder. At minimum, verify:

- `SATNOGS_API_TOKEN`
- `SATNOGS_ARTIFACTS_API_TOKEN`
- `SATNOGS_STATION_ID`
- `SATNOGS_STATION_LAT`
- `SATNOGS_STATION_LON`
- `SATNOGS_STATION_ELEV`
- `SATNOGS_SOAPY_RX_DEVICE`
- antenna, sample rate, gain mode, and receiver-specific settings

For an Airspy, use the real device serial. Do not copy the YL3GBC serial or station credentials.

### 5. Prepare IQ and image storage

The supplied Compose configuration binds the host directory `/mnt/satnogs-iq` to `/satnogs-iq` in the container.

```bash
sudo mkdir -p /mnt/satnogs-iq
sudo chmod 1777 /mnt/satnogs-iq
```

For Meteor/SSTV/SSDV work, mount a dedicated ext4 disk at `/mnt/satnogs-iq`, add it to `/etc/fstab` by its own UUID, and verify it before starting Docker:

```bash
findmnt /mnt/satnogs-iq
df -hT /mnt/satnogs-iq
```

Do not copy another station's UUID. If no external disk is used, either disable IQ recording or carefully monitor the root filesystem. IQ files can be hundreds of megabytes per observation.

### 6. Build and check the SatYAML runtime

```bash
chmod 755 app/*.py app/*.sh app/satnogs-post
python3 app/check-satyaml-status.py --dry-run
./app/build-satyaml-runtime.py
```

`--dry-run` creates a report without changing the exclusion list. Use `--apply` only after reviewing the report. The safe apply logic permanently excludes only confirmed re-entered/dead satellites; alive satellites with inactive or irregular transmitters are retained.

Validate the result:

```bash
find app/satyaml-runtime -maxdepth 1 -type f -name '*.yml' | wc -l
awk 'NR > 1 && NF {print $1}' app/satyaml-runtime/MANIFEST.tsv | sort | uniq -d
```

The duplicate command should print nothing.

### 7. Install SatDump if Meteor processing is required

`app/meteor.sh` expects a working SatDump executable at `/app/satdump/satdump` inside the container. The host-side `app/satdump` directory therefore needs the locally built SatDump program and its required resources.

SatDump is not bundled in this repository. Build/install it according to the upstream SatDump project and verify the binary before enabling Meteor IQ processing. Without SatDump, set `ENABLE_IQ_DUMP=false` unless another installed decoder consumes the RAW files.

### 8. Validate and start Docker

```bash
sudo docker-compose config --quiet
sudo docker-compose up -d
sudo docker-compose ps
sudo docker-compose logs -f
```

Expected startup messages include a valid SatNOGS configuration and received observation jobs. Stop log following with `Ctrl+C`; this does not stop the containers.

### 9. Install the daily update timer

The repository contains portable templates under `systemd/`. Replace their placeholders with the real user, home directory, station directory, update time, and timezone; install the generated service and timer in `/etc/systemd/system`.

After installing them:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now gr-satellites-yaml-update.timer
systemctl list-timers gr-satellites-yaml-update.timer --no-pager
```

The YL3GBC station runs the update daily at 03:15 Europe/Riga. Other stations should select their own local time and timezone.

## Installation B — existing working station

Do not overwrite a working station blindly.

### 1. Wait for the current observation to finish

```bash
sudo docker-compose exec -T satnogs_client pgrep -af '^/usr/bin/python3 /usr/bin/satnogs_' || true
```

Proceed when no active observation flowgraph is shown.

### 2. Preserve the current configuration outside the active directory

Preserve at least:

- `station.env`
- `docker-compose.yml`
- any existing Compose override
- rotator configuration
- custom pre/post-observation scripts
- external-disk mount information

Never replace `station.env` with `station.env.example`. The example is only a field reference.

### 3. Clone this repository beside the live station

```bash
cd ..
git clone https://github.com/yl3gbc/satnogs-yl3gbc-mod.git satnogs-yl3gbc-mod-review
```

Compare before copying:

```bash
diff -u LIVE_STATION/docker-compose.yml satnogs-yl3gbc-mod-review/docker-compose.yml || true
diff -u LIVE_STATION/station.env satnogs-yl3gbc-mod-review/station.env.example || true
```

Replace `LIVE_STATION` with the real path. The second diff is for field review only; never publish its output because it can contain tokens.

### 4. Merge the modification

- Preserve station ID, tokens, coordinates, rotator, serial devices, ports, and SDR settings.
- Copy/merge the `app` additions.
- Use the Airspy override only for a compatible Airspy setup.
- Add the runtime SatYAML bind mount and required post-observation command.
- Add the external IQ mount only after its host path is available and writable.
- Do not copy YL3GBC-specific serial numbers, paths, UUIDs, or credentials.

Clone the five source repositories into the live station's `app` directory, build the runtime, and run the status checker as described in Installation A.

### 5. Validate before recreating the client

```bash
sudo docker-compose config --quiet
sudo docker-compose down
sudo docker-compose up -d
sudo docker-compose ps
sudo docker-compose logs -f
```

If validation fails, restore the preserved Compose and environment files before restarting the original station.

## Operations and checks

Container status:

```bash
sudo docker-compose ps
```

Recent logs:

```bash
sudo docker-compose logs --tail=200 satnogs_client
```

External storage:

```bash
findmnt /mnt/satnogs-iq
df -hT /mnt/satnogs-iq
```

Archived images are stored under `/mnt/satnogs-iq/images` on the host and can be accessed over SFTP when filesystem permissions allow it.

Manual source/runtime update:

```bash
./app/update-gr-satellites-yaml.sh
```

Do not interrupt observations to perform routine updates. Newly generated YAML files are intended for subsequent observations.

## Daily signal logs

After every observation, the station writes UTC time, observation ID, NORAD ID, satellite name, baud rate, signal, noise, and average/P95/P99 SNR values to `logs/signal-YYYY-MM-DD.txt`. A new file is created for each UTC day. The `logs/` directory is excluded from Git and its contents must not be published.

## IQ lifecycle

When IQ recording is enabled, SatNOGS writes observation-specific RAW files under `/satnogs-iq`. Meteor, SSTV, or SSDV processing must finish before cleanup. The post-observation sequence waits for the required processing and then removes observation RAW files to prevent storage exhaustion.

If the external disk is missing or not writable, IQ recording can fail with `Permission denied` or fill container `/tmp`. Always verify the mount and a container write test after reboot.

## Security and privacy

- Keep the GitHub repository private until third-party licensing and redistribution requirements have been reviewed.
- Never commit `station.env`, credentials, decoded private payloads, IQ recordings, audio, waterfalls, logs, or image archives.
- Review `git status` and scan for secrets before every push.
- Upstream projects retain their own copyright and licences.

## Attribution

YL3GBC modification, integration, field testing, and documentation:

**Arnis Armans — YL3GBC, Latvia**

This is an independently modified station configuration and is not an official SatNOGS release.

---

<a id="latviesu"></a>

# YL3GBC SatNOGS klienta modifikācija

<!-- STATUS-LV-START -->
## Pašreizējais projekta stāvoklis
- 1. slānis — MONITOR: **PABEIGTS**.
- 2. slānis — TRACKER: nākamais izstrādes posms.
- 3. slānis — ARHĪVS / VĒSTURE: plānots.
- Interfeiss atbalsta 10 valodas.
- Dienas signāla žurnāls ir neatkarīgs izvēles papildinājums; MONITOR darbojas arī bez tā.
- Artifacts API BASIC darbībai nav obligāts; tas vajadzīgs funkcijām, kas izmanto SatNOGS artifacts.

## Autori un izmantotie projekti
YL3GBC modifikācija, integrācija, testēšana un dokumentācija: **Arnis Armans — YL3GBC, Latvija**.
Projektā tiek izmantoti vai integrēti SatNOGS Client/Network/DB, gr-satellites, SatDump, SONIKS, R2cloud, sats-receiver, Launches, KENSAT, sstv2satno un usb2ogg.
Sākotnējā autorība un licences paliek attiecīgajiem projektiem. Pilns saraksts: `THIRD_PARTY_NOTICES.md`.
<!-- STATUS-LV-END -->



Privāta lauka izmēģinājumu modifikācija, kuru uztur **YL3GBC — Arnis Armans**.

Šis repozitorijs ir papildinājumu slānis Docker vidē strādājošai SatNOGS Client stacijai. Tas neaizstāj SatNOGS Network, SatNOGS Client, gr-satellites, SatDump, Hamlib vai projektus, kas izmantoti satelītu aprakstu iegūšanai. To sākotnējās licences, autorība un projektu noteikumi paliek spēkā.

## Ko pievieno šī modifikācija

- Ar Airspy saderīgus SatNOGS flowgraph failus, kuros atspējoti aparatūras neatbalstītie PPM izsaukumi.
- SNR aprēķinu pēc novērojuma ar vidējo, burst/P95 un peak/P99 vērtību.
- Vienu UTC signāla žurnāla failu katrai dienai ar novērojuma un SNR datiem.
- Izvēles IQ RAW ierakstīšanu ārējā datu nesējā un automātisku dzēšanu pēc apstrādes.
- Meteor M2-3/M2-4 pēcapstrādi ar SatDump, ja SatDump ir uzinstalēts.
- SSTV, SSDV un Geoscan attēlu apstrādes pieslēgumu.
- Attēlu arhivēšanu ārējā diskā un piekļuvi tiem ar SFTP.
- Apvienotu SatYAML runtime no vairākiem uzturētiem avotiem.
- Apstiprināti sadegušu vai mirušu satelītu automātisku izslēgšanu.
- Dzīvu, bet neregulāri raidošu vai pašlaik neaktīvu raidītāju satelītu saglabāšanu.
- Ikdienas avotu, statusu un runtime automātisku atjaunināšanu ar systemd taimeri.
- Pārbaudītus SatYAML aprakstus no privātiem iesniedzējiem vai nepubliskiem tehniskiem arhīviem.

YL3GBC stacijā pārbaudīts Airspy uztvērējs. Citam SDR jānorāda sava ierīce, paraugu ņemšanas ātrums, pastiprinājums, flowgraph un PPM iestatījumi.

## Satelītu aprakstu avoti

Runtime būvētājs izmanto šo repozitoriju lokālās kopijas:

- [gr-satellites](https://github.com/daniestevez/gr-satellites.git), zars `main`
- [SONIKS SatYAML](https://gitlab.com/space-education-development/soniks/soniks-satyaml.git), zars `main`
- [sats-receiver](https://github.com/baskiton/sats-receiver.git), zars `main`
- [Launches](https://github.com/janvgils/Launches.git), zars `main`
- [KENSAT](https://github.com/kenchangh/kensat.git), zars `main`

Repozitorijā ir arī pārbaudīti/ģenerēti R2cloud apraksti. Avotu prioritāti, dublēto NORAD izvēli un aizliegumu sarakstu apstrādā `app/build-satyaml-runtime.py`.

### Papildu pārbaudītie SatYAML apraksti

Repozitorijā ir atlasīti apraksti, kas saņemti no privātiem iesniedzējiem vai nepubliskiem tehniskiem arhīviem. Sākotnējie privātie arhīvi netiek publicēti. Pirms aktivizēšanas katram ierakstam jāpārbauda satelīta statuss, pareizais NORAD ID, radio parametri un dekodera inicializācija.

Pašlaik iekļauti: BRO-19, BUSANSAT, Connecta-T2.1, Connecta-T3.1, Connecta-T3.2, DRISHTI, ION-SCV-005, ION-SCV-009, ION-SCV-GALACTIC, ION-SCV-STELLAR, OrigamiSat-2, QUBE2 un UNKNOWN-1.

## Pirms darba sākšanas

Nepieciešams:

- Linux dators, kuru atbalsta izvēlētais SatNOGS Client konteiners;
- Docker un Docker Compose;
- SatNOGS reģistrēta stacija, stacijas ID, Network API tokens un Artifacts API tokens;
- izvēlēto flowgraph atbalstīts SDR;
- pietiekama diska vieta, vēlams atsevišķs ārējais disks IQ datiem;
- piekļuve šim privātajam repozitorijam.

`station.env` nedrīkst ievietot Git. Git repozitorijā drīkst būt tikai `station.env.example`.

## Instalācija A — pilnīgi jauna stacija

### 1. Izveido strādājošu pamata staciju

Vispirms uzliec un pārbaudi parastu Docker SatNOGS staciju. Šī projekta pamata izkārtojums balstās uz Libre Space Community pamācību:

<https://community.libre.space/t/tutorial-how-to-install-satnogs-groundstation-for-newbie-pro-for-static-and-rotator/14200>

Pirms modifikācijas pārliecinies, ka Docker redz SDR un stacija pieslēdzas SatNOGS Network.

### 2. Klonē privāto modifikācijas repozitoriju

```bash
cd ~
git clone https://github.com/yl3gbc/satnogs-yl3gbc-mod.git
cd satnogs-yl3gbc-mod
```

Tā kā repozitorijs ir privāts, nepieciešama GitHub piekļuve.

### 3. Klonē dinamiskos SatYAML avotus

```bash
git clone --depth 1 --branch main https://github.com/daniestevez/gr-satellites.git app/gr-satellites-source
git clone --depth 1 --branch main https://gitlab.com/space-education-development/soniks/soniks-satyaml.git app/soniks-satyaml-source
git clone --depth 1 --branch main https://github.com/baskiton/sats-receiver.git app/sats-receiver-source
git clone --depth 1 --branch main https://github.com/janvgils/Launches.git app/launches-satyaml-source
git clone --depth 1 --branch main https://github.com/kenchangh/kensat.git app/kensat-source
```

Geoscan attēlu salikšanai papildus nepieciešami SONIKS klienta skripti:

```bash
git clone --depth 1 --branch soniks https://gitlab.com/space-education-development/soniks/soniks-client-new.git app/soniks-client-new-source
```

### 4. Izveido privāto stacijas konfigurāciju

```bash
cp station.env.example station.env
nano station.env
```

Aizstāj visas `<YOUR_...>` vērtības. Obligāti pārbaudi:

- `SATNOGS_API_TOKEN`
- `SATNOGS_ARTIFACTS_API_TOKEN`
- `SATNOGS_STATION_ID`
- `SATNOGS_STATION_LAT`
- `SATNOGS_STATION_LON`
- `SATNOGS_STATION_ELEV`
- `SATNOGS_SOAPY_RX_DEVICE`
- antenu, sample rate, gain mode un uztvērējam atbilstošos iestatījumus

Airspy gadījumā norādi savas ierīces sērijas numuru. Nekopē YL3GBC sērijas numuru vai stacijas piekļuves datus.

### 5. Sagatavo IQ un attēlu disku

Dotais Compose piesaista resursdatora `/mnt/satnogs-iq` direktoriju konteinera `/satnogs-iq` direktorijai.

```bash
sudo mkdir -p /mnt/satnogs-iq
sudo chmod 1777 /mnt/satnogs-iq
```

Meteor/SSTV/SSDV darbam ieteicams `/mnt/satnogs-iq` piemontēt atsevišķu ext4 disku, ierakstīt tā paša UUID failā `/etc/fstab` un pirms Docker starta pārbaudīt:

```bash
findmnt /mnt/satnogs-iq
df -hT /mnt/satnogs-iq
```

Nekopē citas stacijas UUID. Ja ārējā diska nav, atspējo IQ ierakstīšanu vai rūpīgi kontrolē saknes failu sistēmu. Viena novērojuma IQ fails var aizņemt vairākus simtus megabaitu.

### 6. Uzbūvē un pārbaudi SatYAML runtime

```bash
chmod 755 app/*.py app/*.sh app/satnogs-post
python3 app/check-satyaml-status.py --dry-run
./app/build-satyaml-runtime.py
```

`--dry-run` izveido atskaiti, nemainot aizliegumu sarakstu. `--apply` izmanto tikai pēc atskaites pārbaudes. Drošā apply loģika pastāvīgi izslēdz tikai apstiprināti sadegušus/mirušus satelītus; dzīvi satelīti ar inactive vai neregulāriem raidītājiem tiek saglabāti.

Pārbaudi rezultātu:

```bash
find app/satyaml-runtime -maxdepth 1 -type f -name '*.yml' | wc -l
awk 'NR > 1 && NF {print $1}' app/satyaml-runtime/MANIFEST.tsv | sort | uniq -d
```

Dublēto NORAD komandai nekas nav jāizvada.

### 7. Ja vajadzīga Meteor apstrāde, uzliec SatDump

`app/meteor.sh` konteinerā sagaida SatDump izpildāmo failu `/app/satdump/satdump`. Tāpēc resursdatora `app/satdump` direktorijā jāatrodas lokāli uzbūvētai SatDump programmai un tai vajadzīgajiem resursiem.

SatDump šajā repozitorijā nav iekļauts. Uzbūvē/uzliec to pēc SatDump projekta instrukcijas un pirms Meteor IQ apstrādes pārbaudi izpildāmo failu. Ja SatDump nav uzlikts un RAW neizmanto cits dekoders, iestati `ENABLE_IQ_DUMP=false`.

### 8. Pārbaudi un palaid Docker

```bash
sudo docker-compose config --quiet
sudo docker-compose up -d
sudo docker-compose ps
sudo docker-compose logs -f
```

Pareiza starta žurnālā būs redzama derīga SatNOGS konfigurācija un saņemtie novērojumu darbi. `Ctrl+C` pārtrauc tikai žurnāla skatīšanos, nevis konteinerus.

### 9. Uzliec ikdienas atjaunināšanas taimeri

Repozitorija `systemd/` direktorijā ir pārnesamas veidnes. Aizstāj tajās lietotāju, mājas direktoriju, stacijas direktoriju, atjaunināšanas laiku un laika joslu, pēc tam izveidoto servisu un taimeri ievieto `/etc/systemd/system`.

Pēc failu uzlikšanas:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now gr-satellites-yaml-update.timer
systemctl list-timers gr-satellites-yaml-update.timer --no-pager
```

YL3GBC stacijā atjaunināšana notiek katru dienu plkst. 03:15 `Europe/Riga`. Citai stacijai jāizvēlas savs vietējais laiks un laika josla.

## Instalācija B — jau strādājoša stacija

Strādājošas stacijas failus nedrīkst pārrakstīt bez salīdzināšanas.

### 1. Sagaidi pašreizējā novērojuma beigas

```bash
sudo docker-compose exec -T satnogs_client pgrep -af '^/usr/bin/python3 /usr/bin/satnogs_' || true
```

Turpini, kad aktīvs novērojuma flowgraph vairs netiek parādīts.

### 2. Saglabā pašreizējo konfigurāciju ārpus aktīvās direktorijas

Saglabā vismaz:

- `station.env`
- `docker-compose.yml`
- esošo Compose override failu
- rotatora konfigurāciju
- pielāgotos pre/post-observation skriptus
- ārējā diska montēšanas informāciju

Nekad neaizstāj `station.env` ar `station.env.example`. Piemērs paredzēts tikai lauku salīdzināšanai.

### 3. Klonē repozitoriju blakus dzīvajai stacijai

```bash
cd ..
git clone https://github.com/yl3gbc/satnogs-yl3gbc-mod.git satnogs-yl3gbc-mod-review
```

Pirms kopēšanas salīdzini:

```bash
diff -u LIVE_STATION/docker-compose.yml satnogs-yl3gbc-mod-review/docker-compose.yml || true
diff -u LIVE_STATION/station.env satnogs-yl3gbc-mod-review/station.env.example || true
```

`LIVE_STATION` aizstāj ar īsto ceļu. Otrā komanda paredzēta tikai lokālai lauku pārbaudei; tās izvadi nedrīkst publicēt, jo tajā var būt tokeni.

### 4. Apvieno modifikāciju

- Saglabā savas stacijas ID, tokenus, koordinātas, rotatoru, seriālās ierīces, portus un SDR iestatījumus.
- Iekopē/apvieno `app` papildinājumus.
- Airspy override lieto tikai ar saderīgu Airspy konfigurāciju.
- Pievieno SatYAML runtime bind mount un vajadzīgo post-observation komandu.
- Ārējā IQ diska piesaisti pievieno tikai pēc tam, kad resursdatora ceļš ir piemontēts un rakstāms.
- Nekopē YL3GBC sērijas numurus, ceļus, UUID vai piekļuves datus.

Dzīvās stacijas `app` direktorijā noklonē piecus avotu repozitorijus, uzbūvē runtime un izpildi statusa pārbaudi, kā aprakstīts Instalācijā A.

### 5. Pārbaudi pirms klienta pārizveidošanas

```bash
sudo docker-compose config --quiet
sudo docker-compose down
sudo docker-compose up -d
sudo docker-compose ps
sudo docker-compose logs -f
```

Ja pārbaude neizdodas, pirms sākotnējās stacijas palaišanas atjauno saglabātos Compose un vides failus.

## Darbība un pārbaudes

Konteineru statuss:

```bash
sudo docker-compose ps
```

Jaunākie žurnāla ieraksti:

```bash
sudo docker-compose logs --tail=200 satnogs_client
```

Ārējais disks:

```bash
findmnt /mnt/satnogs-iq
df -hT /mnt/satnogs-iq
```

Arhivētie attēli atrodas resursdatora `/mnt/satnogs-iq/images` direktorijā. Ja failu sistēmas tiesības to atļauj, tiem var piekļūt ar SFTP.

Manuāla avotu un runtime atjaunināšana:

```bash
./app/update-gr-satellites-yaml.sh
```

Ikdienas atjaunināšanas dēļ nepārtrauc aktīvu novērojumu. Jaunie YAML paredzēti nākamajiem novērojumiem.

## Ikdienas signāla žurnāli

Pēc katra novērojuma stacija failā `logs/signal-YYYY-MM-DD.txt` ieraksta UTC laiku, novērojuma ID, NORAD ID, satelīta nosaukumu, pārraides ātrumu, signālu, troksni un vidējo/P95/P99 SNR. Katrai UTC dienai tiek izveidots jauns fails. Direktorija `logs/` ir izslēgta no Git, un tās saturs nav publicējams.

## IQ failu dzīves cikls

Kad IQ ierakstīšana ir ieslēgta, SatNOGS katram novērojumam ieraksta RAW failu `/satnogs-iq`. Meteor, SSTV vai SSDV apstrādei jāpabeidzas pirms tīrīšanas. Post-observation secība sagaida vajadzīgās apstrādes beigas un tikai pēc tam dzēš novērojuma RAW failus, lai disks netiktu pārpildīts.

Ja ārējais disks nav piemontēts vai nav rakstāms, IQ ierakstīšana var beigties ar `Permission denied` vai piepildīt konteinera `/tmp`. Pēc katras pārstartēšanas pārbaudi montējumu un rakstīšanu no konteinera.

## Drošība un privātums

- GitHub repozitoriju saglabā privātu, kamēr nav pārbaudītas visu trešo pušu licenču un izplatīšanas prasības.
- Neievieto Git `station.env`, tokenus, privātus dekodētos datus, IQ ierakstus, audio, waterfall failus, žurnālus vai attēlu arhīvus.
- Pirms katras publicēšanas pārbaudi `git status` un meklē iespējamos slepenos datus.
- Sākotnējo projektu autorība un licences paliek to īpašniekiem.

## Autorība

YL3GBC modifikācija, integrācija, lauka izmēģinājumi un dokumentācija:

**Arnis Armans — YL3GBC, Latvija**

Šī ir neatkarīgi modificēta stacijas konfigurācija, nevis oficiāls SatNOGS laidiens.

---

<a id="russian"></a>

# Модификация клиента SatNOGS от YL3GBC

<!-- STATUS-RU-START -->
## Текущее состояние проекта
- Слой 1 — MONITOR: **ЗАВЕРШЁН**.
- Слой 2 — TRACKER: следующий этап разработки.
- Слой 3 — АРХИВ / ИСТОРИЯ: запланирован.
- Интерфейс поддерживает 10 языков.
- Дневной журнал сигналов — независимое необязательное дополнение; MONITOR работает и без него.
- Artifacts API не обязателен для BASIC-режима и нужен для функций, использующих SatNOGS artifacts.

## Авторы и использованные проекты
Модификация YL3GBC, интеграция, тестирование и документация: **Arnis Armans — YL3GBC, Latvia**.
Используются или интегрируются SatNOGS Client/Network/DB, gr-satellites, SatDump, SONIKS, R2cloud, sats-receiver, Launches, KENSAT, sstv2satno и usb2ogg.
Авторские права и лицензии исходных проектов сохраняются. Полный список: `THIRD_PARTY_NOTICES.md`.
<!-- STATUS-RU-END -->

Частная экспериментальная модификация, которую поддерживает **YL3GBC — Арнис Арманс**.

Этот репозиторий является дополнительным слоем для станции SatNOGS Client, работающей в Docker. Он не заменяет SatNOGS Network, SatNOGS Client, gr-satellites, SatDump, Hamlib или проекты, используемые как источники описаний спутников. Их исходные лицензии, авторство и правила проектов остаются в силе.

## Что добавляет эта модификация

- Совместимые с Airspy flowgraph-файлы SatNOGS с отключёнными неподдерживаемыми аппаратными вызовами PPM.
- Отчёт SNR после наблюдения со средним значением, burst/P95 и peak/P99.
- Один UTC-файл журнала сигналов в день с данными наблюдения и SNR.
- Необязательную запись IQ RAW на внешний накопитель и автоматическое удаление после обработки.
- Последующую обработку Meteor M2-3/M2-4 через SatDump, если SatDump установлен.
- Интеграцию обработки изображений SSTV, SSDV и Geoscan.
- Архивирование изображений на внешнем накопителе с последующим доступом по SFTP.
- Объединённую рабочую базу SatYAML, собранную из нескольких поддерживаемых источников.
- Автоматическое исключение спутников, для которых подтверждён сход с орбиты или прекращение существования.
- Сохранение спутников, которые остаются на орбите, но передают нерегулярно либо временно имеют неактивные передатчики.
- Ежедневное обновление источников, статусов и рабочей базы через таймер systemd.
- Проверенные описания SatYAML от частных участников или из непубличных технических архивов.

Испытанная станция YL3GBC использует приёмник Airspy. Для другого SDR-оборудования требуются собственные настройки устройства, частоты дискретизации, усиления, flowgraph и PPM.

## Источники описаний спутников

Сборщик рабочей базы использует локальные клоны следующих внешних репозиториев:

- [gr-satellites](https://github.com/daniestevez/gr-satellites.git), ветка `main`
- [SONIKS SatYAML](https://gitlab.com/space-education-development/soniks/soniks-satyaml.git), ветка `main`
- [sats-receiver](https://github.com/baskiton/sats-receiver.git), ветка `main`
- [Launches](https://github.com/janvgils/Launches.git), ветка `main`
- [KENSAT](https://github.com/kenchangh/kensat.git), ветка `main`

Репозиторий также содержит проверенные и сгенерированные описания R2cloud. Приоритет источников, обработка дублирующихся NORAD и список исключений реализованы в `app/build-satyaml-runtime.py`.

### Дополнительные проверенные описания SatYAML

В репозиторий включены отдельные описания, полученные от частных участников или из непубличных технических архивов. Исходные частные архивы не публикуются. Перед активацией каждой записи необходимо проверить состояние спутника, правильный NORAD ID, радиопараметры и запуск декодера.

Сейчас включены: BRO-19, BUSANSAT, Connecta-T2.1, Connecta-T3.1, Connecta-T3.2, DRISHTI, ION-SCV-005, ION-SCV-009, ION-SCV-GALACTIC, ION-SCV-STELLAR, OrigamiSat-2, QUBE2 и UNKNOWN-1.

## Перед началом работы

Потребуются:

- компьютер с Linux, поддерживаемый выбранным образом SatNOGS Client;
- Docker и Docker Compose;
- зарегистрированная станция SatNOGS, идентификатор станции, токен Network API и токен Artifacts API;
- SDR-приёмник, поддерживаемый выбранными flowgraph-файлами;
- достаточный объём локального хранилища, желательно отдельный внешний диск для IQ-записей;
- доступ к этому частному репозиторию.

Никогда не добавляйте `station.env` в Git. В Git должен находиться только `station.env.example`.

## Установка A — новая станция

### 1. Подготовьте работающую базовую станцию

Сначала установите и проверьте стандартную станцию SatNOGS на базе Docker. Базовая структура этого проекта соответствует руководству Libre Space Community:

<https://community.libre.space/t/tutorial-how-to-install-satnogs-groundstation-for-newbie-pro-for-static-and-rotator/14200>

Перед добавлением модификации убедитесь, что Docker видит SDR-приёмник, а станция подключается к SatNOGS Network.

### 2. Клонируйте частный репозиторий модификации

```bash
cd ~
git clone https://github.com/yl3gbc/satnogs-yl3gbc-mod.git
cd satnogs-yl3gbc-mod
```

Поскольку репозиторий частный, требуется доступ к нему на GitHub.

### 3. Клонируйте динамические источники SatYAML

```bash
git clone --depth 1 --branch main https://github.com/daniestevez/gr-satellites.git app/gr-satellites-source
git clone --depth 1 --branch main https://gitlab.com/space-education-development/soniks/soniks-satyaml.git app/soniks-satyaml-source
git clone --depth 1 --branch main https://github.com/baskiton/sats-receiver.git app/sats-receiver-source
git clone --depth 1 --branch main https://github.com/janvgils/Launches.git app/launches-satyaml-source
git clone --depth 1 --branch main https://github.com/kenchangh/kensat.git app/kensat-source
```

Для восстановления изображений Geoscan дополнительно требуются скрипты клиента SONIKS:

```bash
git clone --depth 1 --branch soniks https://gitlab.com/space-education-development/soniks/soniks-client-new.git app/soniks-client-new-source
```

### 4. Создайте частную конфигурацию станции

```bash
cp station.env.example station.env
nano station.env
```

Замените все заполнители `<YOUR_...>`. Как минимум проверьте:

- `SATNOGS_API_TOKEN`
- `SATNOGS_ARTIFACTS_API_TOKEN`
- `SATNOGS_STATION_ID`
- `SATNOGS_STATION_LAT`
- `SATNOGS_STATION_LON`
- `SATNOGS_STATION_ELEV`
- `SATNOGS_SOAPY_RX_DEVICE`
- параметры антенны, частоты дискретизации, режима усиления и конкретного приёмника

Для Airspy укажите настоящий серийный номер устройства. Не копируйте серийный номер или учётные данные станции YL3GBC.

### 5. Подготовьте хранилище IQ и изображений

Предоставленная конфигурация Compose подключает каталог хоста `/mnt/satnogs-iq` к каталогу `/satnogs-iq` внутри контейнера.

```bash
sudo mkdir -p /mnt/satnogs-iq
sudo chmod 1777 /mnt/satnogs-iq
```

Для работы с Meteor/SSTV/SSDV рекомендуется смонтировать отдельный диск ext4 в `/mnt/satnogs-iq`, добавить его собственный UUID в `/etc/fstab` и проверить диск до запуска Docker:

```bash
findmnt /mnt/satnogs-iq
df -hT /mnt/satnogs-iq
```

Не копируйте UUID другой станции. Если внешний диск не используется, отключите IQ-запись либо внимательно контролируйте заполнение корневой файловой системы. IQ-файлы одного наблюдения могут занимать сотни мегабайт.

### 6. Соберите и проверьте рабочую базу SatYAML

```bash
chmod 755 app/*.py app/*.sh app/satnogs-post
python3 app/check-satyaml-status.py --dry-run
./app/build-satyaml-runtime.py
```

Режим `--dry-run` создаёт отчёт, не изменяя список исключений. Используйте `--apply` только после проверки отчёта. Безопасная логика применения навсегда исключает только подтверждённо сошедшие с орбиты или прекратившие существование спутники; спутники с неактивными или нерегулярными передатчиками сохраняются.

Проверьте результат:

```bash
find app/satyaml-runtime -maxdepth 1 -type f -name '*.yml' | wc -l
awk 'NR > 1 && NF {print $1}' app/satyaml-runtime/MANIFEST.tsv | sort | uniq -d
```

Команда поиска дубликатов не должна вывести ничего.

### 7. Установите SatDump, если требуется обработка Meteor

`app/meteor.sh` ожидает работающий исполняемый файл SatDump по пути `/app/satdump/satdump` внутри контейнера. Поэтому каталог хоста `app/satdump` должен содержать локально собранную программу SatDump и необходимые ей ресурсы.

SatDump не входит в этот репозиторий. Соберите или установите его согласно инструкциям исходного проекта SatDump и проверьте исполняемый файл перед включением обработки IQ для Meteor. Если SatDump отсутствует, установите `ENABLE_IQ_DUMP=false`, если RAW-файлы не использует другой установленный декодер.

### 8. Проверьте и запустите Docker

```bash
sudo docker-compose config --quiet
sudo docker-compose up -d
sudo docker-compose ps
sudo docker-compose logs -f
```

При правильном запуске должны появиться сообщения о действительной конфигурации SatNOGS и полученных заданиях наблюдений. Для выхода из просмотра журнала нажмите `Ctrl+C`; контейнеры при этом не останавливаются.

### 9. Установите таймер ежедневного обновления

Репозиторий содержит переносимые шаблоны в каталоге `systemd/`. Замените заполнители настоящими именем пользователя, домашним каталогом, каталогом станции, временем обновления и часовым поясом, затем установите созданные service- и timer-файлы в `/etc/systemd/system`.

После установки выполните:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now gr-satellites-yaml-update.timer
systemctl list-timers gr-satellites-yaml-update.timer --no-pager
```

На станции YL3GBC обновление выполняется ежедневно в 03:15 по часовому поясу Europe/Riga. Для другой станции следует выбрать собственное местное время и часовой пояс.

## Установка B — уже работающая станция

Не перезаписывайте работающую станцию без проверки.

### 1. Дождитесь завершения текущего наблюдения

```bash
sudo docker-compose exec -T satnogs_client pgrep -af '^/usr/bin/python3 /usr/bin/satnogs_' || true
```

Продолжайте, когда активный flowgraph наблюдения больше не отображается.

### 2. Сохраните текущую конфигурацию вне активного каталога

Сохраните как минимум:

- `station.env`
- `docker-compose.yml`
- существующий Compose override, если он используется
- конфигурацию ротатора
- пользовательские скрипты до и после наблюдения
- информацию о подключении внешнего диска

Никогда не заменяйте `station.env` файлом `station.env.example`. Пример используется только как перечень полей.

### 3. Клонируйте этот репозиторий рядом с рабочей станцией

```bash
cd ..
git clone https://github.com/yl3gbc/satnogs-yl3gbc-mod.git satnogs-yl3gbc-mod-review
```

До копирования сравните файлы:

```bash
diff -u LIVE_STATION/docker-compose.yml satnogs-yl3gbc-mod-review/docker-compose.yml || true
diff -u LIVE_STATION/station.env satnogs-yl3gbc-mod-review/station.env.example || true
```

Замените `LIVE_STATION` настоящим путём. Вторая команда предназначена только для проверки полей; никогда не публикуйте её вывод, поскольку в нём могут находиться токены.

### 4. Объедините модификацию с рабочей станцией

- Сохраните идентификатор станции, токены, координаты, ротатор, последовательные устройства, порты и параметры SDR.
- Скопируйте или объедините дополнения из каталога `app`.
- Используйте Airspy override только с совместимой конфигурацией Airspy.
- Добавьте bind mount рабочей базы SatYAML и требуемую команду после наблюдения.
- Подключайте внешний IQ-диск только после того, как его путь на хосте создан и доступен для записи.
- Не копируйте серийные номера, пути, UUID или учётные данные YL3GBC.

Клонируйте пять репозиториев-источников в каталог `app` рабочей станции, соберите рабочую базу и запустите проверку статусов, как описано в разделе «Установка A».

### 5. Выполните проверку до пересоздания клиента

```bash
sudo docker-compose config --quiet
sudo docker-compose down
sudo docker-compose up -d
sudo docker-compose ps
sudo docker-compose logs -f
```

Если проверка завершилась ошибкой, восстановите сохранённые файлы Compose и окружения перед повторным запуском исходной станции.

## Эксплуатация и проверки

Состояние контейнеров:

```bash
sudo docker-compose ps
```

Последние записи журнала:

```bash
sudo docker-compose logs --tail=200 satnogs_client
```

Внешнее хранилище:

```bash
findmnt /mnt/satnogs-iq
df -hT /mnt/satnogs-iq
```

Архивированные изображения находятся в каталоге хоста `/mnt/satnogs-iq/images`. Если права файловой системы разрешают доступ, их можно получить по SFTP.

Ручное обновление источников и рабочей базы:

```bash
./app/update-gr-satellites-yaml.sh
```

Не прерывайте активные наблюдения ради обычного обновления. Новые YAML-файлы предназначены для последующих наблюдений.

## Ежедневные журналы сигналов

После каждого наблюдения станция записывает в `logs/signal-YYYY-MM-DD.txt` время UTC, ID наблюдения, NORAD ID, название спутника, скорость передачи, уровень сигнала, шум и средние/P95/P99 значения SNR. Для каждого дня UTC создаётся новый файл. Каталог `logs/` исключён из Git, и его содержимое нельзя публиковать.

## Жизненный цикл IQ-файлов

Когда IQ-запись включена, SatNOGS создаёт отдельные RAW-файлы наблюдений в `/satnogs-iq`. Обработка Meteor, SSTV или SSDV должна завершиться до очистки. Последовательность действий после наблюдения ожидает завершения необходимой обработки и только затем удаляет RAW-файлы наблюдения, чтобы не переполнить накопитель.

Если внешний диск отсутствует или недоступен для записи, IQ-запись может завершиться ошибкой `Permission denied` либо заполнить каталог `/tmp` контейнера. После каждой перезагрузки проверяйте подключение диска и возможность записи из контейнера.

## Безопасность и конфиденциальность

- Сохраняйте репозиторий GitHub частным, пока не будут проверены требования лицензий и распространения всех сторонних компонентов.
- Никогда не добавляйте в Git файл `station.env`, учётные данные, частные декодированные данные, IQ-записи, аудио, waterfall-файлы, журналы или архивы изображений.
- Перед каждой отправкой проверяйте `git status` и выполняйте поиск возможных секретных данных.
- Авторские права и лицензии исходных проектов остаются у их владельцев.

## Авторство

Модификация YL3GBC, интеграция, полевые испытания и документация:

**Арнис Арманс — YL3GBC, Латвия**

Это независимо модифицированная конфигурация станции, а не официальный выпуск SatNOGS.
