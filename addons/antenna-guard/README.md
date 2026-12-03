# antenna-guard

Deletes future observations on your station that the antenna can never hear.
It checks every `SATNOGS_NETWORK_API_QUERY_INTERVAL` (default 60 s), so an observation
is removed shortly after it is scheduled. The time becomes free for another observation,
and the deleted one never turns "failed". It applies to every observation on the station,
your own included.

SatNOGS Network can not refuse such observations at scheduling time. The add-on deletes
them through the Network API with the client's `SATNOGS_API_TOKEN` (only the station
owner can do this, and only for observations that have not started yet).

## station.env

Edit station.env by hand. An option works only when all three of its values are set.
With no option set, the add-on does not start. Both options can be used together.
Do not put comments on the same line as a value.

### Fixed Yagi

```
FIXED_YAGI_AZIMUTH=180
FIXED_YAGI_ELEVATION=30
FIXED_YAGI_TOLERANCE=10
```

- `FIXED_YAGI_AZIMUTH`: direction of the antenna in degrees (0 north, 90 east, 180 south, 270 west).
- `FIXED_YAGI_ELEVATION`: elevation of the antenna above the horizon in degrees.
- `FIXED_YAGI_TOLERANCE`: allowed deviation in degrees, the same for azimuth and elevation.

An observation is deleted when the satellite never enters azimuth ± tolerance and
elevation ± tolerance during the whole pass.

### Blocked sector (house, trees or anything else in front of a GP antenna)

```
BLOCKED_AZIMUTH_FROM=120
BLOCKED_AZIMUTH_TO=200
BLOCKED_ELEVATION=25
```

- `BLOCKED_AZIMUTH_FROM`, `BLOCKED_AZIMUTH_TO`: the blocked sector in degrees, clockwise.
  It may cross north, for example from 330 to 30.
- `BLOCKED_ELEVATION`: everything below this elevation (degrees) in the sector is blocked.

An observation is deleted when the whole pass stays inside the blocked sector.

## Check

After `docker-compose up -d`:

```
sudo docker-compose logs | grep antenna-guard
```

The start line shows the station and the values in use. Every deletion is logged with the
observation id, satellite, reason and the HTTP code of the delete request.
