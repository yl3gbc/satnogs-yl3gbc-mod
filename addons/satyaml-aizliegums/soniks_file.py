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
def add_source(base, extra):
    have = {combo(t) for t in base['transmitters'].values()}
    new = {f'{k} +': t for k, t in extra['transmitters'].items() if combo(t) not in have}
    for part in ('data', 'transports'):
        if new and part in extra:
            base[part] = {**extra[part], **(base.get(part) or {})}
    base['transmitters'].update(new)
AX_MODES = {'AX.100 Mode 5': 'AX100 ASM+Golay', 'AX.100 Mode 6': 'AX100 Reed Solomon', 'AX.25 G3RUH': 'AX.25 G3RUH'}
for kind in ('FSK', 'GFSK', 'GMSK', 'MSK'):
    for suffix, framing in AX_MODES.items():
        GENERIC_FRAMINGS[f'{kind} {suffix}'] = ('FSK', framing)
        GENERIC_DEVIATION_DIVISOR[f'{kind} {suffix}'] = GENERIC_DEVIATION_DIVISOR[kind]
def merged_yml(files, mode, baud):
    from yaml import safe_load
    base, obs = load_yml(files[0]), generic_satyaml(mode, baud)
    extras = [load_yml(y) for y in files[1:]] + ([safe_load(obs[1])] if obs else [])
    for extra in extras:
        add_source(base, extra)
    return base
def write_yml(grsat, base):
    from yaml import safe_dump
    grsat.satyaml_file = f'{settings.SATNOGS_APP_PATH}/grsat_{grsat.obs_id}.yml'
    with open(grsat.satyaml_file, 'w', encoding='utf-8') as f:
        safe_dump(base, f, sort_keys=False)
    return grsat.satyaml_file
def merged_satellite(grsat):
    files = [y for y in (soniks_file(grsat.norad_cat_id), soniks_file(grsat.norad_cat_id, SATYAML_DIR)) if y]
    if not files:
        return plain_satellite(grsat)
    base = merged_yml(files, grsat.mode, grsat.baud)
    label = f'NORAD {grsat.norad_cat_id}, {len(base["transmitters"])} transmitters, {files}'
    return (files[0] if base == load_yml(files[0]) else write_yml(grsat, base)), label
def safe_satellite(grsat):
    try:
        return merged_satellite(grsat)
    except Exception:
        LOGGER.exception('satyaml merge failed, using single description')
        return plain_satellite(grsat)
plain_satellite, GrSat._satellite = GrSat._satellite, safe_satellite
