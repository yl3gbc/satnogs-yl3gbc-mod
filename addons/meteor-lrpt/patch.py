import sys
pkg = sys.argv[1]
def patch(rel, old, new):
    p = f'{pkg}/{rel}'
    s = open(p, encoding='utf-8').read()
    if s.count(old) != 1:
        sys.exit(f'{rel}: anchor not found exactly once')
    open(p, 'w', encoding='utf-8').write(s.replace(old, old + new))
patch('radio/flowgraphs.py',
      "            'udp-dump-port': client_settings.UDP_DUMP_PORT,\n        }\n",
      "        if mode == 'LRPT' and not client_settings.ENABLE_IQ_DUMP:\n"
      "            self.parameters['enable-iq-dump'] = '1'\n"
      "            self.parameters['iq-file-path'] = '/var/lib/satnogs-client/lrpt.raw'\n")
patch('radio/grsat.py', "    def stop_gr_satellites(self):\n",
      "        if self.mode == 'LRPT':\n"
      "            from satnogsclient.radio.lrpt import OWN_DUMP, decode\n"
      "            own = not settings.ENABLE_IQ_DUMP\n"
      "            decode(self.obs_id, self.baud or 72000, self.sample_rate, settings.SATNOGS_OUTPUT_PATH,\n"
      "                   OWN_DUMP if own else settings.IQ_DUMP_FILENAME, own)\n")
