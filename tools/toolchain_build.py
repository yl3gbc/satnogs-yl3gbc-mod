from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLCHAINS = ROOT / "toolchains"

def _run(args: tuple[str, ...], *, cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    print("RUN:", " ".join(args), flush=True)
    subprocess.run(args, check=True, cwd=cwd, env=env)

def _capture(args: tuple[str, ...], *, cwd: Path | None = None, env: dict[str, str] | None = None) -> str:
    return subprocess.run(args, check=True, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.strip()

def install_uv(version: str) -> None:
    cargo = shutil.which("cargo")
    if cargo is None:
        raise RuntimeError("cargo is not available")
    _run((cargo, "install", "--locked", "--force", "--version", version, "uv"))

def sync_workspace(python: Path, profile: str = "core") -> None:
    profiles = {"core": (), "station-journal": ("station-journal",), "sdrplay-original": ("sdrplay-original",)}
    extras = profiles.get(profile)
    if extras is None:
        raise ValueError(f"unsupported workspace profile: {profile}")
    uv = shutil.which("uv")
    if uv is None:
        raise RuntimeError("uv is not available")
    env = os.environ.copy()
    env["UV_PYTHON"] = str(python)
    command = [uv, "sync"]
    for extra in extras:
        command.extend(("--extra", extra))
    _run((uv, "lock", "--upgrade"), cwd=ROOT, env=env)
    _run(tuple(command), cwd=ROOT, env=env)

def _source_checkout(name: str, remote: str) -> Path:
    source = ROOT / "upstream" / name
    if not source.exists():
        source.parent.mkdir(parents=True, exist_ok=True)
        _run(("git", "clone", "--branch", "master", "--single-branch", remote, str(source)))
        return source
    if not (source / ".git").is_dir():
        raise RuntimeError(f"source path is not a Git checkout: {source}")
    if _capture(("git", "-C", str(source), "remote", "get-url", "origin")) != remote:
        raise RuntimeError(f"unexpected source remote: {source}")
    if _capture(("git", "-C", str(source), "branch", "--show-current")) != "master":
        raise RuntimeError(f"source is not on master: {source}")
    if _capture(("git", "-C", str(source), "status", "--short")):
        raise RuntimeError(f"source checkout has local changes: {source}")
    _run(("git", "-C", str(source), "fetch", "--prune", "origin", "master"))
    _run(("git", "-C", str(source), "merge", "--ff-only", "origin/master"))
    return source

def _prefix_environment(prefix: Path) -> dict[str, str]:
    env = os.environ.copy()
    values = {
        "CMAKE_PREFIX_PATH": str(prefix),
        "LD_LIBRARY_PATH": str(prefix / "lib"),
        "PKG_CONFIG_PATH": f"{prefix}/lib/pkgconfig:{prefix}/lib64/pkgconfig",
    }
    for key, value in values.items():
        current = env.get(key)
        env[key] = f"{value}:{current}" if current else value
    return env

def _cmake_build(source: Path, build: Path, prefix: Path, *options: str) -> None:
    build.mkdir(parents=True, exist_ok=True)
    env = _prefix_environment(prefix)
    _run((
        "cmake", "-S", str(source), "-B", str(build), "-GNinja",
        "-DCMAKE_BUILD_TYPE=Release",
        f"-DCMAKE_INSTALL_PREFIX={prefix}",
        f"-DCMAKE_PREFIX_PATH={prefix}",
        *options,
    ), env=env)
    _run(("cmake", "--build", str(build), "--parallel", str(max(1, os.cpu_count() or 1))), env=env)
    _run(("cmake", "--install", str(build)), env=env)

def build_standard_sdr() -> None:
    prefix = TOOLCHAINS / "prefix" / "soapysdr"
    soapy = prefix / "bin" / "SoapySDRUtil"
    if not soapy.is_file():
        raise RuntimeError(f"SoapySDR source prefix is missing: {soapy}")

    sources = {
        "rtl-sdr": "https://github.com/osmocom/rtl-sdr.git",
        "SoapyRTLSDR": "https://github.com/pothosware/SoapyRTLSDR.git",
        "airspyone_host": "https://github.com/airspy/airspyone_host.git",
        "SoapyAirspy": "https://github.com/pothosware/SoapyAirspy.git",
    }
    checkouts = {
        name: _source_checkout(name, remote)
        for name, remote in sources.items()
    }

    _cmake_build(
        checkouts["rtl-sdr"],
        TOOLCHAINS / "build" / "rtl-sdr",
        prefix,
        "-DINSTALL_UDEV_RULES=OFF",
        "-DDETACH_KERNEL_DRIVER=ON",
        "-DENABLE_ZEROCOPY=OFF",
    )
    _cmake_build(
        checkouts["SoapyRTLSDR"],
        TOOLCHAINS / "build" / "SoapyRTLSDR",
        prefix,
    )
    _cmake_build(
        checkouts["airspyone_host"],
        TOOLCHAINS / "build" / "airspyone_host",
        prefix,
        "-DINSTALL_UDEV_RULES=OFF",
    )
    _cmake_build(
        checkouts["SoapyAirspy"],
        TOOLCHAINS / "build" / "SoapyAirspy",
        prefix,
    )

    info = _capture((str(soapy), "--info"), env=_prefix_environment(prefix)).casefold()
    for factory in ("rtlsdr", "airspy"):
        if factory not in info:
            raise RuntimeError(f"SoapySDR factory was not installed: {factory}")
    for executable in ("rtl_test", "rtl_sdr", "airspy_info", "airspy_rx"):
        if not (prefix / "bin" / executable).is_file():
            raise RuntimeError(f"standard SDR executable is missing: {executable}")
    for name, source in checkouts.items():
        revision = _capture(("git", "-C", str(source), "rev-parse", "HEAD"))
        print(f"STANDARD_SDR_SOURCE_{name.upper()}={revision}")
    print("STANDARD_SDR_BUILD: OK")

def _activate_python(prefix: Path) -> None:
    current = TOOLCHAINS / "prefix" / "python-current"
    temporary = TOOLCHAINS / "prefix" / ".python-current.next"
    if current.exists() and not current.is_symlink():
        raise RuntimeError(f"refusing to replace non-symlink: {current}")
    if temporary.is_symlink():
        temporary.unlink()
    elif temporary.exists():
        raise RuntimeError(f"unsafe temporary path: {temporary}")
    temporary.symlink_to(prefix.name, target_is_directory=True)
    os.replace(temporary, current)

def build_python(version: str) -> Path:
    minor = ".".join(version.split(".")[:2])
    source = TOOLCHAINS / "src" / f"Python-{version}"
    build = TOOLCHAINS / "build" / f"python-{version}"
    prefix = TOOLCHAINS / "prefix" / f"python-{version}"
    executable = prefix / "bin" / f"python{minor}"
    if executable.is_file():
        if _capture((str(executable), "--version")) != f"Python {version}":
            raise RuntimeError(f"invalid existing Python installation: {executable}")
        _activate_python(prefix)
        return executable
    if not source.exists():
        _run(("git", "clone", "--depth", "1", "--branch", f"v{version}", "https://github.com/python/cpython.git", str(source)))
    build.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PKG_CONFIG_PATH"] = "/usr/local/lib/pkgconfig:/usr/local/lib64/pkgconfig:"
    env["CPPFLAGS"] = "-I/usr/local/include"
    env["LDFLAGS"] = f"-L/usr/local/lib -Wl,-rpath,{prefix}/lib -Wl,-rpath,/usr/local/lib"
    if not (build / "Makefile").is_file():
        _run((str(source / "configure"), f"--prefix={prefix}", "--enable-shared", "--enable-optimizations", "--with-lto=full", "--with-ensurepip=install", "--enable-loadable-sqlite-extensions"), cwd=build, env=env)
    _run(("make", f"-j{max(1, os.cpu_count() or 1)}"), cwd=build, env=env)
    _run(("make", "install"), cwd=build, env=env)
    if _capture((str(executable), "--version")) != f"Python {version}":
        raise RuntimeError(f"Python verification failed: {executable}")
    _activate_python(prefix)
    return executable
