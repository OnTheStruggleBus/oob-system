# OOB TX flowgraph as a host service (#37)

How to install and run the OOB TX flowgraph as a `systemd` service on the
Debian 13 host, with any radio of the supported set: HackRF One clone,
ADALM-Pluto (range-hacked) or LibreSDR. Which of them is the primary is the
G0.5 bench's decision, by the F4-1 level log. The service runs on the host
and not in a container (ADR-002 decision 6, r6 F6-9).

**Installing keys nothing.** The shipped config runs the null sink: no
radio, no RF. A radio transmits only after you write `closed_plant = true`
in the config *and* start the service by hand.

**`systemctl stop oob-tx` is the only off switch.** Use it before you touch
the radio, its cables or the load, every time, also when the flowgraph has
already died. See [turning it off](#turning-it-off).

> **Not verified on hardware.** No radio has been attached to this service
> yet. See [what was and was not checked](#what-was-checked).

## The pieces

| In the repository (`flowgraphs/`) | On the host | What it does |
| --- | --- | --- |
| `host/oob-tx.service` | `/etc/systemd/system/` | the one unit, for every radio |
| `host/oob-tx.toml.example` | `/etc/oob/oob-tx.toml` | radio, address, sample rate, carrier, gain, closed-plant statement |
| `host/72-oob-tx.rules` | `/etc/udev/rules.d/` | gives the HackRF One and ADALM-Pluto USB nodes to the service user, and to nobody else |
| `host/oob-tx.sysusers.conf` | `/etc/sysusers.d/oob-tx.conf` | the unprivileged `oob-tx` user |
| `host/third-party/` | `/opt/oob/flowgraphs/host/third-party/` | licenses and notices of the software the install steps add |
| `oob_tx_service.py` | `/opt/oob/flowgraphs/` | config check, radio check, launch; also the canary's step |
| `run_oob_tx.py` | `/opt/oob/flowgraphs/` | the flowgraph the unit ends up running |

## Install

First pack the revision you mean to run, in a checkout of this repository
and **as the user who owns it** (git refuses another user's checkout):

```text
git archive -o /home/YOU/oob-tx.tar HEAD LICENSE flowgraphs
```

Then as root on the Debian 13 host. For an upgrade, stop the service first;
on a first install `systemctl stop` only says that it knows no such unit.

```text
apt install gnuradio soapysdr-tools soapysdr-module-hackrf hackrf libiio-utils usbutils

systemctl stop oob-tx
mkdir -p /opt/oob
tar -tf /home/YOU/oob-tx.tar > /dev/null && rm -rf /opt/oob/flowgraphs
tar -xf /home/YOU/oob-tx.tar -C /opt/oob
cd /opt/oob/flowgraphs/host

# the user first: udev ignores a rule whose owner does not exist
install -D -m 0644 oob-tx.sysusers.conf /etc/sysusers.d/oob-tx.conf
systemd-sysusers
install -m 0644 72-oob-tx.rules /etc/udev/rules.d/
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

Stop the service before you seat a radio or edit `/etc/oob/oob-tx.toml`. The
file is read at every start. Check an edit with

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
| Look at it yourself, as root | `lsusb -d 1d50:6089`, `hackrf_info` | `lsusb -d 0456:b673`, `iio_info -S usb` | `iio_info -u ip:<address>` |
| Before first use | `gain` steps the TX VGA; the RF amp stays off | needs the AD9364 range hack at every hunt carrier | level is metered like the others |

- **Check who can open a USB radio.** With the service stopped, replug the
  radio after installing the rule (or run `udevadm trigger`), take its bus
  and device number from `lsusb`, and look:

  ```text
  ls -l /dev/bus/usb/001/005       # crw------- 1 oob-tx ...
  getfacl /dev/bus/usb/001/005     # no "user:" line with a name (package acl)
  ```

  Whoever can open the node can transmit without the closed-plant check.
  Debian's own rules would let in group `plugdev`, whoever is logged in at
  the console, and for a Pluto everybody. If you see any of that, do not
  key.
- **The rule does not cover the network.** A LibreSDR, and a Pluto through the
  USB network interface it also presents (r4 F4-7), take commands from anyone
  who can reach their `iiod`. Keep them on the isolated lab network, and keep
  other users off the host.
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
4. `systemctl start oob-tx`, and meter the level at the load. The gain is
   read only at a start, so each step up is a full cycle:

   ```text
   systemctl stop oob-tx
   # edit gain in /etc/oob/oob-tx.toml
   systemctl reset-failed oob-tx
   systemctl start oob-tx
   ```

   Add each reading to the log. `reset-failed` clears systemd's own start
   count, which would otherwise refuse the 21st start in ten minutes. It
   says "not loaded" when there is nothing to clear.
5. Commit the metered log.
6. **Leakage sweep, before the plant is connected.** With the carrier still
   going into the load, sweep the radio, the cables and every connector.
   Log the result and commit it. Anything that radiates gets shut down.
7. `systemctl stop oob-tx`. Only now can the plant be connected.

Take `closed_plant = true` out again whenever you change the radio or its
cabling. Without it an RF device is refused on every start, including an
automatic restart.

## Turning it off

1. **`systemctl stop oob-tx` first**, before you unplug or replug the radio,
   change a cable or take off the load. Do it after a failure too: while
   `systemctl status` says `activating (auto-restart)`, the unit is about to
   key again.
2. Check that `systemctl is-active oob-tx` says `inactive` or `failed`.
3. **After any end but a clean stop, treat the radio as still transmitting**
   until you have looked at the load or cut the radio's power. A process
   that was killed never ran the driver's shutdown. The unit then resets a
   USB radio, but nobody has seen that silence one, and nothing resets a
   LibreSDR.

`kill` and `systemctl kill` are not off switches. HUP, INT and TERM do stop
the flowgraph and it stays off, but after `kill -9` it restarts.

## When it stops

| What you see | Meaning | Restarted? |
| --- | --- | --- |
| `inactive` | the run's `RESULT` was `PASS`, or HUP, INT or TERM came before the flowgraph was running | no |
| `failed`, status 4 | a stop or a signal ended the run, and its `RESULT` was `FAIL`; the line in the journal says why. "Endpoint never connected" is normal while there is no `oob-mux` endpoint | no |
| status 78 | the config is refused: no closed-plant statement, a bad carrier, an unknown key | no; fix the file |
| status 69 | the radio is missing, silent or used by another program, was unplugged, or has had its five restarts; or the config was edited; the journal says which | no |
| status 2 | GNU Radio is not installed for `/usr/bin/python3` | no |
| status 1 | the radio could not be opened, or the watchdog ended the run | **yes** |
| killed by a signal (`KILL`, `ALRM`, `SEGV`) or `timeout` | the process died, or hung while opening or closing the radio | **yes** |

**An automatic restart keys the radio again**, 5 s later. It happens only if
the closed-plant statement still stands, the config is unchanged, and the
same USB radio is still attached and was never unplugged. It happens at most
five times after a start by hand, however far apart. In every other case the
unit stays `failed` until you start it. The service cannot see that you moved
a cable at the TX port, or that a LibreSDR was swapped or power-cycled, which
is why the stop comes first.

A radio that is not attached when you start is not waited for, so plugging
one in never keys it. `systemctl restart` counts as an automatic restart
here; after replugging or editing, use stop and start.

The **watchdog** ends a run whose radio falls 10 s behind the carrier. A
radio that stops is caught in about 10 s and one at 90 % of the rate in about
two minutes. It also ends a run that gets more than 2 s ahead, and an opening
that takes longer than 60 s.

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
sink running as `oob-tx`; the refusal with no closed-plant statement; an
absent radio, which is not retried; the five-restart limit after repeated
`kill -9`; HUP, INT and TERM; a config edit between two launches; a real
`iiod` answering the LibreSDR check; and the watchdog on the real flowgraph
with a sink that hangs while opening, stops, crashes, blocks for ever, runs
too slowly or runs away. On the virtual USB root hub, with its ID in place of
a radio's: the descriptor request, and the node's owner and mode with Debian's
rules in force.

**Not checked, and to be done at the bench:**

- any of this on a real Debian 13 host, or on amd64
- a real HackRF One, Pluto or LibreSDR: detection, permissions, launch
- a USB reset of a real radio, whether it comes back, and whether it stops
  the transmitter; if it comes back as a new device, the unit will not
  restart by itself
- the node's owner, mode and access list with a real HackRF One and a real
  Pluto, which `iio_info` in Debian's rule has to recognise
- how long opening each radio takes, against the 60 s limit
- a 24 h run with the watchdog on
- how each driver really fails when its radio is unplugged; the watchdog's
  two signs come from reading the driver source
- any RF at all

## What broke while building it

- *The refusal looped.* The first plan ran the checks in `ExecStartPre=`.
  systemd applies `RestartPreventExitStatus=` only to the main process, so a
  refused config would have been retried. The checks now run in the main
  process, before it becomes the flowgraph.
- *An open-ended run could not fail.* `run_oob_tx.py` noticed a stall only
  when it was told to stop, so a dead radio would have left the unit
  `active` for ever. `--watchdog` ends the run, and the restart policy has
  something to act on.
- *A dead Pluto can look too fast, not stalled.* SoapyPlutoSDR drops the
  samples of a failed write and accepts more, so the watchdog also ends a
  run that gets ahead of the carrier.
- *An automatic restart could key a radio somebody had just plugged in.* It
  waited 20 s for a radio to turn up, whichever it was. The service now keeps
  a record of what the operator started and restarts nothing else (R208-Q1).
- *systemd calls death by HUP a success*, so the unit looked cleanly stopped
  while the driver had never shut down (R208-Q2).
- *The unit was `active` before the radio was open*, so a hang there went
  unnoticed (R208-Q3). It now reports ready once the flowgraph runs.
- *Debian's udev rules gave the radios away* to other local users, after our
  rule had closed them (R208-Q4).
- *"The Pluto" could have been another radio.* Without an address,
  SoapyPlutoSDR also searches the network and might open a LibreSDR there.
  The launch now passes the USB address of the radio it checked.
- *`/etc/sysusers.d` was missing* on a minimal Debian 13, so the user was
  never created and udev ignored the rules. Hence `install -D`, and the user
  before the rules.
