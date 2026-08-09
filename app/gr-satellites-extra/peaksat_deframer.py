#!/usr/bin/env python3

from gnuradio import blocks, digital, gr
import gnuradio.satnogs as satnogs

from satellites.grpdu import (
    pdu_to_tagged_stream,
    tagged_stream_to_pdu,
)
from satellites.grtypes import byte_t
from satellites.hier.ccsds_descrambler import ccsds_descrambler


class peaksat_deframer(gr.hier_block2):
    """
    PeakSat 192 baitu IEEE 802.15.4 deframeris
    ar CCSDS MSB descrambling.
    """

    def __init__(self, frame_size=None, options=None):
        gr.hier_block2.__init__(
            self,
            "peaksat_deframer",
            gr.io_signature(1, 1, gr.sizeof_float),
            gr.io_signature(0, 0, 0),
        )

        self.message_port_register_hier_out("out")

        self.decoder = (
            satnogs.ieee802_15_4_variant_decoder.make(
                [0x55] * 8,
                0,
                [0x1A, 0xCF, 0xFC, 0x1D],
                4,
                192,
            )
        )

        self.slicer = digital.binary_slicer_fb()

        self.frame_decoder = satnogs.frame_decoder(
            self.decoder,
            1,
        )

        self.pdu_to_stream = pdu_to_tagged_stream(
            byte_t,
            "packet_len",
        )

        self.unpack_bits = blocks.unpack_k_bits_bb(8)

        self.multiply_length = (
            blocks.tagged_stream_multiply_length(
                gr.sizeof_char,
                "packet_len",
                8.0,
            )
        )

        self.stream_to_pdu = tagged_stream_to_pdu(
            byte_t,
            "packet_len",
        )

        self.descrambler = ccsds_descrambler()

        self.connect(
            self,
            self.slicer,
            self.frame_decoder,
        )

        self.msg_connect(
            (self.frame_decoder, "out"),
            (self.pdu_to_stream, "pdus"),
        )

        self.connect(
            self.pdu_to_stream,
            self.unpack_bits,
            self.multiply_length,
            self.stream_to_pdu,
        )

        self.msg_connect(
            (self.stream_to_pdu, "pdus"),
            (self.descrambler, "in"),
        )

        self.msg_connect(
            (self.descrambler, "out"),
            (self, "out"),
        )
