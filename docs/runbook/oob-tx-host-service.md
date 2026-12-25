# OOB TX flowgraph as a host service (#37)

How to install and run the OOB TX flowgraph as a `systemd` service on the
Debian 13 host, with any radio of the supported set: HackRF One clone,
ADALM-Pluto (range-hacked) or LibreSDR. Which of them is the primary is the
G0.5 bench's decision, by the F4-1 level log. The service runs on the host
and not in a container (ADR-002 decision 6, r6 F6-9).

**Installing keys nothing.** The shipped config runs the null sink: no
radio, no RF. A radio transmits only after you write `closed_plant = true`
in the config *and* start the service by hand.

> **Not verified on hardware.** No radio has been attached to this service
> yet. See [what was and was not checked](#what-was-checked).

## The pieces

| In the repository (`flowgraphs/`) | On the host | What it does |
| --- | --- | --- |
| `host/oob-tx.service` | `/etc/systemd/system/` | the one unit, for every radio |
| `host/oob-tx.toml.example` | `/etc/oob/oob-tx.toml` | radio, address, sample rate, carrier, gain, closed-plant statement |
| `host/70-oob-tx.rules` | `/etc/udev/rules.d/` | gives the service user the HackRF One and ADALM-Pluto USB nodes |
| `host/oob-tx.sysusers.conf` | `/etc/sysusers.d/oob-tx.conf` | the unprivileged `oob-tx` user |
| `host/third-party/` | `/opt/oob/flowgraphs/host/third-party/` | licenses and notices of the software the install steps add |
| `oob_tx_service.py` | `/opt/oob/flowgraphs/` | config check, radio check, launch; also the canary's step |
| `run_oob_tx.py` | `/opt/oob/flowgraphs/` | the flowgraph the unit ends up running |

## Install

As root on the Debian 13 host, from a checkout of this repository at the
revision you mean to run:

```text
apt install gnuradio soapysdr-tools soapysdr-module-hackrf hackrf libiio-utils usbutils

mkdir -p /opt/oob && rm -rf /opt/oob/flowgraphs
git archive HEAD LICENSE flowgraphs | tar -x -C /opt/oob
cd /opt/oob/flowgraphs/host

# the user first: udev ignores a rule whose owner does not exist
install -D -m 0644 oob-tx.sysusers.conf /etc/sysusers.d/oob-tx.conf
systemd-sysusers
install -m 0644 70-oob-tx.rules /etc/udev/rules.d/
udevadm control --reload
install -m 0644 oob-tx.service /etc/systemd/system/
systemctl daemon-reload

# only on a first install: this overwrites the config
install -D -m 0644 oob-tx.toml.example /etc/oob/oob-tx.toml
```

Pluto and LibreSDR also need the SoapyPlutoSDR module, which Debian 13 does
not package:

```text
apt install git cmake make g++ pkg-config libsoapysdr-dev libiio-dev libad9361-dev libusb-1.0-0-dev
git clone https://github.com/pothosware/SoapyPlutoSDR && cd SoapyPlutoSDR
# release 0.2.4, by commit: a tag can move
git checkout --detach 0046115838a3c024e5f5869701c45a8d85060d6e
cmake -S . -B build && cmake --build build && cmake --install build
SoapySDRUtil --info | grep factories     # hackrf, plutosdr
```

### Third-party software

Oob ships none of these programs. You install them from Debian or from
upstream, under their own licenses. They run in the flowgraph's process or
as commands of their own, never in Oob's Rust binary (ADR-004 §1 and §2).
These are the builds this page was tested with:

| Component | Version tested | License | Upstream |
| --- | --- | --- | --- |
| GNU Radio, with gr-soapy | Debian `gnuradio` 3.10.12.0-1 | GPL-3.0-or-later | <https://github.com/gnuradio/gnuradio> |
| SoapySDR | Debian `soapysdr` 0.8.1-5 | BSL-1.0 | <https://github.com/pothosware/SoapySDR> |
| SoapyHackRF | Debian `soapyhackrf` 0.3.4-2 | MIT | <https://github.com/pothosware/SoapyHackRF> |
| libhackrf and the HackRF tools | Debian `hackrf` 2024.02.1-3 | GPL-2.0-or-later | <https://github.com/greatscottgadgets/hackrf> |
| libiio and its tools | Debian `libiio` 0.26-2 | LGPL-2.1-or-later | <https://github.com/analogdevicesinc/libiio> |
| libad9361 (SoapyPlutoSDR uses it) | Debian `libad9361-iio` 0.3-2 | LGPL-2.1-or-later | <https://github.com/analogdevicesinc/libad9361-iio> |
| usbutils (`lsusb`) | Debian `usbutils` 1:018-2 | GPL-2.0-only in part (`lsusb-t.c`), the rest of `lsusb` GPL-2.0-or-later | <https://github.com/gregkh/usbutils> |
| SoapyPlutoSDR | commit `0046115838a3c024e5f5869701c45a8d85060d6e` (0.2.4) | LGPL-2.1 | <https://github.com/pothosware/SoapyPlutoSDR> |

The license column names each project's main license; some files carry
others. The full texts and notices are in `flowgraphs/host/third-party/`,
which the install step puts in `/opt/oob/flowgraphs/host/third-party/`. Its
`README.md` also links the exact source of each Debian build.

Compare with what `apt` gave you:

```text
dpkg-query -W -f '${source:Package} ${source:Version}\n' gnuradio libsoapysdr0.8 \
    soapysdr0.8-module-hackrf hackrf libiio-utils libad9361-0 usbutils
```

If a version differs, update the table and the notices here in the same
change that moves the host to it.

Try it with the null sink:

```text
systemctl start oob-tx && systemctl status oob-tx
journalctl -u oob-tx -f
systemctl stop oob-tx
```

`systemctl enable` does nothing, on purpose. The unit has no `[Install]`
section, so a reboot or a power cut never brings a transmitter back by
itself. Start it by hand each time, after looking at the plant.

The seam endpoint's directory (`/run/oob`, group-owned by `oob-tx`, see
[the pull seam](../protocol/seam.md#transport)) comes with the `oob-mux`
deployment, which does not exist yet. Until then the flowgraph runs on its
own null packets.

## Seat and configure the radio

Stop the service before you edit `/etc/oob/oob-tx.toml`: a restart after a
failure reads the file again. Check an edit with

```text
python3 /opt/oob/flowgraphs/oob_tx_service.py check
```

| | HackRF One clone | ADALM-Pluto (range-hacked) | LibreSDR |
| --- | --- | --- | --- |
| Attached by | USB, straight to the host | USB, straight to the host (its data port) | Ethernet, on the isolated lab network, with a fixed address |
| Config | `device = "hackrf"` | `device = "pluto"` | `device = "libresdr"` and `uri = "ip:<address>"` |
| udev rule | yes, `1d50:6089` | yes, `0456:b673` | **optional, and none is shipped**: it is not a USB device here |
| Radio check | on the USB bus and answers a descriptor request | the same | its `iiod` answers a version request on TCP 30431 |
| If the check fails | one USB reset, then failure | one USB reset, then failure | failure; there is no USB reset, so check power, cable and address |
| Look at it yourself | `lsusb -d 1d50:6089`, `hackrf_info` | `lsusb -d 0456:b673`, `iio_info -S usb` | `iio_info -u ip:<address>` |
| Before first use | `gain` steps the TX VGA; the RF amp stays off | needs the AD9364 range hack at every hunt carrier | level is metered like the others |

- Replug a USB radio after installing the rule, or run `udevadm trigger`.
- The USB IDs come from the vendors' own rules:
  [libhackrf](https://github.com/greatscottgadgets/hackrf/blob/v2024.02.1/host/libhackrf/53-hackrf.rules.in)
  and
  [plutosdr-fw](https://github.com/analogdevicesinc/plutosdr-fw/blob/master/scripts/53-adi-plutosdr-usb.rules).
  A clone or a range-hacked Pluto should report the same ID; confirm with
  `lsusb`. If it does not, the rule and the check both need a change here.
- Attach only one radio of the configured USB kind. With two, the check
  fails rather than guess which TX port you terminated.
- `sample_rate` must be a multiple of the 1.024 MHz symbol rate.
- The file belongs to this host. `oob-dac` does not store it or back it up;
  see [configuration layers](../architecture/runtime-architecture.md#configuration-layers).

## First key on a new TX path

These steps are for every new radio, cable, amplifier or carrier. AGENTS.md
§7 binds all of them.

1. **Dummy load first.** Put the TX port into the 75 Ω dummy load or the
   terminated loopback. Nothing else is connected: no plant, no boxes.
2. **Commit the level log before the first key.** Under `lab/captures/`:
   radio, carrier, `gain`, what is fitted between the port and the load,
   and the level you expect.
3. Set `device`, keep `gain = 0.0`, and add `closed_plant = true`. That line
   is your statement that step 1 is true. The service cannot check it.
4. `systemctl start oob-tx`. Meter the level at the load, step the gain up
   if the plan needs it, and add each reading to the log.
5. Commit the metered log.
6. **Leakage sweep, before the plant is connected.** With the carrier still
   going into the load, sweep the radio, the cables and every connector.
   Log the result and commit it. Anything that radiates gets shut down.
7. `systemctl stop oob-tx`. Only now can the plant be connected.

Take `closed_plant = true` out again whenever you change the radio or its
cabling. Without it an RF device is refused on every start, including an
automatic restart.

If the flowgraph dies or is killed, treat the radio as still transmitting
until you have looked at the load or unplugged it. The unit resets a USB
radio after an unclean end, but that has not been seen to silence one, and
nothing resets a LibreSDR.

## When it stops

| What you see | Meaning | Restarted? |
| --- | --- | --- |
| `inactive` after a stop | the run's `RESULT` was `PASS` | no |
| `failed`, status 1 after a stop | the run's `RESULT` was `FAIL`; the line in the journal says why. "Endpoint never connected" is normal while there is no `oob-mux` endpoint | no |
| status 78 | the config is refused: no closed-plant statement, a bad carrier, an unknown key | no; fix the file |
| status 2 | GNU Radio is not installed for `/usr/bin/python3` | no |
| status 69 | the radio is missing, silent, or used by another program | yes |
| status 1, or killed by a signal, while running | the radio could not be opened, or stopped taking samples for 10 s, or the process died | yes |

A restart waits 5 s and goes through the config and radio checks again.
After five starts within ten minutes the unit stays `failed`. When you have
found the cause: `systemctl reset-failed oob-tx`, then start it.

Losing the seam endpoint is not a failure. The flowgraph fills with nulls
and picks the endpoint up again when it returns (ADR-002).

## The restart canary's step

```text
runuser -u oob-tx -- python3 /opt/oob/flowgraphs/oob_tx_service.py probe
```

It reads the same config, checks the configured radio as in the table
above, and exits 0 or 69 (78 if the config is unreadable). It opens no RF
path and starts nothing. `--no-reset` only looks.

- **It is safe while the flowgraph runs.** The USB check does not claim the
  radio. A radio that another program holds is never reset: if it has died,
  the flowgraph's own watchdog ends the run and the unit recovers it.
- **A radio that is missing from the bus cannot be reset**, because there is
  no device to send the reset to. The check waits 20 s for it, then fails.
- With `device = "none"` it exits 0 without checking anything.
- For restarts since the last manual start, read
  `systemctl show -P NRestarts oob-tx`.

**Wiring is pending.** No canary runner exists yet (the nightly canary is
post-M1, and F6-8 decides its lab runner). Whoever builds it calls this step
after a container restart (r4 F4-7).

## What was checked

On 2026-12-25, in a Debian 13 container (arm64, systemd 257, GNU Radio
3.10.12, Python 3.13), **with no radio**: the install steps above; the null
sink running as `oob-tx`; the refusal with no closed-plant statement; five
bounded restarts with the radio absent; withdrawing the statement between
two restarts; restart after `kill -9`; the USB descriptor request and the
rule's syntax against the virtual USB root hub; a real `iiod` answering the
LibreSDR check; and the watchdog on the real flowgraph with a sink that
stops, crashes, blocks for ever or runs away.

**Not checked, and to be done at the bench:**

- any of this on a real Debian 13 host, or on amd64
- a real HackRF One, Pluto or LibreSDR: detection, permissions, launch
- a USB reset of a real radio, whether it comes back, and whether it stops
  the transmitter
- how each driver really fails when its radio is unplugged; the watchdog's
  two signs come from reading the driver source
- any RF at all

## What broke while building it

- *The refusal looped.* The first plan ran the checks in `ExecStartPre=`.
  systemd applies `RestartPreventExitStatus=` only to the main process, so a
  refused config would have been retried. The checks now run in the main
  process, which reports ready to systemd just before it becomes the
  flowgraph.
- *An open-ended run could not fail.* `run_oob_tx.py` noticed a stall only
  when it was told to stop, so a dead radio would have left the unit
  `active` for ever. `--watchdog` ends the run, and the restart policy has
  something to act on.
- *A dead Pluto can look too fast, not stalled.* SoapyPlutoSDR drops the
  samples of a failed write and accepts more, so the watchdog also ends a
  run that gets ahead of the carrier.
- *"The Pluto" could have been another radio.* Without an address,
  SoapyPlutoSDR also searches the network and might open a LibreSDR there.
  The launch now passes the USB address of the radio it checked.
- *`/etc/sysusers.d` was missing* on a minimal Debian 13, so the user was
  never created and udev ignored the rules. Hence `install -D`, and the user
  before the rules.
