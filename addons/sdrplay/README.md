# SDRplay RSP1A add-on

For the **original SDRplay RSP1A**. RSP1A clones do not need this add-on.

## What is in the image

- Official SDRplay API 3.15.2 for Linux (x86_64 and aarch64), from sdrplay.com
- SoapySDRPlay3 (`driver=sdrplay`)
- `sdrplay_apiService` starts inside the container before `satnogs-client`

Do not run a second `sdrplay_apiService` on the host. The container uses
`ipc: host`, so the two services would share the same memory and break each other.

## station.env

    SATNOGS_SOAPY_RX_DEVICE=driver=sdrplay
    SATNOGS_RX_SAMP_RATE=2e6
    SATNOGS_RX_BANDWIDTH=600e3
    SATNOGS_RF_GAIN=<your gain>
Notes:

- No serial number is needed in `SATNOGS_SOAPY_RX_DEVICE`.
- Do not use 10.66 MSps: the stream fails with `sdrplay_api_Fail` and the API
  service hangs until the container is restarted. 2e6 works.
- Device settings such as `biasT_ctrl` or `rfgain_sel` cannot be set through
  `SATNOGS_OTHER_SETTINGS`: the flowgraph applies it per channel and the driver rejects them.
- Bias-T is off by default.
- Gain is your choice; set it with `SATNOGS_RF_GAIN`.

## Check

    sudo docker compose logs satnogs_client | grep -i sdrplay

Expected:

    Starting add-on: sdrplay
    sdrplay_apiService running (pid ...)

If the service did not start, its log is `/tmp/sdrplay_apiService.log` inside the container.
