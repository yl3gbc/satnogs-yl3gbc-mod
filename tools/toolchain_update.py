from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from urllib.request import Request, urlopen

from toolchain_build import build_python, build_standard_sdr, install_uv, sync_workspace

_STABLE = re.compile(r"(\d+)\.(\d+)\.(\d+)")

@dataclass(frozen=True, order=True, slots=True)
class Version:
    major: int
    minor: int
    patch: int

    @classmethod
    def parse(cls, value: str) -> "Version":
        match = _STABLE.fullmatch(value.removeprefix("v"))
        if match is None:
            raise ValueError(f"not a stable version: {value}")
        return cls(*(int(part) for part in match.groups()))

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"

def _run(*args: str) -> str:
    completed = subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return completed.stdout.strip()

def latest_uv() -> Version:
    request = Request("https://crates.io/api/v1/crates/uv", headers={"User-Agent": "YL3GBC-SatNOGS-NG/0.1"})
    with urlopen(request, timeout=30) as response:
        return Version.parse(json.load(response)["crate"]["max_stable_version"])

def latest_python() -> Version:
    refs = _run("git", "ls-remote", "--tags", "--refs", "https://github.com/python/cpython.git", "refs/tags/v3.14.*", "refs/tags/v3.15.*")
    versions = [Version.parse(match.group(1)) for match in re.finditer(r"refs/tags/v(3\.(?:14|15)\.\d+)$", refs, re.MULTILINE)]
    if not versions:
        raise RuntimeError("no stable CPython 3.14/3.15 tags found")
    return max(versions)

def installed_uv() -> Version:
    match = re.search(r"\b(\d+\.\d+\.\d+)\b", _run("uv", "--version"))
    if match is None:
        raise RuntimeError("cannot determine installed uv version")
    return Version.parse(match.group(1))

def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Update SatNOGS-NG source-built toolchain")
    parser.add_argument("--apply", action="store_true", help="build and activate newer stable releases")
    parser.add_argument("--standard-sdr", action="store_true", help="update and build official RTL-SDR and Airspy source stacks")
    parser.add_argument("--profile", choices=("core", "station-journal", "sdrplay-original"), default="core", help="select independently installed workspace add-ons")
    return parser

def main(argv: Sequence[str] | None = None) -> int:
    options = _parser().parse_args(argv)
    python_installed = Version(*sys.version_info[:3])
    python_latest = latest_python()
    uv_installed = installed_uv()
    uv_latest = latest_uv()
    update_required = python_latest > python_installed or uv_latest > uv_installed
    print(f"PYTHON_INSTALLED={python_installed}\nPYTHON_LATEST={python_latest}\nUV_INSTALLED={uv_installed}\nUV_LATEST={uv_latest}")
    print(f"UPDATE_REQUIRED={update_required}")
    if options.apply:
        if uv_latest > uv_installed:
            install_uv(str(uv_latest))
        python_executable = build_python(str(python_latest))
        sync_workspace(python_executable, options.profile)
        if options.standard_sdr:
            build_standard_sdr()
        print(f"PYTHON_ACTIVE={python_executable}")
        print(f"UV_ACTIVE={installed_uv()}")
        print("TOOLCHAIN_APPLY: OK")
    return 0

if __name__ == "__main__":
    main()
