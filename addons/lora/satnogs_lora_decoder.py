#! /usr/bin/python3
# -*- coding: utf-8 -*-

#
# SPDX-License-Identifier: GPL-3.0
#
# GNU Radio Python Flow Graph
# Title: satnogs_lora_decoder
# Author: Manolis Surligas (surligas@gmail.com)
# Description: LoRa decoder - gr-lora_sdr receive chain, CRC-checked frames (gr-soniks lora_frames), waterfall, IQ, UDP, FM audio
# GNU Radio version: 3.10.5.1

from gnuradio import analog
import math
from gnuradio import blocks
from gnuradio import filter
from gnuradio.filter import firdes
from gnuradio import gr
from gnuradio.fft import window
import sys
import signal
from argparse import ArgumentParser
from gnuradio.eng_arg import eng_float, intx
from gnuradio import eng_notation
from gnuradio import soapy
from gnuradio import zeromq
from gnuradio.filter import pfb
import Hamlib
import gnuradio.lora_sdr as lora_sdr
import gnuradio.satnogs as satnogs


def snipfcn_snippet_0_0(self):
    self.variable_rigctl.set_param("rig_pathname", str(self.rigctl_host)+ ":"+str(self.rigctl_port) )

def snipfcn_snippet_sdr_health(self):
    import threading, time
    def report():
        try:
            read = self.soapy_source_0.read_sensor
            while True:
                time.sleep(1)
                print('sdr_health dropped=%d overflow=%d adc_peak=%s adc_clip_share=%s' % (
                    int(read('dropped_samples')), int(read('overflow_samples')),
                    float(read('adc_peak')), float(read('adc_clip_share'))), flush=True)
        except Exception:
            pass
    threading.Thread(target=report, daemon=True).start()


def snippets_main_after_init(tb):
    snipfcn_snippet_0_0(tb)
    snipfcn_snippet_sdr_health(tb)


