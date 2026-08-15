# YL3GBC SatNOGS modernization — existing station

This manual covers only the modernization components currently installed and tested.
Keep the working SatNOGS Client configuration and add the YL3GBC components to it.

Current components: `app/`, SatYAML additions, `satnogs-post`, image processing,
SSTV, METEOR, IQ processing, optional daily signal log and Layer 1 MONITOR.

Do not blindly replace the existing `station.env`. Preserve the station ID,
coordinates, SDR and gain settings. Add the required YL3GBC parameters.
`app/` must be available in the container as `/app`; the signal log uses
`/satnogs-logs`. Configure the post-observation command from the project example.

After installation verify normal SatNOGS observations first, then post-observation
processing, SatYAML, the optional daily log and MONITOR Layer 1.
Future modernization modules will be added to this manual when implemented.
