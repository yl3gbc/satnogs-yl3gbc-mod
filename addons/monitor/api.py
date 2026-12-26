import urllib.request as u, json, re, shutil, time, functools as f; fetch = lambda p: u.urlopen('https://network.satnogs.org/api/' + p, timeout=30)
def system(): m = {l.split(':')[0]: int(l.split()[1]) for l in open('/proc/meminfo')}; d = shutil.disk_usage('.'); return json.dumps({'ram': round(100 - 100 * m['MemAvailable'] / m['MemTotal'], 1), 'disk': round(100 * d.used / d.total, 1)}).encode()
def link(r): n = re.search(r'/api/([^>]+)>; rel="next"', r.headers.get('Link') or ''); return n and n[1]
def online(p='stations/?status=2'): r = fetch(p); n = link(r); return json.load(r) + (online(n) if n else [])
get = f.lru_cache(64)(lambda p, t: system() if p == '/api/system' else json.dumps(online()).encode() if p == '/api/stations' else fetch({'/api/station': 'stations/2729/', '/api/jobs': 'jobs/?ground_station=2729'}.get(p) or f'stations/{int(p.split("/")[-1])}/').read())
