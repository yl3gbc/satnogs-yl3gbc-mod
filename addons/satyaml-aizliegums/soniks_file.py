
def soniks_file(norad):
    for yml in sorted(glob(f'{SATYAML_DIR}/*.yml')):
        with open(yml, encoding='utf-8') as f:
            if any(x.startswith('norad:') and x[6:].strip() == str(norad) for x in f):
                return yml
