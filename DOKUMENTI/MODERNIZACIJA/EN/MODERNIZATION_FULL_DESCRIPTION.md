# YL3GBC SatNOGS modernization — full description

## Purpose
Extend a working SatNOGS station without replacing SatNOGS Client or Network.

## Main components
- SatYAML and satellite description additions;
- post-observation processing;
- independent daily signal log;
- YL3GBC SatNOGS MONITOR;
- satellite image and additional data processing;
- WATERFALL / ARTIFACTS integration;
- future TRACKER and ARCHIVE / HISTORY.

The daily log is optional and stores SIGNAL, NOISE, SNR and PACKETS
linked by Observation ID.

MONITOR has three layers: MONITOR, TRACKER and ARCHIVE / HISTORY.
Layer 1 MONITOR is completed. The next development task is point 11:
the full AOS → MAX → LOS TRACKER pass map.

Artifacts API is not required for BASIC operation.
The modernization is intended to be usable by stations other than 2729.

The original ALPHA plan preserves the initial project intent.
The numbered current plan defines the present development sequence.
Both plans must be used together.
