"""The OOB TX host service (#37): config, radio check, launch, host files.

Stdlib only and no hardware: USB radios are a fake sysfs tree plus a patched
ioctl, the LibreSDR is a local TCP server, and exec is patched out. What
this cannot show is a real radio answering or resetting; that is a bench
check (docs/runbook/oob-tx-host-service.md).
"""

from __future__ import annotations

import configparser
import contextlib
import errno
import io
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
FG = os.path.dirname(HERE)
sys.path.insert(0, FG)

import oob_tx_service as svc  # noqa: E402
import run_oob_tx  # noqa: E402

HOST = Path(FG) / "host"
EXAMPLE = HOST / "oob-tx.toml.example"
RF = {"hackrf": 'device = "hackrf"', "pluto": 'device = "pluto"',
      "libresdr": 'device = "libresdr"\nuri = "ip:192.0.2.10"'}


class FakeUsb:
    """A sysfs tree and /dev/bus/usb whose radios answer, or do not."""

    def __init__(self, root: Path) -> None:
        self.sysfs, self.dev = root / "sys", root / "dev"
        self.sysfs.mkdir()
        self.resets: list[Path] = []
        self.silent: set[Path] = set()
        self.denied = False
        self.on_reset = lambda: None

    def plug(self, port: str, usb_id: tuple[str, str], devnum: int,
             silent: bool = False, held: int | None = None, iio: int | None = None) -> Path:
        d = self.sysfs / port
        d.mkdir()
        for name, value in (("idVendor", usb_id[0]), ("idProduct", usb_id[1]),
                            ("busnum", "1"), ("devnum", str(devnum))):
            (d / name).write_text(value + "\n")
        for n in range(max(iio or 0, held or 0) + 1):
            i = d / f"{port}:1.{n}"
            i.mkdir()
            (i / "bInterfaceNumber").write_text(f"{n:02x}\n")
            (i / "interface").write_text("IIO\n" if n == iio else "other\n")
        if held is not None:
            drv = self.sysfs.parent / "drivers" / "usbfs"
            drv.mkdir(parents=True, exist_ok=True)
            (d / f"{port}:1.{held}" / "driver").symlink_to(drv)
        node = self.dev / "001" / f"{devnum:03d}"
        node.parent.mkdir(parents=True, exist_ok=True)
        node.touch()
        if silent:
            self.silent.add(node)
        return node

    def unplug(self, port: str) -> None:
        shutil.rmtree(self.sysfs / port)

    def ioctl(self, usb: svc.UsbDevice, request: int, arg) -> None:
        if self.denied:
            raise PermissionError(errno.EACCES, "Permission denied")
        if request == svc.USBDEVFS_RESET:
            self.resets.append(usb.node)
            self.on_reset()
            return
        # The only other request ever sent: GET_DESCRIPTOR(device), IN, with
        # a time limit. Anything else could disturb a live carrier.
        assert request == svc.USBDEVFS_CONTROL, hex(request)
        *setup, timeout_ms, _data = svc._CTRL.unpack(arg)
        assert setup == [0x80, 6, 0x0100, 0, 18], setup
        assert 0 < timeout_ms <= 5000, timeout_ms
        if usb.node in self.silent:
            raise OSError(errno.ETIMEDOUT, "Connection timed out")


