#!/usr/bin/env python3
"""Host-service side of the OOB TX flowgraph (#37; r6 F6-9, r4 F4-7).

``host/oob-tx.service`` runs this, and the restart canary calls it. Stdlib
only. The radio is whatever ``/etc/oob/oob-tx.toml`` names
(``host/oob-tx.toml.example``):

``run``         check the config and the radio, then become
                ``run_oob_tx.py``, which tells systemd the unit is up once
                the radio is open. The unit's ExecStart.
``check``       check the config as ``run`` would and print the runner's
                arguments. Touches no hardware.
``probe``       the canary's step: is the configured radio there, and does
                it answer? Opens no RF path. A USB radio that does not
                answer is reset once before the probe fails.
``after-exit``  the unit's ExecStopPost: reset a USB radio whose flowgraph
                did not end cleanly.

**Closed plant (AGENTS.md §7).** Nothing here supplies ``--closed-plant``.
It reaches the runner only from ``closed_plant = true`` in the config, which
the operator writes, and the runner's own check decides. Every launch, a
systemd restart included, reads the config again and goes through that check
before the radio is touched, and once more in the runner itself.

**What an automatic restart may key.** Only what the operator started: the
same radio, never unplugged since, with the same config, and at most
``MAX_RESTARTS`` times. ``run`` does not wait for a radio to turn up. In
every other case it exits 69 and the unit stays off until someone starts it.

Exit status: 0; 69 the radio is missing, silent, in use, or not the one the
operator started; 78 the config is refused. The unit restarts after neither.
After ``run`` hands over, the runner's own statuses apply.
"""

from __future__ import annotations

import argparse
import ctypes
import fcntl
import math
import os
import re
import socket
import struct
import sys
import time
import tomllib
from dataclasses import dataclass
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

RUNNER = os.path.join(HERE, "run_oob_tx.py")
CONFIG = "/etc/oob/oob-tx.toml"

EXIT_UNAVAILABLE = 69  # sysexits EX_UNAVAILABLE
EXIT_CONFIG = 78  # sysexits EX_CONFIG
#: Statuses that mean no radio was opened: ours, and the runner's "GNU Radio
#: is missing" / bad arguments.
NOTHING_RAN = ("2", str(EXIT_UNAVAILABLE), str(EXIT_CONFIG))

SYSFS_USB = Path("/sys/bus/usb/devices")
DEV_USB = Path("/dev/bus/usb")

#: (vendor, product) IDs, the same as in host/72-oob-tx.rules (a test keeps
#: them equal). HackRF One: libhackrf's 53-hackrf.rules. ADALM-Pluto:
#: plutosdr-fw's 53-adi-plutosdr-usb.rules ("SDR Device").
USB_IDS = {"hackrf": ("1d50", "6089"), "pluto": ("0456", "b673")}
#: Config ``device`` -> the runner's ``--sink``.
SINKS = {"none": "null", "hackrf": "hackrf", "pluto": "pluto", "libresdr": "pluto"}

IIOD_PORT = 30431  # libiio's default
NET_TIMEOUT_S = 3.0
SYMBOL_RATE = 1_024_000

#: How long ``probe`` waits for a radio to turn up, and how long a radio
#: that was just reset gets to answer again.
WAIT_S = 20.0
#: Automatic restarts allowed after one manual start.
MAX_RESTARTS = 5
POLL_S = 0.5
#: Seconds the sink may fall behind before the runner gives up on the radio.
WATCHDOG_S = 10


def log(msg: str) -> None:
    print(f"oob_tx_service: {msg}", file=sys.stderr, flush=True)


class ConfigError(Exception):
    """The config is refused; retrying cannot help."""


class ProbeError(Exception):
    """The configured radio is missing, silent or in use."""


# --- config ----------------------------------------------------------------


@dataclass(frozen=True)
class Config:
    device: str
    uri: str = ""
    closed_plant: bool = False
    sample_rate: int = 4 * SYMBOL_RATE
    freq_mhz: float | None = None  # None = the runner's default
    gain: float = 0.0
    socket: str | None = None


TYPES = {
    "device": str, "uri": str, "closed_plant": bool, "sample_rate": int,
    "freq_mhz": float, "gain": float, "socket": str,
}


