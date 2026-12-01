import sys
p = f'{sys.argv[1]}/observer/observer.py'
s = open(p, encoding='utf-8').read()
old = "        self.rename_ogg_file()\n"
new = ("        try:\n"
       "            from satnogsclient.radio.sstv_soniks import decode as sstv_decode\n"
       "            sstv_decode(self.observation_id, grsat_norad(self.tle, self.norad_cat_id),\n"
       "                        self.observation_ogg_file)\n"
       "        except OSError as e:\n"
       "            LOGGER.warning('SSTV %s: %s', self.observation_id, e)\n")
if s.count(old) != 1:
    sys.exit('observer.py: rename_ogg_file() call not found exactly once')
open(p, 'w', encoding='utf-8').write(s.replace(old, old + new))
