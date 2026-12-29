def soniks_file(norad, directory=None):
    from glob import glob
    for yml in sorted(glob(f'{directory or SONIKS_DIR}/*.yml')):
        with open(yml, encoding='utf-8') as f:
            if any(x.startswith('norad:') and x[6:].strip() == str(norad) for x in f):
                return yml
def load_yml(yml):
    from yaml import safe_load
    with open(yml, encoding='utf-8') as f:
        return safe_load(f)
def combo(t):
    return t.get('modulation'), float(t.get('baudrate') or 0), t.get('framing')
