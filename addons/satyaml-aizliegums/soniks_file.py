def soniks_file(norad):
    from glob import glob
    for yml in sorted(glob(f'{SONIKS_DIR}/*.yml')):
        with open(yml, encoding='utf-8') as f:
            if any(x.startswith('norad:') and x[6:].strip() == str(norad) for x in f):
                return yml