def load(path: str) -> Config:
    """Read and check the config. An unknown key is an error, so a misspelt
    ``closed_plant`` or ``gain`` cannot be silently ignored."""
    try:
        with open(path, "rb") as f:
            raw = tomllib.load(f)
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
        raise ConfigError(f"cannot read {path}: {e}") from None
    for key, value in raw.items():
        want = TYPES.get(key)
        if want is None:
            raise ConfigError(f"{path}: unknown key {key!r} (known: {', '.join(TYPES)})")
        if want is float and type(value) is int:
            raw[key] = value = float(value)
        if type(value) is not want:
            raise ConfigError(f"{path}: {key} must be a {want.__name__}, not {value!r}")
        if want is float and not math.isfinite(value):
            raise ConfigError(f"{path}: {key} must be a finite number")
    if raw.get("device") not in SINKS:
        raise ConfigError(f"{path}: device must be one of {', '.join(SINKS)}")
    cfg = Config(**raw)
    if cfg.device == "libresdr":
        net_address(cfg.uri)
    elif cfg.uri:
        raise ConfigError(f"{path}: uri is only for libresdr; a USB radio is found by its ID")
    if cfg.sample_rate % SYMBOL_RATE or cfg.sample_rate < 2 * SYMBOL_RATE:
        raise ConfigError(
            f"{path}: sample_rate must be a multiple of the {SYMBOL_RATE} symbol rate, at least 2x"
        )
    return cfg


def net_address(uri: str) -> tuple[str, int]:
    """``ip:<host>[:port]`` -> (host, port). The narrow character set also
    keeps extra ``key=value`` pairs out of the SoapySDR device string."""
    m = re.fullmatch(r"ip:([A-Za-z0-9._-]+)(?::([0-9]{1,5}))?", uri)
    port = int(m[2] or IIOD_PORT) if m else 0
    if not 0 < port < 65536:
        raise ConfigError(f"libresdr needs uri = \"ip:<address>\" or \"ip:<address>:<port>\", not {uri!r}")
    return m[1], port


def runner_argv(cfg: Config, usb: UsbDevice | None = None) -> list[str]:
    """``run_oob_tx.py`` arguments for this config. ``usb`` is the radio the
    probe found."""
    argv = ["--sink", SINKS[cfg.device], "--sps", str(cfg.sample_rate // SYMBOL_RATE),
            "--gain", str(cfg.gain), "--watchdog", str(WATCHDOG_S),
            # Underruns are the seam endpoint going away, which the service
            # rides out on null packets (ADR-002); they stay in the log.
            "--allow-underruns"]
    if cfg.freq_mhz is not None:
        argv += ["--freq-mhz", str(cfg.freq_mhz)]
    if cfg.socket is not None:
        argv += ["--socket", cfg.socket]
    if cfg.device == "libresdr":
        argv += ["--uri", cfg.uri]
    elif cfg.device == "pluto" and usb is not None:
        # Without an address SoapyPlutoSDR also scans the network, and could
        # open a different radio than the one probed.
        argv += ["--uri", f"usb:{usb.bus}.{usb.dev}.{usb.iio_interface()}"]
    if cfg.closed_plant and cfg.device != "none":
        argv.append("--closed-plant")
    return argv


def check(cfg: Config) -> None:
    """Put the config through the runner's own argument check, so the
    closed-plant and carrier rules live in one place."""
    import run_oob_tx  # here, not at the top: it imports GNU Radio

    try:
        run_oob_tx.parse(runner_argv(cfg))
    except SystemExit as e:
        raise ConfigError(f"the runner refuses this config: {e}") from None


# --- USB radios ------------------------------------------------------------

_CTRL = struct.Struct("@BBHHHIP")  # struct usbdevfs_ctrltransfer
USBDEVFS_CONTROL = (3 << 30) | (_CTRL.size << 16) | (ord("U") << 8) | 0  # _IOWR('U', 0, ...)
USBDEVFS_RESET = (ord("U") << 8) | 20  # _IO('U', 20)


@dataclass(frozen=True)
class UsbDevice:
    sysfs: Path
    bus: int
    dev: int
    usb_id: tuple[str, str]

    @property
    def node(self) -> Path:
        return DEV_USB / f"{self.bus:03d}" / f"{self.dev:03d}"

    def __str__(self) -> str:
        return f"USB {':'.join(self.usb_id)} at {self.node}"

    def attachment(self) -> str:
        """Names this one stay on the bus. Replugging makes a new sysfs
        directory and takes a new device number."""
        return f"{self.sysfs.name} {self.dev} {os.stat(self.sysfs).st_ino}"

    def in_use(self) -> bool:
        """A program holds the radio: libusb claims an interface through
        usbfs, and sysfs shows usbfs as that interface's driver."""
        return any(os.path.basename(os.path.realpath(d)) == "usbfs"
                   for d in self.sysfs.glob(f"{self.sysfs.name}:*/driver"))

    def iio_interface(self) -> int:
        """The interface libiio talks to; its URI needs the number."""
        for name in self.sysfs.glob(f"{self.sysfs.name}:*/interface"):
            if _read(name) == "IIO":
                return int(_read(name.parent / "bInterfaceNumber") or "0", 16)
        raise ProbeError(f"{self} has no IIO interface: is it running Pluto firmware?")

    def fault(self) -> str | None:
        """Ask the radio itself for its device descriptor. None = it
        answered. Endpoint 0 needs no interface claim, so this does not
        disturb a flowgraph that is using the radio."""
        buf = ctypes.create_string_buffer(18)
        req = _CTRL.pack(0x80, 6, 0x0100, 0, len(buf), 1000, ctypes.addressof(buf))
        try:
            self._ioctl(USBDEVFS_CONTROL, req)
        except PermissionError:
            return f"no write access to {self}: is the udev rule installed, and the radio replugged since?"
        except OSError as e:
            return f"{self} does not answer: {e.strerror}"
        return None

    def reset(self) -> None:
        log(f"resetting {self}")
        try:
            self._ioctl(USBDEVFS_RESET, 0)
        except OSError as e:
            # Expected when the reset makes the radio enumerate again.
            log(f"reset returned: {e.strerror}")

    def _ioctl(self, request: int, arg) -> None:
        fd = os.open(self.node, os.O_RDWR | os.O_CLOEXEC)
        try:
            fcntl.ioctl(fd, request, arg)
        finally:
            os.close(fd)


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="ascii").strip()
    except (OSError, ValueError):
        return None  # unplugged between the listing and the read


