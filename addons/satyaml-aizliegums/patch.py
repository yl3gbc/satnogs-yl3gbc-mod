import sys, satnogsclient.radio.grsat as g
s = open(g.__file__, encoding='utf-8').read()
a, b = 'return str(self.norad_cat_id)', 'self.norad_cat_id not in known_norads()'
assert s.count(a) == 1 and s.count(b) == 1
s = s.replace(a, 'return soniks_file(self.norad_cat_id) or str(self.norad_cat_id)')
s = s.replace(b, b + ' and not soniks_file(self.norad_cat_id)')
s += '\nSONIKS_DIR = ' + repr(sys.argv[1]) + '\n' + open(sys.argv[2], encoding='utf-8').read()
open(g.__file__, 'w', encoding='utf-8').write(s)
