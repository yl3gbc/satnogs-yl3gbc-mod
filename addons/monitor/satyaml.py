import subprocess, json, functools as f
def count(c='satnogs-satnogs_client-1'): out = subprocess.run(['docker', 'exec', c, 'find', '/usr/local', '-path', '*/satellites/satyaml/*.yml'], capture_output=True, text=True, timeout=60).stdout; return len({p.split('/')[-1] for p in out.split('\n') if p}) or None
get = f.lru_cache(1)(lambda t: json.dumps(count()).encode())