def find_usb(device: str) -> UsbDevice | None:
    """The one attached radio of this kind. Two are refused: the driver
    would open whichever it saw first, and the operator's closed-plant
    statement is about one TX port."""
    found = []
    for d in sorted(SYSFS_USB.glob("*")):
        if (_read(d / "idVendor"), _read(d / "idProduct")) == USB_IDS[device]:
            bus, dev = _read(d / "busnum"), _read(d / "devnum")
            if bus and dev:
                found.append(UsbDevice(d, int(bus), int(dev), USB_IDS[device]))
    if len(found) > 1:
        raise ProbeError(f"{len(found)} {device} radios attached; leave only the configured one")
    return found[0] if found else None


def missing(device: str) -> str:
    return f"no {device} (USB {':'.join(USB_IDS[device])}) on the bus: check cable and power"


def probe_usb(device: str, *, reset: bool, wait_s: float) -> UsbDevice:
    deadline = time.monotonic() + wait_s
    while True:
        usb = find_usb(device)
        if usb is None:
            why = missing(device)
        else:
            why = usb.fault()
            if why is None:
                return usb
            if usb.in_use():
                raise ProbeError(f"{why}; another program holds it, so it was not reset")
            if reset and os.access(usb.node, os.W_OK):
                reset = False
                usb.reset()
                # It may come back under a new address, and needs time to,
                # however short a wait the caller asked for.
                deadline = time.monotonic() + WAIT_S
        if time.monotonic() >= deadline:
            raise ProbeError(why)
        time.sleep(POLL_S)


# --- LibreSDR (Ethernet) ---------------------------------------------------


def probe_net(uri: str, *, wait_s: float) -> str:
    """Ask the radio's iiod for its version: the same TCP service the
    flowgraph will use, so a silent iiod counts as unreachable even when
    the board still answers ping."""
    host, port = net_address(uri)
    deadline = time.monotonic() + wait_s
    while True:
        try:
            with socket.create_connection((host, port), timeout=NET_TIMEOUT_S) as s:
                s.sendall(b"VERSION\r\n")
                reply = s.recv(128)
            if re.match(rb"\d+\.\d+", reply):
                return f"iiod {reply.decode('ascii', 'replace').strip()} at {host}:{port}"
            why = f"unexpected reply {reply!r}"
        except OSError as e:
            why = str(e)
        if time.monotonic() >= deadline:
            raise ProbeError(f"no iiod at {host}:{port}: {why}")
        time.sleep(POLL_S)