class satnogs_lora_decoder(gr.top_block):

    def __init__(self, antenna="", bb_freq=0.0, bw=0.0, dc_removal=0, decoded_data_file_path="/tmp/.satnogs/data/data", dev_args="", enable_iq_dump=0, file_path="test.wav", gain=0.0, gain_mode="Overall", iq_file_path="/tmp/iq.dat", lo_offset=100e3, other_settings="", ppm=0, rigctl_host="127.0.0.1", rigctl_port=4532, rx_freq=100e6, samp_rate_rx=0.0, soapy_rx_device="driver=invalid", stream_args="", tune_args="", udp_dump_host="127.0.0.1", udp_dump_port=57356, waterfall_file_path="/tmp/waterfall.dat", zmq_base_port=16887, out_samp_rate=1e6, lora_sf=10, lora_bw=250000, lora_cr=1, lora_sync_word=18, lora_has_crc=1, lora_preamble_len=8, lora_ldro=2, lora_impl_head=0, lora_pay_len=255):
        gr.top_block.__init__(self, "satnogs_lora_decoder", catch_exceptions=True)

        ##################################################
        # Parameters
        ##################################################
        self.antenna = antenna
        self.bb_freq = bb_freq
        self.bw = bw
        self.dc_removal = dc_removal
        self.decoded_data_file_path = decoded_data_file_path
        self.dev_args = dev_args
        self.enable_iq_dump = enable_iq_dump
        self.file_path = file_path
        self.gain = gain
        self.gain_mode = gain_mode
        self.iq_file_path = iq_file_path
        self.lo_offset = lo_offset
        self.other_settings = other_settings
        self.ppm = ppm
        self.rigctl_host = rigctl_host
        self.rigctl_port = rigctl_port
        self.rx_freq = rx_freq
        self.samp_rate_rx = samp_rate_rx
        self.soapy_rx_device = soapy_rx_device
        self.stream_args = stream_args
        self.tune_args = tune_args
        self.udp_dump_host = udp_dump_host
        self.udp_dump_port = udp_dump_port
        self.waterfall_file_path = waterfall_file_path
        self.zmq_base_port = zmq_base_port
        self.out_samp_rate = out_samp_rate
        self.lora_sf = lora_sf
        self.lora_bw = lora_bw
        self.lora_cr = lora_cr
        self.lora_sync_word = lora_sync_word
        self.lora_has_crc = lora_has_crc
        self.lora_preamble_len = lora_preamble_len
        self.lora_ldro = lora_ldro
        self.lora_impl_head = lora_impl_head
        self.lora_pay_len = lora_pay_len

        ##################################################
        # Variables
        ##################################################
        self.variable_rigctl = variable_rigctl = satnogs.rigctl_doppler_correction.make(rx_freq, Hamlib.RIG_MODEL_NETRIGCTL)
        self.audio_samp_rate = audio_samp_rate = 48000
        self.audio_decim = audio_decim = max(1, int(out_samp_rate // 50000))

        ##################################################
        # Blocks
        ##################################################

        self.zeromq_pub_sink_0_0 = zeromq.pub_sink(gr.sizeof_short, 2, "tcp://127.0.0.1:" + str(zmq_base_port + 1), 100, False, (-1), '', True)
        self.zeromq_pub_sink_0 = zeromq.pub_sink(gr.sizeof_float, 1, "tcp://127.0.0.1:" + str(zmq_base_port + 2), 100, False, (-1), '', True)
        self.zeromq_pub_msg_sink_0 = zeromq.pub_msg_sink("tcp://127.0.0.1:" + str(zmq_base_port), 100, True)
        self.soapy_source_0 = None
        # Make sure that the gain mode is valid
        if(gain_mode not in ['Overall', 'Specific', 'Settings Field']):
            raise ValueError("Wrong gain mode on channel 0. Allowed gain modes: "
                  "['Overall', 'Specific', 'Settings Field']")

        dev = soapy_rx_device

        # Stream arguments
        stream_args = stream_args

        # Tune arguments for every activated stream
        tune_args = [tune_args]
        settings = [other_settings]

        # Setup the device arguments
        dev_args = dev_args

        self.soapy_source_0 = soapy.source(dev, "fc32", 1, dev_args,
                                  stream_args, tune_args, settings)

        self.soapy_source_0.set_sample_rate(0, samp_rate_rx)



        self.soapy_source_0.set_dc_offset_mode(0,dc_removal)

        # Set up DC offset. If set to (0, 0) internally the source block
        # will handle the case if no DC offset correction is supported
        self.soapy_source_0.set_dc_offset(0,0)

        # Setup IQ Balance. If set to (0, 0) internally the source block
        # will handle the case if no IQ balance correction is supported
        self.soapy_source_0.set_iq_balance(0,0)

        self.soapy_source_0.set_gain_mode(0,False)

        # generic frequency setting should be specified first
        self.soapy_source_0.set_frequency(0, (rx_freq - lo_offset))

        self.soapy_source_0.set_frequency(0,"BB",bb_freq)

        # Setup Frequency correction. If set to 0 internally the source block
        # will handle the case if no frequency correction is supported
        self.soapy_source_0.set_frequency_correction(0,ppm)

        self.soapy_source_0.set_antenna(0,antenna)

        self.soapy_source_0.set_bandwidth(0,bw)

        if(gain_mode != 'Settings Field'):
            # pass is needed, in case the template does not evaluare anything
            pass
            self.soapy_source_0.set_gain(0,gain)
        self.satnogs_waterfall_sink_0 = satnogs.waterfall_sink(out_samp_rate, rx_freq, 10, 1024, waterfall_file_path, 1)
        self.satnogs_lora_frames_0 = satnogs.lora_frames()
        self.satnogs_doppler_compensation_0 = satnogs.doppler_compensation(variable_rigctl, samp_rate_rx, rx_freq, lo_offset, out_samp_rate, 0)
        self.pfb_arb_resampler_xxx_0 = pfb.arb_resampler_fff(
            (audio_samp_rate / (out_samp_rate / audio_decim)),
            taps=None,
            flt_size=32)
        self.pfb_arb_resampler_xxx_0.declare_sample_delay(0)
        self.lora_sdr_header_decoder_0 = lora_sdr.header_decoder(bool(lora_impl_head), lora_cr, lora_pay_len, bool(lora_has_crc), lora_ldro, False)
        self.lora_sdr_hamming_dec_0 = lora_sdr.hamming_dec(False)
        self.lora_sdr_gray_mapping_0 = lora_sdr.gray_mapping( False)
        self.lora_sdr_frame_sync_0 = lora_sdr.frame_sync(int(rx_freq), lora_bw, lora_sf, bool(lora_impl_head), [lora_sync_word], (int(out_samp_rate // lora_bw)),lora_preamble_len)
        self.lora_sdr_fft_demod_0 = lora_sdr.fft_demod( False, True)
        self.lora_sdr_dewhitening_0 = lora_sdr.dewhitening()
        self.lora_sdr_deinterleaver_0 = lora_sdr.deinterleaver( False)
        self.lora_sdr_crc_verif_0 = lora_sdr.crc_verif( 0, False)
        self.lora_lpf = filter.fft_filter_ccc(1, firdes.low_pass(1, out_samp_rate, 0.55 * lora_bw, 0.1 * lora_bw), 1)
        self.lora_lpf.declare_sample_delay(0)
        self.dc_blocker_xx_0 = filter.dc_blocker_ff(1024, True)
        self.blocks_complex_to_interleaved_short_0_0 = blocks.complex_to_interleaved_short(True,16384.0)
        self.audio_lpf = filter.fir_filter_ccf(
            audio_decim,
            firdes.low_pass(
                1,
                out_samp_rate,
                8e3,
                16e3,
                window.WIN_HAMMING,
                6.76))
        self.analog_quadrature_demod_cf_0 = analog.quadrature_demod_cf((out_samp_rate/audio_decim/(2*math.pi*5e3)))


        ##################################################
        # Connections
        ##################################################
        self.msg_connect((self.lora_sdr_header_decoder_0, 'frame_info'), (self.lora_sdr_frame_sync_0, 'frame_info'))
        self.msg_connect((self.satnogs_lora_frames_0, 'out'), (self.zeromq_pub_msg_sink_0, 'in'))
        self.connect((self.analog_quadrature_demod_cf_0, 0), (self.pfb_arb_resampler_xxx_0, 0))
        self.connect((self.audio_lpf, 0), (self.analog_quadrature_demod_cf_0, 0))
        self.connect((self.blocks_complex_to_interleaved_short_0_0, 0), (self.zeromq_pub_sink_0_0, 0))
        self.connect((self.dc_blocker_xx_0, 0), (self.zeromq_pub_sink_0, 0))
        self.connect((self.lora_lpf, 0), (self.lora_sdr_frame_sync_0, 0))
        self.connect((self.lora_sdr_crc_verif_0, 0), (self.satnogs_lora_frames_0, 0))
        self.connect((self.lora_sdr_deinterleaver_0, 0), (self.lora_sdr_hamming_dec_0, 0))
        self.connect((self.lora_sdr_dewhitening_0, 0), (self.lora_sdr_crc_verif_0, 0))
        self.connect((self.lora_sdr_fft_demod_0, 0), (self.lora_sdr_gray_mapping_0, 0))
        self.connect((self.lora_sdr_frame_sync_0, 0), (self.lora_sdr_fft_demod_0, 0))
        self.connect((self.lora_sdr_gray_mapping_0, 0), (self.lora_sdr_deinterleaver_0, 0))
        self.connect((self.lora_sdr_hamming_dec_0, 0), (self.lora_sdr_header_decoder_0, 0))
        self.connect((self.lora_sdr_header_decoder_0, 0), (self.lora_sdr_dewhitening_0, 0))
        self.connect((self.pfb_arb_resampler_xxx_0, 0), (self.dc_blocker_xx_0, 0))
        self.connect((self.satnogs_doppler_compensation_0, 0), (self.audio_lpf, 0))
        self.connect((self.satnogs_doppler_compensation_0, 0), (self.blocks_complex_to_interleaved_short_0_0, 0))
        self.connect((self.satnogs_doppler_compensation_0, 0), (self.lora_lpf, 0))
        self.connect((self.satnogs_doppler_compensation_0, 0), (self.satnogs_waterfall_sink_0, 0))
        self.connect((self.soapy_source_0, 0), (self.satnogs_doppler_compensation_0, 0))


    def get_antenna(self):
        return self.antenna

    def set_antenna(self, antenna):
        self.antenna = antenna
        self.soapy_source_0.set_antenna(0,self.antenna)

    def get_bb_freq(self):
        return self.bb_freq

    def set_bb_freq(self, bb_freq):
        self.bb_freq = bb_freq
        self.soapy_source_0.set_frequency(0,"BB",self.bb_freq)

    def get_bw(self):
        return self.bw

    def set_bw(self, bw):
        self.bw = bw
        self.soapy_source_0.set_bandwidth(0,self.bw)

    def get_dc_removal(self):
        return self.dc_removal

    def set_dc_removal(self, dc_removal):
        self.dc_removal = dc_removal
        self.soapy_source_0.set_dc_removal(0,self.dc_removal)

    def get_decoded_data_file_path(self):
        return self.decoded_data_file_path

    def set_decoded_data_file_path(self, decoded_data_file_path):
        self.decoded_data_file_path = decoded_data_file_path

    def get_dev_args(self):
        return self.dev_args

    def set_dev_args(self, dev_args):
        self.dev_args = dev_args

    def get_enable_iq_dump(self):
        return self.enable_iq_dump

    def set_enable_iq_dump(self, enable_iq_dump):
        self.enable_iq_dump = enable_iq_dump

    def get_file_path(self):
        return self.file_path

    def set_file_path(self, file_path):
        self.file_path = file_path

    def get_gain(self):
        return self.gain

    def set_gain(self, gain):
        self.gain = gain
        self.soapy_source_0.set_gain(0, self.gain)

    def get_gain_mode(self):
        return self.gain_mode

    def set_gain_mode(self, gain_mode):
        self.gain_mode = gain_mode

    def get_iq_file_path(self):
        return self.iq_file_path

    def set_iq_file_path(self, iq_file_path):
        self.iq_file_path = iq_file_path

    def get_lo_offset(self):
        return self.lo_offset

    def set_lo_offset(self, lo_offset):
        self.lo_offset = lo_offset
        self.soapy_source_0.set_frequency(0, (self.rx_freq - self.lo_offset))

    def get_other_settings(self):
        return self.other_settings

    def set_other_settings(self, other_settings):
        self.other_settings = other_settings

    def get_ppm(self):
        return self.ppm

    def set_ppm(self, ppm):
        self.ppm = ppm
        self.soapy_source_0.set_frequency_correction(0,self.ppm)

    def get_rigctl_host(self):
        return self.rigctl_host

    def set_rigctl_host(self, rigctl_host):
        self.rigctl_host = rigctl_host

    def get_rigctl_port(self):
        return self.rigctl_port

    def set_rigctl_port(self, rigctl_port):
        self.rigctl_port = rigctl_port

    def get_rx_freq(self):
        return self.rx_freq

    def set_rx_freq(self, rx_freq):
        self.rx_freq = rx_freq
        self.set_variable_rigctl(satnogs.rigctl_doppler_correction.make(self.rx_freq, Hamlib.RIG_MODEL_NETRIGCTL))
        self.soapy_source_0.set_frequency(0, (self.rx_freq - self.lo_offset))

    def get_samp_rate_rx(self):
        return self.samp_rate_rx

    def set_samp_rate_rx(self, samp_rate_rx):
        self.samp_rate_rx = samp_rate_rx

    def get_soapy_rx_device(self):
        return self.soapy_rx_device

    def set_soapy_rx_device(self, soapy_rx_device):
        self.soapy_rx_device = soapy_rx_device

    def get_stream_args(self):
        return self.stream_args

    def set_stream_args(self, stream_args):
        self.stream_args = stream_args

    def get_tune_args(self):
        return self.tune_args

    def set_tune_args(self, tune_args):
        self.tune_args = tune_args

    def get_udp_dump_host(self):
        return self.udp_dump_host

    def set_udp_dump_host(self, udp_dump_host):
        self.udp_dump_host = udp_dump_host

    def get_udp_dump_port(self):
        return self.udp_dump_port

    def set_udp_dump_port(self, udp_dump_port):
        self.udp_dump_port = udp_dump_port

    def get_waterfall_file_path(self):
        return self.waterfall_file_path

    def set_waterfall_file_path(self, waterfall_file_path):
        self.waterfall_file_path = waterfall_file_path

    def get_zmq_base_port(self):
        return self.zmq_base_port

    def set_zmq_base_port(self, zmq_base_port):
        self.zmq_base_port = zmq_base_port

    def get_out_samp_rate(self):
        return self.out_samp_rate

    def set_out_samp_rate(self, out_samp_rate):
        self.out_samp_rate = out_samp_rate
        self.set_audio_decim(max(1, int(self.out_samp_rate // 50000)))
        self.analog_quadrature_demod_cf_0.set_gain((self.out_samp_rate/self.audio_decim/(2*math.pi*5e3)))
        self.pfb_arb_resampler_xxx_0.set_rate((self.audio_samp_rate / (self.out_samp_rate / self.audio_decim)))
        self.audio_lpf.set_taps(firdes.low_pass(1, self.out_samp_rate, 8e3, 16e3, window.WIN_HAMMING, 6.76))
        self.lora_lpf.set_taps(firdes.low_pass(1, self.out_samp_rate, 0.55 * self.lora_bw, 0.1 * self.lora_bw))

    def get_lora_sf(self):
        return self.lora_sf

    def set_lora_sf(self, lora_sf):
        self.lora_sf = lora_sf

    def get_lora_bw(self):
        return self.lora_bw

    def set_lora_bw(self, lora_bw):
        self.lora_bw = lora_bw
        self.lora_lpf.set_taps(firdes.low_pass(1, self.out_samp_rate, 0.55 * self.lora_bw, 0.1 * self.lora_bw))

    def get_lora_cr(self):
        return self.lora_cr

    def set_lora_cr(self, lora_cr):
        self.lora_cr = lora_cr

    def get_lora_sync_word(self):
        return self.lora_sync_word

    def set_lora_sync_word(self, lora_sync_word):
        self.lora_sync_word = lora_sync_word

    def get_lora_has_crc(self):
        return self.lora_has_crc

    def set_lora_has_crc(self, lora_has_crc):
        self.lora_has_crc = lora_has_crc

    def get_lora_preamble_len(self):
        return self.lora_preamble_len

    def set_lora_preamble_len(self, lora_preamble_len):
        self.lora_preamble_len = lora_preamble_len

    def get_lora_ldro(self):
        return self.lora_ldro

    def set_lora_ldro(self, lora_ldro):
        self.lora_ldro = lora_ldro

    def get_lora_impl_head(self):
        return self.lora_impl_head

    def set_lora_impl_head(self, lora_impl_head):
        self.lora_impl_head = lora_impl_head

    def get_lora_pay_len(self):
        return self.lora_pay_len

    def set_lora_pay_len(self, lora_pay_len):
        self.lora_pay_len = lora_pay_len

    def get_variable_rigctl(self):
        return self.variable_rigctl

    def set_variable_rigctl(self, variable_rigctl):
        self.variable_rigctl = variable_rigctl

    def get_audio_samp_rate(self):
        return self.audio_samp_rate

    def set_audio_samp_rate(self, audio_samp_rate):
        self.audio_samp_rate = audio_samp_rate
        self.pfb_arb_resampler_xxx_0.set_rate((self.audio_samp_rate / (self.out_samp_rate / self.audio_decim)))

    def get_audio_decim(self):
        return self.audio_decim

    def set_audio_decim(self, audio_decim):
        self.audio_decim = audio_decim
        self.analog_quadrature_demod_cf_0.set_gain((self.out_samp_rate/self.audio_decim/(2*math.pi*5e3)))
        self.pfb_arb_resampler_xxx_0.set_rate((self.audio_samp_rate / (self.out_samp_rate / self.audio_decim)))



def argument_parser():
    description = 'LoRa decoder - gr-lora_sdr receive chain, CRC-checked frames (gr-soniks lora_frames), waterfall, IQ, UDP, FM audio'
    parser = ArgumentParser(description=description)
    parser.add_argument(
        "--antenna", dest="antenna", type=str, default="",
        help="Set antenna [default=%(default)r]")
    parser.add_argument(
        "--bb-freq", dest="bb_freq", type=eng_float, default=eng_notation.num_to_str(float(0.0)),
        help="Set Baseband CORDIC frequency (if the device supports it) [default=%(default)r]")
    parser.add_argument(
        "--bw", dest="bw", type=eng_float, default=eng_notation.num_to_str(float(0.0)),
        help="Set Bandwidth [default=%(default)r]")
    parser.add_argument(
        "--dc-removal", dest="dc_removal", type=intx, default=0,
        help="Set Remove automatically the DC offset (if the device support it) [default=%(default)r]")
    parser.add_argument(
        "--decoded-data-file-path", dest="decoded_data_file_path", type=str, default="/tmp/.satnogs/data/data",
        help="Set decoded_data_file_path [default=%(default)r]")
    parser.add_argument(
        "--dev-args", dest="dev_args", type=str, default="",
        help="Set Device arguments [default=%(default)r]")
    parser.add_argument(
        "--enable-iq-dump", dest="enable_iq_dump", type=intx, default=0,
        help="Set enable_iq_dump [default=%(default)r]")
    parser.add_argument(
        "--file-path", dest="file_path", type=str, default="test.wav",
        help="Set file_path [default=%(default)r]")
    parser.add_argument(
        "--gain", dest="gain", type=eng_float, default=eng_notation.num_to_str(float(0.0)),
        help="Set gain [default=%(default)r]")
    parser.add_argument(
        "--gain-mode", dest="gain_mode", type=str, default="Overall",
        help="Set gain_mode [default=%(default)r]")
    parser.add_argument(
        "--iq-file-path", dest="iq_file_path", type=str, default="/tmp/iq.dat",
        help="Set iq_file_path [default=%(default)r]")
    parser.add_argument(
        "--lo-offset", dest="lo_offset", type=eng_float, default=eng_notation.num_to_str(float(100e3)),
        help="Set lo_offset [default=%(default)r]")
    parser.add_argument(
        "--other-settings", dest="other_settings", type=str, default="",
        help="Set Soapy Channel other settings [default=%(default)r]")
    parser.add_argument(
        "--ppm", dest="ppm", type=eng_float, default=eng_notation.num_to_str(float(0)),
        help="Set ppm [default=%(default)r]")
    parser.add_argument(
        "--rigctl-host", dest="rigctl_host", type=str, default="127.0.0.1",
        help="Set rigctl_host [default=%(default)r]")
    parser.add_argument(
        "--rigctl-port", dest="rigctl_port", type=intx, default=4532,
        help="Set rigctl_port [default=%(default)r]")
    parser.add_argument(
        "--rx-freq", dest="rx_freq", type=eng_float, default=eng_notation.num_to_str(float(100e6)),
        help="Set rx_freq [default=%(default)r]")
    parser.add_argument(
        "--samp-rate-rx", dest="samp_rate_rx", type=eng_float, default=eng_notation.num_to_str(float(0.0)),
        help="Set Device Sampling rate [default=%(default)r]")
    parser.add_argument(
        "--soapy-rx-device", dest="soapy_rx_device", type=str, default="driver=invalid",
        help="Set soapy_rx_device [default=%(default)r]")
    parser.add_argument(
        "--stream-args", dest="stream_args", type=str, default="",
        help="Set Soapy Stream arguments [default=%(default)r]")
    parser.add_argument(
        "--tune-args", dest="tune_args", type=str, default="",
        help="Set Soapy Channel Tune arguments [default=%(default)r]")
    parser.add_argument(
        "--udp-dump-host", dest="udp_dump_host", type=str, default="127.0.0.1",
        help="Set udp_dump_host [default=%(default)r]")
    parser.add_argument(
        "--udp-dump-port", dest="udp_dump_port", type=intx, default=57356,
        help="Set udp_dump_port [default=%(default)r]")
    parser.add_argument(
        "--waterfall-file-path", dest="waterfall_file_path", type=str, default="/tmp/waterfall.dat",
        help="Set waterfall_file_path [default=%(default)r]")
    parser.add_argument(
        "--zmq-base-port", dest="zmq_base_port", type=intx, default=16887,
        help="Set zmq_base_port [default=%(default)r]")
    parser.add_argument(
        "--out-samp-rate", dest="out_samp_rate", type=eng_float, default=eng_notation.num_to_str(float(1e6)),
        help="Set out_samp_rate [default=%(default)r]")
    parser.add_argument(
        "--lora-sf", dest="lora_sf", type=intx, default=10,
        help="Set lora_sf [default=%(default)r]")
    parser.add_argument(
        "--lora-bw", dest="lora_bw", type=intx, default=250000,
        help="Set lora_bw [default=%(default)r]")
    parser.add_argument(
        "--lora-cr", dest="lora_cr", type=intx, default=1,
        help="Set lora_cr [default=%(default)r]")
    parser.add_argument(
        "--lora-sync-word", dest="lora_sync_word", type=intx, default=18,
        help="Set lora_sync_word [default=%(default)r]")
    parser.add_argument(
        "--lora-has-crc", dest="lora_has_crc", type=intx, default=1,
        help="Set lora_has_crc [default=%(default)r]")
    parser.add_argument(
        "--lora-preamble-len", dest="lora_preamble_len", type=intx, default=8,
        help="Set lora_preamble_len [default=%(default)r]")
    parser.add_argument(
        "--lora-ldro", dest="lora_ldro", type=intx, default=2,
        help="Set lora_ldro [default=%(default)r]")
    parser.add_argument(
        "--lora-impl-head", dest="lora_impl_head", type=intx, default=0,
        help="Set lora_impl_head [default=%(default)r]")
    parser.add_argument(
        "--lora-pay-len", dest="lora_pay_len", type=intx, default=255,
        help="Set lora_pay_len [default=%(default)r]")
    return parser


def main(top_block_cls=satnogs_lora_decoder, options=None):
    if options is None:
        options = argument_parser().parse_args()
    tb = top_block_cls(antenna=options.antenna, bb_freq=options.bb_freq, bw=options.bw, dc_removal=options.dc_removal, decoded_data_file_path=options.decoded_data_file_path, dev_args=options.dev_args, enable_iq_dump=options.enable_iq_dump, file_path=options.file_path, gain=options.gain, gain_mode=options.gain_mode, iq_file_path=options.iq_file_path, lo_offset=options.lo_offset, other_settings=options.other_settings, ppm=options.ppm, rigctl_host=options.rigctl_host, rigctl_port=options.rigctl_port, rx_freq=options.rx_freq, samp_rate_rx=options.samp_rate_rx, soapy_rx_device=options.soapy_rx_device, stream_args=options.stream_args, tune_args=options.tune_args, udp_dump_host=options.udp_dump_host, udp_dump_port=options.udp_dump_port, waterfall_file_path=options.waterfall_file_path, zmq_base_port=options.zmq_base_port, out_samp_rate=options.out_samp_rate, lora_sf=options.lora_sf, lora_bw=options.lora_bw, lora_cr=options.lora_cr, lora_sync_word=options.lora_sync_word, lora_has_crc=options.lora_has_crc, lora_preamble_len=options.lora_preamble_len, lora_ldro=options.lora_ldro, lora_impl_head=options.lora_impl_head, lora_pay_len=options.lora_pay_len)
    snippets_main_after_init(tb)
    def sig_handler(sig=None, frame=None):
        tb.stop()
        tb.wait()

        sys.exit(0)

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    tb.start()

    tb.wait()


if __name__ == '__main__':
    main()
