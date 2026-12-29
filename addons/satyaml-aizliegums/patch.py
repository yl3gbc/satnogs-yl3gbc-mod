import re, sys, satnogsclient.radio.grsat as g
s = open(g.__file__, encoding='utf-8').read()
a, b = 'return str(self.norad_cat_id)', 'satellite, label = self._satellite()\n'
assert s.count(a) == 1 and s.count(b) == 1 and s.count('\nSATYAML_DIR = ') == 1
s = re.sub(r"(?m)^SATYAML_DIR = .*$", f"SATYAML_DIR = '{sys.argv[1]}'", s)
s = s.replace(a, 'return soniks_file(self.norad_cat_id)')
s = s.replace(b, b + "        if satellite is None:\n            LOGGER.info('No Soniks satyaml for observation %d', self.obs_id)\n            return\n")
open(g.__file__, 'w', encoding='utf-8').write(s + open(sys.argv[2], encoding='utf-8').read())
