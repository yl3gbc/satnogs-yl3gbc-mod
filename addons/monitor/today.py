import json, datetime as dt, functools as f, api
page = f.lru_cache(64)(lambda p: (lambda r: (json.load(r), api.link(r)))(api.fetch(p)))
def pages(p): d, n = page(p); return d + (pages(n) if n else [])
def count(o): return {'obs': len(o), 'sats': len({x['norad_cat_id'] for x in o}), 'packets': sum(len(x['demoddata']) for x in o)}
def read(i, now): return count(pages(f'observations/?ground_station={i}&start={now:%Y-%m-%d}T00:00:00Z&end={now:%Y-%m-%dT%H:%M:%SZ}'))
get = f.lru_cache(16)(lambda i, t: json.dumps(read(i, dt.datetime.fromtimestamp(t * 600, dt.timezone.utc))).encode())
