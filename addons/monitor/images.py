import json, os, re, time, api; F, FIRST = '../monitor-images.json', 'observations/?ground_station=2729'
D = json.load(open(F)) if os.path.exists(F) else {'next': FIRST, 'img': {}}
def dump(): return json.dumps(dict(D['img'])).encode()
def step(p): r = api.fetch(p); D['img'].update({d['payload_demod']: [o['id'], o['tle0'], o['start']] for o in json.load(r) for d in o['demoddata'] if re.search(r'\.(png|jpe?g)($|\?)', d['payload_demod'])}); D['next'] = api.link(r) if p == D['next'] else D['next']; json.dump(D, open(F, 'w'))
def run(i=0):
    while True:
        try: step(D['next'] if D['next'] and i % 10 else FIRST)
        except Exception as e: print(e); time.sleep(int(getattr(e, 'headers', {}).get('Retry-After', 0)))
        i += 1; time.sleep(120 if D['next'] else 600)
def run(i=0):
    while True:
        try: step(D['next'] if D['next'] and i % 10 else FIRST)
        except Exception as e: print(e); time.sleep(int(getattr(e, 'headers', {}).get('Retry-After', 0)))
        i += 1; time.sleep(120 if D['next'] else 600)
