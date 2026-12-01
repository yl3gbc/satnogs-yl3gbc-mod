"""Parsing arguments and starting program from command line"""

import argparse
import os
import sys
from typing import List, Optional

from PIL import Image
from soundfile import available_formats

from .common import log_message
from .decode import SSTVDecoder
from .spec import VIS_MAP


class SSTVCommand:
    """Main class to handle the command line features"""

    examples_of_use = """
examples:
  Decode local SSTV audio file named 'audio.ogg' to 'result.png':
    $ sstv -d audio.ogg

  Decode with verbose logging to see frequencies and debug decoding:
    $ sstv -d audio.ogg -v

  Decode SSTV audio file in /tmp to './image.jpg':
    $ sstv -d /tmp/signal.wav -o ./image.jpg

  Start decoding SSTV signal at 50.5 seconds into the audio
    $ sstv -d audio.ogg -s 50.50
    
  Swap color phase (if red and blue are swapped in Robot 36)
    $ sstv -d audio.ogg --swap-color"""

    def __init__(self, shell_args: Optional[List[str]] = None):
        self._audio_file: Optional[str] = None
        self._output_file: str = "result.png"
        self._skip: float = 0.0
        self._verbose: bool = False
        self._swap_color: bool = False

        args = sys.argv[1:] if shell_args is None else shell_args
        self.args = self.parse_args(args)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, traceback):
        pass

    def init_args(self) -> argparse.ArgumentParser:
        """Initialise argparse parser"""
        parser = argparse.ArgumentParser(
            prog="sstv",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog=self.examples_of_use)

        parser.add_argument("-d", "--decode", type=str,
                            help="decode SSTV audio file", dest="audio_file")
        parser.add_argument("-o", "--output", type=str,
                            help="save output image to custom location",
                            default="result.png", dest="output_file")
        parser.add_argument("-s", "--skip", type=float,
                            help="time in seconds to start decoding signal at",
                            default=0.0, dest="skip")
        parser.add_argument("-v", "--verbose", action="store_true",
                            help="enable verbose logging (frequencies, sync alignment, etc.)",
                            dest="verbose")
        parser.add_argument("--swap-color", action="store_true",
                            help="swap color phase (fixes red/blue swap in Robot 36)",
                            dest="swap_color")
        parser.add_argument("-V", "--version", action="version",
                            version=f"sstv {self._get_version()}")
        parser.add_argument("--list-modes", action="store_true",
                            dest="list_modes", help="list supported SSTV modes")
        parser.add_argument("--list-audio-formats", action="store_true",
                            dest="list_audio_formats", help="list supported audio file formats")
        parser.add_argument("--list-image-formats", action="store_true",
                            dest="list_image_formats", help="list supported image file formats")
        return parser

    def _get_version(self) -> str:
        try:
            from . import __version__
            return __version__
        except ImportError:
            return "unknown"

    def parse_args(self, shell_args: List[str]) -> argparse.Namespace:
        """Parse command line arguments"""
        parser = self.init_args()
        args = parser.parse_args(shell_args)

        self._audio_file = args.audio_file
        self._output_file = args.output_file
        self._skip = args.skip
        self._verbose = args.verbose
        self._swap_color = args.swap_color

        if args.list_modes:
            self.list_supported_modes()
            sys.exit(0)
        if args.list_audio_formats:
            self.list_supported_audio_formats()
            sys.exit(0)
        if args.list_image_formats:
            self.list_supported_image_formats()
            sys.exit(0)

        if self._audio_file is None:
            parser.print_help()
            sys.exit(2)

        return args

    def start(self) -> None:
        """Start decoder"""
        with SSTVDecoder(self._audio_file, verbose=self._verbose, swap_color=self._swap_color) as decoder:
            imgs = decoder.decode(self._skip)

            if imgs is None:  # No SSTV signal found
                sys.exit(2)
            
            for img_num, img in enumerate(imgs):
                if len(imgs) == 1:
                    out_path = self._output_file
                else:
                    base, ext = os.path.splitext(self._output_file)
                    out_path = f"{base}_{img_num}{ext or '.png'}"
                
                try:
                    img.save(out_path)
                    log_message(f"Wrote image as '{out_path}'", show=True)
                except (KeyError, ValueError, OSError) as e:
                    log_message(f"Error saving file: {e}. Saved to result.png instead", err=True, show=True)
                    img.save("result.png")

    def list_supported_modes(self) -> None:
        modes = ', '.join([fmt.NAME for fmt in VIS_MAP.values()])
        print(f"Supported modes: {modes}")

    def list_supported_audio_formats(self) -> None:
        audio_formats = ', '.join(available_formats().keys())
        print(f"Supported audio formats: {audio_formats}")

    def list_supported_image_formats(self) -> None:
        image_formats = ', '.join(Image.registered_extensions().keys())
        print(f"Supported image formats: {image_formats}")
