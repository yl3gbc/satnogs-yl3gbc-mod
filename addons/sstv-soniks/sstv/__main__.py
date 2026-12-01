"""Main entry point for command line program"""

import signal
import sys

import sstv


def handle_sigint(sig, frame):
    print()
    sstv.common.log_message("Received interrupt signal, exiting.")
    sys.exit(0)


def main():
    signal.signal(signal.SIGINT, handle_sigint)
    with sstv.SSTVCommand() as prog:
        prog.start()


if __name__ == "__main__":
    main()
