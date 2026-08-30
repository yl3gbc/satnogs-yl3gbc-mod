# ADR-0001: Oriģinālo SDRplay RSP iekārtu addons

Statuss: pieņemts.

## Lēmums

SDRplay atbalsts ir neatkarīgs izvēles addons, nevis SatNOGS-NG kodola obligāta daļa. Tas atbalsta tikai oriģinālās SDRplay RSP paaudzes, kuras atpazīst oficiālā SDRplay API un SoapySDRPlay3.

## Ierobežojumi

- SDR kloni un neoficiāli SDRplay draiveri netiek atbalstīti.
- Citas SDR saimes izmanto savus neatkarīgos addonus.
- SONIKS SDRplay API binārie faili netiek kopēti SatNOGS-NG repozitorijā.
- SoapySDR un SoapySDRPlay3 tiek būvēti no oficiālā SRC.
