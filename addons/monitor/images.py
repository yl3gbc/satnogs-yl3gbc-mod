import json, os, re, time, api; F, FIRST = '../monitor-images.json', 'observations/?ground_station=2729'; dump = lambda: json.dumps(dict(D['img'])).encode()
D = json.load(open(F)) if os.path.exists(F) else {'img': {}}; D.update({} if D.get('v') == 2 else {'v': 2, 'next': FIRST}); title = lambda o: next(iter(json.loads(api.get(f"/api/sat/{o['norad_cat_id']}", 0))), {}).get('name') or o['tle0']
def step(p): r = api.fetch(p); D['img'].update({d['payload_demod']: [o['id'], title(o), o['start']] for o in json.load(r) for d in o['demoddata'] if re.search(r'\.(png|jpe?g)($|\?)', d['payload_demod'])}); D['next'] = api.link(r) if p == D['next'] else D['next']; json.dump(D, open(F, 'w'))
def run(i=0):
    while True:
        try: step(D['next'] if D['next'] and i % 10 else FIRST)
        except Exception as e: print(e); time.sleep(int(getattr(e, 'headers', {}).get('Retry-After', 0)))
        i += 1; time.sleep(120 if D['next'] else 600)