# --- commands --------------------------------------------------------------


def probe(cfg: Config, *, reset: bool = True, wait_s: float = WAIT_S) -> UsbDevice | None:
    if cfg.device == "none":
        log("no radio configured (null sink)")
    elif cfg.device == "libresdr":
        log(f"libresdr: {probe_net(cfg.uri, wait_s=wait_s)}")
    else:
        usb = probe_usb(cfg.device, reset=reset, wait_s=wait_s)
        log(f"{cfg.device}: {usb} answers" + (", in use" if usb.in_use() else ""))
        return usb
    return None


def allow_launch(what: str) -> None:
    """Refuse an automatic restart that would key something other than what
    the operator started, or once too often.

    systemd keeps RUNTIME_DIRECTORY over an automatic restart and removes it
    when the unit stops or fails for good (RuntimeDirectoryPreserve=restart),
    so the file holds one line per launch since the last manual start.
    """
    directory = os.environ.get("RUNTIME_DIRECTORY")
    if not directory:
        return  # not under systemd: every launch is by hand
    path = Path(directory) / "launches"
    try:
        launches = path.read_text("utf-8").splitlines() if path.exists() else []
        if any(line != what for line in launches):
            raise ProbeError("the radio was unplugged or the config changed since the last manual "
                             "start; look at the plant, then stop and start the service")
        if len(launches) > MAX_RESTARTS:
            raise ProbeError(f"restarted {MAX_RESTARTS} times since the last manual start")
        path.write_text("".join(f"{line}\n" for line in [*launches, what]), "utf-8")
    except (OSError, ValueError) as e:
        raise ProbeError(f"cannot keep the launch record {path}: {e}") from None


def run(cfg: Config) -> None:
    check(cfg)  # before the radio is touched
    radio = ""
    if cfg.device in USB_IDS:
        usb = find_usb(cfg.device)
        if usb is None:
            raise ProbeError(missing(cfg.device))
        radio = usb.attachment()
    allow_launch(f"{cfg} {radio}")
    usb = probe(cfg, wait_s=0)
    if usb is not None:
        if usb.attachment() != radio:
            raise ProbeError("the radio left the bus during the check; start the service again")
        if usb.in_use():
            raise ProbeError(f"{usb} is in use by another program")
    argv = [sys.executable, RUNNER, *runner_argv(cfg, usb)]
    log("starting " + " ".join(argv[1:]))
    os.execv(sys.executable, argv)


def after_exit(path: str) -> None:
    """Reset a USB radio left by a flowgraph that did not end cleanly. A
    killed process never ran the driver's own shutdown, so the radio may
    still be in TX, and a wedged one would fail the restart too. systemd
    calls death by HUP, INT or TERM a success, so SERVICE_RESULT says
    nothing here; only an exit status does."""
    if (os.environ.get("EXIT_CODE") == "exited"
            and os.environ.get("EXIT_STATUS") in ("0", *NOTHING_RAN)):
        return
    try:
        cfg = load(path)
        usb = find_usb(cfg.device) if cfg.device in USB_IDS else None
    except (ConfigError, ProbeError) as e:
        log(f"no reset: {e}")
        return
    if usb is not None:
        if usb.in_use():
            log(f"no reset: another program holds {usb}")
        else:
            usb.reset()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=("run", "check", "probe", "after-exit"))
    ap.add_argument("--config", default=CONFIG)
    ap.add_argument("--no-reset", action="store_true", help="probe: never reset a USB radio")
    ap.add_argument("--wait", type=float, default=WAIT_S, metavar="SECONDS",
                    help="probe: how long the radio may take to turn up (default %(default)s)")
    a = ap.parse_args(argv)
    try:
        if a.command == "after-exit":
            after_exit(a.config)
            return 0
        cfg = load(a.config)
        if a.command == "run":
            run(cfg)
        elif a.command == "check":
            check(cfg)
            print(" ".join(runner_argv(cfg)))
        else:
            probe(cfg, reset=not a.no_reset, wait_s=a.wait)
    except ConfigError as e:
        log(f"config refused: {e}")
        return EXIT_CONFIG
    except ProbeError as e:
        log(f"radio check failed: {e}")
        return EXIT_UNAVAILABLE
    return 0


if __name__ == "__main__":
    sys.exit(main())
