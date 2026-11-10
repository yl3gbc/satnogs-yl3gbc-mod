#
# Copyright 2026 SONIKS project
#
# SPDX-License-Identifier: GPL-3.0-or-later
#
"""gr-lora_sdr receive chain -> PDUs for zeromq_pub_msg_sink."""

import numpy
import pmt
from gnuradio import gr


class lora_frames(gr.sync_block):
    """The payload stream of gr-lora_sdr ``crc_verif`` as one PDU per frame.

    ``crc_verif`` writes each payload to its stream output with a
    ``frame_info`` tag on the first byte: a dict with ``pay_len``, ``crc``
    (CRC present) and, when there is a CRC, ``crc_valid``. Its ``msg`` port is
    no use here: it publishes every frame, bad CRC included, and without the
    verdict. A frame with a bad CRC is dropped; a frame of a transmitter that
    sends no CRC goes out as it is, there is nothing to check it against.
    """

    def __init__(self):
        gr.sync_block.__init__(self, name='lora_frames', in_sig=[numpy.uint8], out_sig=None)
        self.message_port_register_out(pmt.intern('out'))
        self._frame = None
        self._left = 0
        self._keep = False

    def work(self, input_items, output_items):
        data = input_items[0]
        first = self.nitems_read(0)
        tags = {tag.offset - first: tag.value
                for tag in self.get_tags_in_window(0, 0, len(data), pmt.intern('frame_info'))}
        start = 0
        for edge in sorted(tags) + [len(data)]:
            self._take(data[start:edge])
            if edge in tags:
                self._start(tags[edge])
            start = edge
        return len(data)

    def _start(self, info):
        def get(key):
            return pmt.to_python(pmt.dict_ref(info, pmt.intern(key), pmt.PMT_F))

        # A tag before the previous frame is complete drops that frame.
        self._frame = bytearray()
        self._left = int(get('pay_len'))
        self._keep = not get('crc') or bool(get('crc_valid'))

    def _take(self, chunk):
        if self._frame is None:
            return
        chunk = chunk[:self._left]
        self._frame += bytes(chunk)
        self._left -= len(chunk)
        if self._left:
            return
        if self._keep and self._frame:
            self.message_port_pub(pmt.intern('out'), pmt.cons(
                pmt.PMT_NIL, pmt.init_u8vector(len(self._frame), list(self._frame))))
        self._frame = None
