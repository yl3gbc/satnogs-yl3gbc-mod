# YL3GBC SatNOGS modernization — new station

First install and verify a working SatNOGS Client station and SDR reception.
Then add only the YL3GBC modernization components currently implemented.

Current components: `app/`, SatYAML additions, `satnogs-post`, image processing,
SSTV, METEOR, IQ processing, optional daily signal log and Layer 1 MONITOR.

Create the station configuration using the project example and enter the real
station ID, coordinates and SDR settings. Keep API tokens secret.
Configure the required Docker mounts and post-observation command.

Verify normal SatNOGS observations before testing the added modules.
Future modernization modules will be appended after implementation and testing.