class Base(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.usb = FakeUsb(self.tmp)
        self.now = 0.0
        self.log: list[str] = []
        self.patch(svc, "SYSFS_USB", self.usb.sysfs)
        self.patch(svc, "DEV_USB", self.usb.dev)
        self.patch(svc.UsbDevice, "_ioctl", lambda dev, req, arg: self.usb.ioctl(dev, req, arg))
        self.patch(svc, "time", mock.Mock(monotonic=lambda: self.now, sleep=self.sleep))
        self.patch(svc, "log", self.log.append)
        self.execv = self.patch(svc.os, "execv", mock.Mock())
        self.patch(svc.os, "environ", {})
        self.signals = self.patch(svc, "stop_signals", mock.Mock())

    def patch(self, target, name, value):
        p = mock.patch.object(target, name, value)
        p.start()
        self.addCleanup(p.stop)
        return value

    def sleep(self, s: float) -> None:
        self.now += s

    def config(self, text: str) -> str:
        path = self.tmp / "oob-tx.toml"
        path.write_text(text, encoding="utf-8")
        return str(path)

    def main(self, command: str, text: str, *argv: str) -> int:
        with contextlib.redirect_stdout(io.StringIO()) as self.out:
            return svc.main([command, "--config", self.config(text), *argv])

    def launched(self) -> list[str]:
        self.execv.assert_called_once()
        return self.execv.call_args.args[1][2:]


class ClosedPlant(Base):
    """AGENTS.md §7: only the operator's config line can key a radio."""

    def test_the_shipped_example_is_the_null_sink(self) -> None:
        self.assertEqual(self.main("run", EXAMPLE.read_text("utf-8")), 0)
        argv = self.launched()
        a = run_oob_tx.parse(argv)
        self.assertEqual((a.sink, a.gain), ("null", 0.0))
        self.assertNotIn("--closed-plant", argv)

    def test_an_rf_device_alone_is_refused_before_the_radio_is_touched(self) -> None:
        self.usb.plug("1-1", svc.USB_IDS["hackrf"], 5, silent=True)
        self.patch(svc, "probe", mock.Mock())
        example = EXAMPLE.read_text("utf-8")
        for device, line in RF.items():
            for text in (line, line + "\nclosed_plant = false",
                         example.replace('device = "none"', line)):
                with self.subTest(device=device, text=text):
                    self.assertEqual(self.main("run", text), svc.EXIT_CONFIG)
                    self.assertEqual(self.main("check", text), svc.EXIT_CONFIG)
        svc.probe.assert_not_called()
        self.execv.assert_not_called()
        self.assertTrue(all("--closed-plant" in m for m in self.log), self.log)

    def test_only_a_toml_true_counts_as_the_statement(self) -> None:
        for value in ('"true"', '"yes"', "1", '"false"'):
            text = RF["hackrf"] + f"\nclosed_plant = {value}"
            self.assertEqual(self.main("run", text), svc.EXIT_CONFIG, value)
        for typo in ("closed-plant = true", "[radio]\nclosed_plant = true"):
            self.assertEqual(self.main("run", RF["hackrf"] + "\n" + typo), svc.EXIT_CONFIG, typo)
        self.execv.assert_not_called()

    def test_the_environment_cannot_make_the_statement(self) -> None:
        svc.os.environ.update({"CLOSED_PLANT": "1", "closed_plant": "true",
                               "OOB_TX_CLOSED_PLANT": "true"})
        self.assertEqual(self.main("run", RF["hackrf"]), svc.EXIT_CONFIG)

    def test_the_statement_reaches_the_runner(self) -> None:
        self.usb.plug("1-1", svc.USB_IDS["hackrf"], 5)
        self.assertEqual(self.main("run", RF["hackrf"] + "\nclosed_plant = true"), 0)
        a = run_oob_tx.parse(self.launched())
        self.assertEqual((a.sink, a.closed_plant, a.gain), ("hackrf", True, 0.0))

    def test_withdrawing_it_refuses_the_next_start_after_a_failed_probe(self) -> None:
        text = RF["hackrf"] + "\nclosed_plant = true"
        self.assertEqual(self.main("run", text), svc.EXIT_UNAVAILABLE)  # radio missing
        self.usb.plug("1-1", svc.USB_IDS["hackrf"], 5)
        self.assertEqual(self.main("run", RF["hackrf"]), svc.EXIT_CONFIG)
        self.execv.assert_not_called()

    def test_probe_needs_no_statement_and_starts_nothing(self) -> None:
        self.usb.plug("1-1", svc.USB_IDS["hackrf"], 5)
        self.assertEqual(self.main("probe", RF["hackrf"]), 0)
        self.execv.assert_not_called()


class ConfigFile(Base):
    def test_values_reach_the_runner(self) -> None:
        text = ('device = "none"\nsample_rate = 8192000\nfreq_mhz = 75.25\n'
                'gain = 3\nsocket = "/tmp/s.sock"')
        self.assertEqual(self.main("run", text), 0)
        a = run_oob_tx.parse(self.launched())
        self.assertEqual(a.sps * a.symbol_rate, 8192000)
        self.assertEqual((a.freq_mhz, a.gain, a.socket), (75.25, 3.0, "/tmp/s.sock"))
        # an open-ended run that notices a dead radio and tolerates nulls
        self.assertEqual((a.duration, a.watchdog, a.allow_underruns), (0.0, svc.WATCHDOG_S, True))
        self.assertTrue(5 <= svc.WATCHDOG_S <= 30, svc.WATCHDOG_S)

    def test_defaults_are_the_runners(self) -> None:
        self.assertEqual(self.main("run", 'device = "none"'), 0)
        a, d = run_oob_tx.parse(self.launched()), run_oob_tx.parse([])
        self.assertEqual((a.freq_mhz, a.socket, a.sps, a.gain), (d.freq_mhz, d.socket, d.sps, d.gain))

    def test_refused(self) -> None:
        none = 'device = "none"\n'
        for text in (
            "", 'device = "b210"', "device = 3", "not toml", none + "gian = 3",
            none + "freq_mhz = 200.0", none + "freq_mhz = nan", none + "gain = inf",
            none + "sample_rate = 4000000", none + "sample_rate = 1024000",
            none + "sample_rate = 0", none + "sample_rate = 4096000.0", none + "gain = true",
            'device = "libresdr"', 'device = "libresdr"\nuri = "usb:1.2.3"',
            'device = "libresdr"\nuri = "ip:192.0.2.1,driver=hackrf"',
            'device = "libresdr"\nuri = "ip:192.0.2.1:99999"',
            'device = "pluto"\nuri = "ip:192.168.2.1"',
        ):
            with self.subTest(text=text):
                self.assertEqual(self.main("check", text), svc.EXIT_CONFIG)
        self.assertEqual(svc.main(["run", "--config", str(self.tmp / "none.toml")]), svc.EXIT_CONFIG)
        self.execv.assert_not_called()


class UsbProbe(Base):
    ID = svc.USB_IDS["hackrf"]
    TEXT = RF["hackrf"] + "\nclosed_plant = true"

    def test_missing_radio_waits_then_fails(self) -> None:
        self.usb.plug("1-9", ("1d6b", "0002"), 1)
        self.assertEqual(self.main("probe", self.TEXT, "--wait", "5"), svc.EXIT_UNAVAILABLE)
        self.assertAlmostEqual(self.now, 5.0, delta=svc.POLL_S)
        self.assertIn("no hackrf (USB 1d50:6089)", self.log[-1])
        self.assertEqual(self.usb.resets, [])

    def test_radio_that_turns_up_late(self) -> None:
        def sleep(s: float) -> None:
            self.now += s
            if self.now == 3.0:
                self.usb.plug("1-1", self.ID, 5)
        svc.time.sleep = sleep
        self.assertEqual(self.main("probe", self.TEXT), 0)

    def test_silent_radio_is_reset_and_found_at_its_new_address(self) -> None:
        old = self.usb.plug("1-1", self.ID, 5, silent=True)

        def on_reset() -> None:
            self.usb.unplug("1-1")
            self.usb.plug("1-1", self.ID, 6)
        self.usb.on_reset = on_reset
        self.assertEqual(self.main("probe", self.TEXT, "--wait", "0"), 0)
        self.assertEqual(self.usb.resets, [old])
        self.assertIn("001/006", self.log[-1])

    def test_radio_that_stays_silent_is_reset_once_then_fails(self) -> None:
        self.usb.plug("1-1", self.ID, 5, silent=True)
        self.assertEqual(self.main("probe", self.TEXT), svc.EXIT_UNAVAILABLE)
        self.assertEqual(len(self.usb.resets), 1)
        self.assertIn("does not answer", self.log[-1])

    def test_no_reset_option(self) -> None:
        self.usb.plug("1-1", self.ID, 5, silent=True)
        self.assertEqual(self.main("probe", self.TEXT, "--no-reset"), svc.EXIT_UNAVAILABLE)
        self.assertEqual(self.usb.resets, [])

    def test_a_radio_in_use_is_never_reset(self) -> None:
        # The canary may run while the flowgraph has the radio. libiio holds
        # a later interface of the Pluto, not the first.
        self.usb.plug("1-1", self.ID, 5, held=2)
        self.assertEqual(self.main("probe", self.TEXT), 0)
        self.assertIn("in use", self.log[-1])
        self.usb.silent.add(self.usb.dev / "001" / "005")
        self.assertEqual(self.main("probe", self.TEXT), svc.EXIT_UNAVAILABLE)
        self.assertEqual(self.usb.resets, [])

    def test_no_second_flowgraph_on_a_radio_in_use(self) -> None:
        self.usb.plug("1-1", self.ID, 5, held=0)
        self.assertEqual(self.main("run", self.TEXT), svc.EXIT_UNAVAILABLE)
        self.execv.assert_not_called()

    def test_two_radios_of_a_kind_are_refused(self) -> None:
        self.usb.plug("1-1", self.ID, 5)
        self.usb.plug("1-2", self.ID, 6)
        self.assertEqual(self.main("run", self.TEXT), svc.EXIT_UNAVAILABLE)
        self.assertIn("2 hackrf radios", self.log[-1])
        self.execv.assert_not_called()

    def test_no_write_access_names_the_udev_rule(self) -> None:
        self.usb.plug("1-1", self.ID, 5)
        self.usb.denied = True
        self.patch(svc.os, "access", lambda *a: False)
        self.assertEqual(self.main("probe", self.TEXT), svc.EXIT_UNAVAILABLE)
        self.assertIn("udev rule", self.log[-1])

    def test_pluto_is_pinned_to_the_radio_the_probe_found(self) -> None:
        self.usb.plug("1-1", svc.USB_IDS["pluto"], 12, iio=5)
        self.assertEqual(self.main("run", RF["pluto"] + "\nclosed_plant = true"), 0)
        a = run_oob_tx.parse(self.launched())
        self.assertEqual(run_oob_tx.soapy_device(a), "driver=plutosdr,uri=usb:1.12.5")

    def test_pluto_without_an_iio_interface_is_not_launched(self) -> None:
        self.usb.plug("1-1", svc.USB_IDS["pluto"], 12)
        self.assertEqual(self.main("run", RF["pluto"] + "\nclosed_plant = true"),
                         svc.EXIT_UNAVAILABLE)
        self.execv.assert_not_called()


class UsbIoctl(unittest.TestCase):
    """The real ioctl path, as far as it goes without a USB device."""

    def test_request_numbers_match_the_kernel_header(self) -> None:
        # include/uapi/linux/usbdevice_fs.h on a 64-bit host
        self.assertEqual(svc._CTRL.size, 24)
        self.assertEqual(svc.USBDEVFS_CONTROL, 0xC0185500)
        self.assertEqual(svc.USBDEVFS_RESET, 0x5514)

    def test_a_node_that_is_no_usb_device_is_a_fault(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            node = Path(d) / "001" / "005"
            node.parent.mkdir()
            node.touch()
            usb = svc.UsbDevice(Path(d), 1, 5, svc.USB_IDS["hackrf"])
            with mock.patch.object(svc, "DEV_USB", Path(d)):
                self.assertIn("does not answer", usb.fault())
                with contextlib.redirect_stderr(io.StringIO()) as err:
                    usb.reset()  # logs, never raises
        self.assertIn("reset returned", err.getvalue())


class NetProbe(Base):
    """LibreSDR: iiod answers, stays silent, or is not there."""

    def serve(self, reply: bytes | None) -> int:
        srv = socket.create_server(("127.0.0.1", 0))
        self.addCleanup(srv.close)
        self.requests: list[bytes] = []

        def loop() -> None:
            with contextlib.suppress(OSError):
                while True:
                    conn, _ = srv.accept()
                    with conn:
                        self.requests.append(conn.recv(64))
                        if reply is not None:
                            conn.sendall(reply)
        threading.Thread(target=loop, daemon=True).start()
        return srv.getsockname()[1]

    def text(self, port: int) -> str:
        return f'device = "libresdr"\nuri = "ip:127.0.0.1:{port}"\nclosed_plant = true'

    def test_iiod_that_answers(self) -> None:
        port = self.serve(b"0.26.a0eca0d\n")
        self.assertEqual(self.main("probe", self.text(port)), 0)
        self.assertEqual(self.requests, [b"VERSION\r\n"])
        self.assertIn("iiod 0.26.a0eca0d", self.log[-1])
        self.assertEqual(self.main("run", self.text(port)), 0)
        a = run_oob_tx.parse(self.launched())
        self.assertEqual((a.sink, a.uri, a.closed_plant), ("pluto", f"ip:127.0.0.1:{port}", True))

    def test_an_iiod_that_hangs_does_not_hang_the_check(self) -> None:
        # Accepts, reads, and never answers or closes.
        with socket.create_server(("127.0.0.1", 0)) as srv, \
                mock.patch.object(svc, "NET_TIMEOUT_S", 0.2):
            port = srv.getsockname()[1]
            done: list[int] = []
            t = threading.Thread(target=lambda: done.append(self.main("run", self.text(port))),
                                 daemon=True)
            t.start()
            t.join(10)
            self.assertEqual(done, [svc.EXIT_UNAVAILABLE])
        self.assertTrue(0 < svc.NET_TIMEOUT_S <= 10)

    def test_a_port_that_accepts_but_is_not_iiod(self) -> None:
        for reply in (None, b"SSH-2.0-dropbear\r\n"):
            port = self.serve(reply)
            self.assertEqual(self.main("run", self.text(port), "--wait", "1"), svc.EXIT_UNAVAILABLE)
            self.assertIn("no iiod", self.log[-1])
        self.execv.assert_not_called()

    def test_a_launch_does_not_wait_for_the_radio(self) -> None:
        with socket.create_server(("127.0.0.1", 0)) as s:
            port = s.getsockname()[1]
        self.assertEqual(self.main("run", self.text(port)), svc.EXIT_UNAVAILABLE)
        self.assertEqual(self.now, 0.0)

    def test_unreachable_never_resets_anything(self) -> None:
        with socket.create_server(("127.0.0.1", 0)) as s:
            port = s.getsockname()[1]
        self.usb.plug("1-1", svc.USB_IDS["pluto"], 5, silent=True)
        self.assertEqual(self.main("probe", self.text(port)), svc.EXIT_UNAVAILABLE)
        self.assertEqual(self.usb.resets, [])

    def test_default_port_is_iiods(self) -> None:
        self.assertEqual(svc.net_address("ip:libre.lab"), ("libre.lab", 30431))


class Launch(Base):
    """What a start may key. Only a person starts the unit (R208-Q1)."""

    TEXT = UsbProbe.TEXT

    def test_a_radio_plugged_in_later_is_never_keyed(self) -> None:
        self.assertEqual(self.main("run", self.TEXT), svc.EXIT_UNAVAILABLE)
        self.assertEqual(self.now, 0.0)  # it was not waited for
        self.execv.assert_not_called()

    def test_a_radio_that_returns_from_a_reset_as_new_is_not_keyed(self) -> None:
        # Whether it was the reset or a hand on the cable cannot be told.
        self.usb.plug("1-1", svc.USB_IDS["hackrf"], 5, silent=True)

        def on_reset() -> None:
            self.usb.unplug("1-1")
            self.usb.plug("1-1", svc.USB_IDS["hackrf"], 6)
        self.usb.on_reset = on_reset
        self.assertEqual(self.main("run", self.TEXT), svc.EXIT_UNAVAILABLE)
        self.execv.assert_not_called()

    def test_a_radio_that_answers_after_a_reset_is_keyed(self) -> None:
        self.usb.plug("1-1", svc.USB_IDS["hackrf"], 5, silent=True)
        self.usb.on_reset = self.usb.silent.clear
        self.assertEqual(self.main("run", self.TEXT), 0)
        self.execv.assert_called_once()

    def test_signals_are_ready_before_anything_else_and_held_over_the_exec(self) -> None:
        self.signals.default.side_effect = lambda: self.execv.assert_not_called()
        self.execv.side_effect = lambda *_: self.signals.hold.assert_called_once()
        self.main("run", 'device = "none"')
        self.execv.assert_called_once()
        self.signals.default.assert_called_once()

    def test_run_becomes_the_runner(self) -> None:
        self.main("run", 'device = "none"')
        exe, argv = self.execv.call_args.args
        self.assertEqual((exe, argv[0], argv[1]),
                         (sys.executable, sys.executable, os.path.join(FG, "run_oob_tx.py")))


class AfterExit(Base):
    TEXT = RF["hackrf"] + "\nclosed_plant = true"

    def after(self, text: str, EXIT_CODE: str = "exited", **env: str) -> int:
        env["EXIT_CODE"] = EXIT_CODE
        svc.os.environ.clear()
        svc.os.environ.update(env)
        before = len(self.usb.resets)
        self.assertEqual(self.main("after-exit", text), 0)
        self.execv.assert_not_called()  # it never starts anything
        return len(self.usb.resets) - before

    def test_only_an_unclean_end_resets_the_radio(self) -> None:
        self.usb.plug("1-1", svc.USB_IDS["hackrf"], 5)
        self.assertEqual(self.after(self.TEXT, SERVICE_RESULT="success", EXIT_STATUS="0"), 0)
        # R208-Q2: systemd calls death by HUP, INT or TERM a success
        for result, code, status in (
            ("success", "killed", "HUP"), ("success", "killed", "TERM"),
            ("signal", "killed", "KILL"), ("signal", "killed", "ALRM"),
            ("timeout", "killed", "KILL"), ("core-dump", "dumped", "SEGV"),
            ("exit-code", "exited", "1"), ("exit-code", "exited", "4"),
        ):
            self.assertEqual(self.after(self.TEXT, SERVICE_RESULT=result, EXIT_CODE=code,
                                        EXIT_STATUS=status), 1, (result, status))
        for status in svc.NOTHING_RAN:
            self.assertEqual(self.after(self.TEXT, SERVICE_RESULT="exit-code", EXIT_STATUS=status), 0)

    def test_leaves_everything_else_alone(self) -> None:
        env = {"SERVICE_RESULT": "signal", "EXIT_CODE": "killed", "EXIT_STATUS": "KILL"}
        self.assertEqual(self.after(self.TEXT, **env), 0)  # not attached
        self.usb.plug("1-1", svc.USB_IDS["hackrf"], 5, held=0)
        self.assertEqual(self.after(self.TEXT, **env), 0)
        for text in ('device = "none"', RF["libresdr"], "broken"):
            self.assertEqual(self.after(text, **env), 0, text)


class HostFiles(unittest.TestCase):
    """The unit, the udev rules and the user agree with each other and with
    the script, and none of them can key a radio."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.unit_text = (HOST / "oob-tx.service").read_text("utf-8")
        settings = [ln for ln in cls.unit_text.splitlines() if not ln.startswith("#")]
        cls.exec_lines = [ln for ln in settings if ln.startswith("Exec")]
        cls.unit = configparser.RawConfigParser(strict=False)
        cls.unit.optionxform = str
        cls.unit.read_string(cls.unit_text)
        cls.service = cls.unit["Service"]
        cls.rules = [ln for ln in (HOST / "72-oob-tx.rules").read_text("utf-8").splitlines()
                     if ln and not ln.startswith("#")]

    def test_the_unit_states_nothing_about_the_plant_and_never_autostarts(self) -> None:
        settings = [ln for ln in self.unit_text.splitlines() if not ln.startswith("#")]
        self.assertNotRegex("\n".join(settings), r"(?i)closed.?plant")
        self.assertNotIn("Install", self.unit)
        self.assertNotRegex("\n".join(self.rules), r"SYSTEMD_WANTS|RUN")

    def test_the_unit_runs_this_script_unprivileged(self) -> None:
        self.assertEqual(self.service["User"], "oob-tx")
        cmd = self.service["ExecStart"].split()
        self.assertEqual(cmd, ["/usr/bin/env", "--block-signal=HUP,INT,TERM", "/usr/bin/python3",
                               "/opt/oob/flowgraphs/oob_tx_service.py", "run"])
        # The start uses up its mark before anything else can refuse; the end
        # removes one before the script, which could fail (R208-A7).
        self.assertEqual(self.exec_lines, [
            "ExecStartPre=+/usr/bin/rm /run/oob-tx.armed",
            f"ExecStart={self.service['ExecStart']}",
            "ExecStopPost=+/usr/bin/rm -f /run/oob-tx.armed",
            " ".join(["ExecStopPost=" + cmd[2], cmd[3], "after-exit"])])
        self.assertTrue((Path(FG) / Path(cmd[-2]).name).is_file())

    # The rm clears the mark of a start that failed too early to use it up
    # (R208-Q14). Without --no-block, systemctl waits for the start's end, so
    # the rm cannot come first.
    START = "touch /run/oob-tx.armed && systemctl start oob-tx; rm -f /run/oob-tx.armed"

    def test_every_start_command_clears_the_mark_afterwards(self) -> None:
        repo = Path(FG).parent
        paths = [p for top in (repo / "docs", Path(FG)) for p in top.rglob("*")
                 if p.suffix in (".md", ".service", ".example")]
        texts = {p: p.read_text("utf-8") for p in paths}
        self.assertTrue(any(self.START in t for t in texts.values()))
        for path, text in texts.items():
            self.assertNotRegex(text.replace(self.START, ""),
                                r"touch /run/oob-tx|systemctl start (-\S+ )*oob-tx", path)

    def test_nothing_but_a_person_starts_the_unit(self) -> None:
        # Marshal's ruling of 2026-12-25 (#37): never by itself
        self.assertEqual(re.findall(r"(?m)^\s*Restart\w*=.*", self.unit_text), ["Restart=no"])
        self.assertEqual(set(self.unit.sections()), {"Unit", "Service"})
        # ... and not by a tool's `systemctl restart` (R208-A7)
        self.assertEqual(self.unit["Unit"]["AssertPathExists"], "/run/oob-tx.armed")
        self.assertIn(self.START, self.unit["Unit"]["Description"])
        # a start that this limit refused would leave its mark behind
        self.assertEqual(self.unit["Unit"]["StartLimitIntervalSec"], "0")
        # no OnFailure=, Upholds= and the like, which could name this unit
        self.assertEqual(set(self.unit["Unit"]), {"Description", "After", "AssertPathExists",
                                                  "StartLimitIntervalSec"})
        # and no timer, socket, drop-in or script next to it
        self.assertEqual({p.name for p in HOST.iterdir()},
                         {"oob-tx.service", "72-oob-tx.rules", "oob-tx.sysusers.conf",
                          "oob-tx.toml.example", "third-party"})
        others = [p for p in HOST.rglob("*") if p.is_file() and p.name != "oob-tx.service"]
        for path in [*others, Path(svc.__file__), Path(svc.RUNNER)]:
            self.assertNotRegex(path.read_text("utf-8"), r"systemctl (re)?start|oob-tx\.armed|SYSTEMD_WANTS", path)

    def test_systemd_waits_for_the_open_radio_and_no_longer(self) -> None:
        self.assertEqual(self.service["Type"], "notify")
        self.assertLess(svc.WAIT_S + run_oob_tx.OPEN_S, int(self.service["TimeoutStartSec"]))
        self.assertLess(run_oob_tx.TEARDOWN_S, int(self.service["TimeoutStopSec"]))

    def test_the_sandbox_lets_the_radios_through(self) -> None:
        self.assertEqual(self.service["DevicePolicy"], "closed")
        self.assertEqual(self.service["DeviceAllow"], "char-usb_device rw")
        # the seam; a LibreSDR by either protocol; libusb's hotplug
        self.assertEqual(set(self.service["RestrictAddressFamilies"].split()),
                         {"AF_UNIX", "AF_INET", "AF_INET6", "AF_NETLINK"})

    def test_udev_rules_cover_the_ids_the_probe_looks_for(self) -> None:
        ids = {(re.search(r'ATTR\{idVendor\}=="(\w+)"', r)[1],
                re.search(r'ATTR\{idProduct\}=="(\w+)"', r)[1]) for r in self.rules}
        self.assertEqual(ids, set(svc.USB_IDS.values()))
        for r in self.rules:
            self.assertIn('ENV{DEVTYPE}=="usb_device"', r)
            # R208-Q4: nobody else, whatever Debian's later rules say
            self.assertIn(f'OWNER:="{self.service["User"]}"', r)
            self.assertIn('MODE:="0600"', r)
            self.assertIn('TAG-="uaccess"', r)

    def test_the_rules_sort_where_the_uaccess_tag_can_be_taken_off(self) -> None:
        name, = (p.name for p in HOST.glob("*.rules"))
        self.assertTrue("70-uaccess.rules" < name < "73-seat-late.rules", name)

    def test_sysusers_creates_the_units_user(self) -> None:
        lines = (HOST / "oob-tx.sysusers.conf").read_text("utf-8").splitlines()
        user = [ln.split() for ln in lines if ln.startswith("u ")]
        self.assertEqual([u[1] for u in user], [self.service["User"]])
        self.assertEqual(user[0][-1], self.service["WorkingDirectory"])

    @unittest.skipUnless(shutil.which("systemd-analyze"), "no systemd here")
    def test_systemd_accepts_the_unit(self) -> None:
        r = subprocess.run(["systemd-analyze", "verify", "--man=no", "--recursive-errors=no",
                            str(HOST / "oob-tx.service")], capture_output=True, text=True)
        self.assertEqual((r.returncode, "oob-tx.service" in r.stderr), (0, False), r.stderr)

    @unittest.skipUnless(shutil.which("udevadm"), "no udev here")
    def test_udev_accepts_the_rules(self) -> None:
        r = subprocess.run(["udevadm", "verify", "--resolve-names=never", "--no-style",
                            str(HOST / "72-oob-tx.rules")], capture_output=True, text=True)
        if "unrecognized" in r.stderr or "Unknown command" in r.stderr:
            self.skipTest("this udevadm has no verify")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
