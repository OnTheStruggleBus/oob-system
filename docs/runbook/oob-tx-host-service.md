# OOB TX flowgraph as a host service (#37)

How to install and run the OOB TX flowgraph as a `systemd` service on the
Debian 13 host, with any radio of the supported set: HackRF One clone,
ADALM-Pluto (range-hacked) or LibreSDR. Which of them is the primary is the
G0.5 bench's decision, by the F4-1 level log. The service runs on the host
and not in a container (ADR-002 decision 6, r6 F6-9).

**The bench radio is a B220, not a networked LibreSDR, and this service cannot
drive it yet.** That is
[#230](https://github.com/OnTheStruggleBus/oob-system/issues/230).

**Installing keys nothing.** The shipped config runs the null sink: no
radio, no RF. A radio transmits only after you write `closed_plant = true`
in the config *and* start the service by hand.

**Nothing but a person starts it.** Marshal's ruling of 2026-12-25
([#37](https://github.com/OnTheStruggleBus/oob-system/issues/37),
[#215](https://github.com/OnTheStruggleBus/oob-system/issues/215)) has three
parts:

- The transmitter may stay on overnight **once someone has checked the plant
  and started it**.
- That needs **a weekly leakage sweep**.
- It **must not restart itself after a crash** while nobody is there. The
  service cannot know who is there, so it never restarts itself.

After any end, a crash included, it stays off until someone has looked at the
plant and runs, as root:

```text
touch /run/oob-tx.armed && systemctl start oob-tx; rm -f /run/oob-tx.armed
```

**Ctrl-C does not cancel a start, and neither does closing the terminal.** You
get the prompt back, but the radio can still open, up to about a minute later,
and transmit. To cancel a start, give this, and then do all the steps in
[turning it off](#turning-it-off):

```text
systemctl stop oob-tx
```

The mark `/run/oob-tx.armed` is that person's word, for one start. Without it
systemd refuses to start the unit. The start uses it up, even if the config
check or the radio check then refuses.

**Always give the whole command.** You should see no message, and
`systemctl is-active oob-tx` should say `active`. The `rm -f` at the end clears
the mark after a start that failed before the unit could use it up, for example
because the unit is masked or its user is missing. Otherwise a tool's later
`systemctl restart` would find the mark and start the transmitter.
`systemctl start` waits until the start has succeeded or failed, so the `rm -f`
comes after the unit has used the mark. Do not add `--no-block`. (If somebody
gives `systemctl daemon-reexec` during a start, the `rm -f` can come too early.
The start then fails and nothing transmits.)

**Nobody may get round the mark**: no script or tool sets it, no drop-in adds
`Restart=` or removes the check, and no timer or other unit starts this one.

**`systemctl stop oob-tx` is the off switch.** Use it before you touch the
radio, its cables or the load, every time. See
[turning it off](#turning-it-off).

**Every run that transmits goes through the service.** The mark and the off
switch do not cover a flowgraph started by hand, so
[start none](#never-transmit-by-hand).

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
| `oob_tx_service.py` | `/opt/oob/flowgraphs/` | config check, radio check, launch; also the canaries' radio check |
| `run_oob_tx.py` | `/opt/oob/flowgraphs/` | the flowgraph the unit ends up running |
| `stop_signals.py` | `/opt/oob/flowgraphs/` | makes HUP, INT and TERM turn it off at whatever point they arrive |

## Install

First pack the revision you mean to run, in a checkout of this repository
and **as the user who owns it** (git refuses another user's checkout):

```text
git archive -o /home/YOU/oob-tx.tar HEAD LICENSE flowgraphs
```

Then as root on the Debian 13 host. For an upgrade, stop the service first;
on a first install `systemctl stop` only says that it knows no such unit.

```text
apt install gnuradio soapysdr-tools soapysdr-module-hackrf hackrf libiio-utils usbutils psmisc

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
| psmisc (`fuser`) | Debian `psmisc` 23.7-2 | GPL-2.0-or-later | <https://gitlab.com/psmisc/psmisc> |
| SoapyPlutoSDR | commit `0046115838a3c024e5f5869701c45a8d85060d6e` (0.2.4) | LGPL-2.1 | <https://github.com/pothosware/SoapyPlutoSDR> |

The license column names each project's main license; some files carry
others. The full texts and notices are in `flowgraphs/host/third-party/`,
which the install step puts in `/opt/oob/flowgraphs/host/third-party/`. Its
`README.md` also links the exact source of each Debian build.

Compare with what `apt` gave you:

```text
dpkg-query -W -f '${source:Package} ${source:Version}\n' gnuradio libsoapysdr0.8 \
    soapysdr0.8-module-hackrf hackrf libiio-utils libad9361-0 usbutils psmisc
```

If a version differs, update the table and the notices here in the same
change that moves the host to it.

Try it with the null sink:

```text
touch /run/oob-tx.armed && systemctl start oob-tx; rm -f /run/oob-tx.armed
systemctl status oob-tx
journalctl -u oob-tx -f
systemctl stop oob-tx
```

`systemctl enable` does nothing, on purpose. The unit has no `[Install]`
section, so a reboot or a power cut never brings a transmitter back by
itself. Start it by hand each time, after looking at the plant. The start
command says nothing about the radio's frequency, so with a radio always do
[after every start](#after-every-start) too.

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
| Frequency check | **cannot say**: its driver only repeats what it was told. The service warns and goes on, and you look at the instrument | asked before anything is sent, right after the start, and every 10 s | the same as the Pluto |
| Before first use | `gain` steps the TX VGA; the RF amp stays off | needs the AD9364 range hack at every hunt carrier | level is metered like the others |

- **The frequency check shows what the radio is set to**, within 10 Hz. It does
  not show that the carrier is there, that it is clean, or that the radio's own
  clock is right. Only the instrument shows that, for every radio
  ([#228](https://github.com/OnTheStruggleBus/oob-system/issues/228)).
- **A change during a run can last about 10 s** before the service notices it and
  turns the transmitter off, or about 20 s if the radio also fails to answer. It
  does not notice another program changing the gain.
- **A slow answer interrupts the signal.** On a Pluto or LibreSDR no packets are
  made while the service waits. If that takes over 2 s, for example because one
  answer was lost, the journal says so at once, and the run's `RESULT` will be
  `FAIL`.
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

These steps are for every new radio, cable, filter, amplifier or carrier.
AGENTS.md §7 binds all of them.

**The bandpass filter is mandatory.** It lets the carrier through and holds back
the radio's unwanted signals, which would otherwise go into the FM broadcast
band beside it (r4 F4-1, Hardware Acquisition List P0-2). Each filter is made
for one carrier, so a new carrier can need a different filter.

**There is one exception:** stage 1 of
[#224](https://github.com/OnTheStruggleBus/oob-system/issues/224), which
measures one radio at a time into the dummy load only, under the conditions
written there (Marshal, 2026-12-26: "yes, part 1 only into the dummy load").
Nothing else may transmit without the filter.

1. **Dummy load first, with the filter in line.** Connect the TX port to the
   bandpass filter for your carrier, and the filter's output to the 75 Ω dummy
   load or the terminated loopback. Check that the filter's label covers the
   carrier in `freq_mhz`. Nothing else is connected: no plant, no boxes.
2. **Commit the level log before the first key.** Under `lab/captures/`:
   radio, carrier, `gain`, the bandpass filter, everything else fitted between
   the port and the load, and the level you expect.
3. Set `device`, keep `gain = 0.0`, and add `closed_plant = true`. For now
   that line is your statement that step 1 is true. The service cannot check
   it.
4. Start it, still at gain 0:

   ```text
   touch /run/oob-tx.armed && systemctl start oob-tx; rm -f /run/oob-tx.armed
   ```

   Then read what the radio says about its frequency, as in
   [after every start](#after-every-start). What you do next depends on it:

   - **`frequency confirmed` with your carrier:** raise the gain in small steps, 5 dB
     at most. At gain 0 the signal is usually too weak to see, so a blank
     instrument proves nothing yet, neither "right" nor "off". **As soon as you see
     the signal, check that it is at `freq_mhz` and nowhere else.** If it is
     somewhere else, stop the service. Also stop if it has not appeared by the gain
     where your log from step 2 expects it, and check the path.
   - **`WARNING: frequency NOT confirmed`** (a HackRF, for example): this radio cannot
     say, so see the carrier at `freq_mhz` **before** you raise the gain. If it is
     too weak to see at gain 0, make the instrument more sensitive (preamplifier
     on, narrower resolution bandwidth). If you still do not see it, stop the
     service, leave the gain at 0 and write it in the log. Do not go on with this
     radio.
   - **Anything else:** see [the frequency is wrong](#the-frequency-is-wrong).

   **With every radio: never leave the transmitter alone before you have seen the
   carrier in its place.**

   The gain is read only at a start, so each step up is a full cycle:

   ```text
   systemctl stop oob-tx
   # edit gain in /etc/oob/oob-tx.toml
   touch /run/oob-tx.armed && systemctl start oob-tx; rm -f /run/oob-tx.armed
   ```

   After each start, do [after every start](#after-every-start) again, meter the
   level at the load, and add the reading to the log.
5. Commit the metered log.
6. **Leakage sweep, before the plant is connected.** With the carrier still
   going into the load, sweep the radio, the filter, the cables and every
   connector.
   Log the result and commit it. Anything that radiates gets shut down.
7. `systemctl stop oob-tx` and take `closed_plant = true` out. Only now can
   the line move from the load to the closed plant. Take off the load, not the
   filter.
8. **Check that the bandpass filter for this carrier is still in line** between
   the radio and the plant. If it is not, do not connect the plant: go back to
   step 1. Then look at the plant: every open end terminated, nothing leaving
   the lab. Then put `closed_plant = true` back. From here on it states that, and that
   the sweep in step 6 is logged. Then
   `touch /run/oob-tx.armed && systemctl start oob-tx; rm -f /run/oob-tx.armed`,
   and do [after every start](#after-every-start).
9. **Before you leave it on unattended,** overnight for example, check the
   date of the last logged leakage sweep. It must be **at most seven days**
   old for as long as the transmitter stays on. Otherwise stop it, sweep
   again and log the result.

Take `closed_plant = true` out again whenever you change the radio, a cable, the
filter, an amplifier or the carrier (`freq_mhz`), and begin again at step 1. For
a new carrier, first check that the filter covers it, and fit another if it does
not. The statement holds for the one path and the one carrier that you metered and swept. Without
it an RF device is refused on every start.

## After every start

A frequency-refused start is refused: the program ends before it tells systemd
that it is ready, so the unit is `failed` and `systemctl start` reports the job
failed, not `active`. A start that goes on says nothing about the frequency:
the answer is in the journal, not on the screen. So after every start with a
radio, check the journal for the frequency line:

```text
journalctl -u oob-tx --invocation=0 -o cat --no-pager
```

1. **Read what the radio says about its frequency.**

   ```text
   journalctl -u oob-tx --invocation=0 -o cat --no-pager | grep -i frequency
   ```

   | You see | Meaning |
   | --- | --- |
   | `frequency confirmed`, with your carrier | the radio is set to it. Go on |
   | `WARNING: frequency NOT confirmed` | this radio cannot say. Only the instrument can |
   | `frequency not right` | it did not start: [the frequency is wrong](#the-frequency-is-wrong) |
   | only `asking the radio for its frequency` | no answer yet. Look again after 10 s. If there is still nothing more, the program ended itself: [the frequency is wrong](#the-frequency-is-wrong) |

2. **Look at the instrument.** The carrier must be at `freq_mhz` and nowhere else.
   - If you see it somewhere else, stop the service.
   - If you see nothing at a gain where you saw it before, stop the service.
   - While you are still raising the gain for the first time, it can be too weak to
     see. Follow step 4 of [the first key](#first-key-on-a-new-tx-path).

## Turning it off

Do this before you unplug or replug the radio, change a cable or the filter, or
take off the load. Give all commands as root.

1. **Stop the service.**

   ```text
   systemctl stop oob-tx
   ```

   It says nothing when it is done. That can take about 10 s, or up to 20 s if
   the service was just asking the radio for its frequency.

2. **Check the service.** You should see `inactive` or `failed`.

   ```text
   systemctl is-active oob-tx
   ```

3. **Look for a flowgraph that somebody started by hand.** You should see
   nothing. The service knows nothing about such a run.

   ```text
   pgrep -af oob_tx
   ```

   A line with `oob_tx_service.py probe` is only a radio check.

4. **Look for any other program that has a USB radio open.** You should see
   nothing for the radio. `lsusb` shows the radio's bus and device number.
   `fuser` comes from the package `psmisc`.

   ```text
   fuser -v /dev/bus/usb/*/*
   ```

5. **End what steps 3 and 4 found**, with the process number (PID) they show.

   ```text
   kill <pid>
   ```

   If it is still there 20 s later, use `kill -KILL <pid>`. Then do steps 3 and
   4 again.

6. **Look at the instrument on the bench.** The meter or the spectrum display at
   the load must show no carrier. If you have no instrument there, or it still
   shows a carrier, cut the radio's power.

**The instrument has the last word on "off".** Steps 1 to 5 only show that no
program on this host has the USB radio:

- **LibreSDR:** another machine can drive it over the network, and nothing on
  this host can see that. A program on this host that uses it over the network
  does not show in `fuser` either. The same goes for a Pluto's network
  interface.
- **After a crash or a kill, treat the radio as still transmitting** until you
  have looked. The process never ran the driver's shutdown. The unit then resets
  a USB radio, but nobody has seen that silence one, and nothing resets a
  LibreSDR or the radio of a run started by hand.

HUP, INT and TERM (`kill`, `systemctl kill`) also end the flowgraph, at
whatever point they arrive. While the radio is being opened they end the
process at once, without the driver's shutdown, so do step 6.

**The carrier can still come up for a moment after a stop or a signal** that
arrives just as the flowgraph starts. The stream then opens and is closed
again at once. That took about a millisecond with a stand-in driver; nobody
has timed a real radio.

**A driver that blocks is killed after about 10 s.** That is its limit for
shutting the radio down after a stop, a signal or a watchdog fault. If the
service was just waiting for the radio to say its frequency, that comes first, so
it can be up to 20 s in all (18 s with a stand-in). Until then the radio may still
transmit, and afterwards do step 6.

## When it stops

It stays off in every case. Look at the plant before you start it again.

| What you see | Meaning |
| --- | --- |
| `inactive` | the run's `RESULT` was `PASS`, or it was stopped before the flowgraph was running |
| `systemctl start` says `Assertion failed on job for oob-tx.service` | nobody set the mark for this start. Look at the plant, then `touch /run/oob-tx.armed && systemctl start oob-tx; rm -f /run/oob-tx.armed` |
| `failed`, status 1 | the run's `RESULT` was `FAIL`, or the radio could not be opened; the journal says why. After a stop, "endpoint never connected" is normal while there is no `oob-mux` endpoint. `watchdog:` means that the radio died. `frequency` means [the frequency is wrong](#the-frequency-is-wrong) |
| `failed`, status 69 | the radio is missing, silent, used by another program, or left the bus during the check; the journal says which |
| `failed`, status 78 | the config is refused: no closed-plant statement, a bad carrier, an unknown key |
| `failed`, status 2 | GNU Radio is not installed for `/usr/bin/python3` |
| `failed`, killed by `ALRM` | the driver hung while opening the radio (60 s) or shutting it down (10 s) |
| `failed`, killed by another signal | the process crashed, or somebody killed it |

- Every start reads the config again, checks the closed-plant statement and
  checks the radio.
- A radio that is not attached when you start is not waited for, so plugging
  one in never keys it.
- **`systemctl restart` only stops it**, and so do `reload-or-restart` and
  `try-restart`: the stop removes any mark, and the start is refused. That is
  the point, because `needrestart` runs it, in automatic mode, after an upgrade
  replaced a library that the flowgraph uses.
- **So a package upgrade can end a run, a 24 h run too.** Nothing puts it back
  on the air until someone starts it. To have `needrestart` leave it alone,
  you can put this line in `/etc/needrestart/conf.d/oob-tx.conf`:

  ```text
  $nrconf{override_rc}{qr(^oob-tx)} = 0;
  ```

- If you set a mark and then do not start, remove it:
  `rm -f /run/oob-tx.armed`. A reboot removes it too, but
  `systemctl soft-reboot` does not.
- `systemctl show -P Restart oob-tx` must say `no`. Anything else comes from a
  drop-in (`systemctl cat oob-tx` shows it); remove it before you key.

The **watchdog** ends a run whose radio falls 10 s behind the carrier. A
radio that stops is caught in about 10 s and one at 90 % of the rate in about
two minutes. It also ends a run that gets more than 2 s ahead.

Losing the seam endpoint is not a failure. The flowgraph fills with nulls
and picks the endpoint up again when it returns (ADR-002).

### The frequency is wrong

The radio was not on the frequency you asked for, or did not say where it is. So
the service did not start the transmitter, or ended the run. **Ended does not
always mean off:** a radio that does not answer may not get the order to turn off
either.

**Keep the dummy load on. Cut the radio's power before you touch an RF
connector.** The radio still has power and may give off a weak signal by itself.

| In the journal | What happened | What to do |
| --- | --- | --- |
| `frequency not right: asked … Hz, radio reports … Hz` | the radio refused the change or moved it. Nothing was sent | see what the radio allows (below) |
| `frequency not right: … gave no frequency` | the radio did not answer the question. Nothing was sent | check its power and cable |
| `frequency: asked … Hz, radio reports … Hz; ending the run` | it changed after the start. Until then it may have transmitted there, for up to about 10 s | look for another program or machine that uses the radio |
| `frequency: … gave no frequency …; asking again` | one lost answer. The run goes on | look for the next row's line too. If it is not there, nothing, unless this comes often |
| `WARNING: the radio took … s to answer` | the signal stopped for about that long. The run goes on, but its `RESULT` will be `FAIL` | for the 24 h run: stop and start again, both the transmitter and the endpoint, as in step 9 of [the 24 h run](#the-24-h-run). If it comes often, check the network or the cable |
| `frequency: … gave no frequency …; ending the run` | no answer after the start, or two lost in a row. The order to turn off may be lost too | **treat the radio as still transmitting** and make it safe (below) |
| `Timeout (0:00:10)!`, then lines with `in problem` | the radio never answered, and the program ended itself without shutting the radio down | **treat the radio as still transmitting** and make it safe (below) |

**To make it safe:**

1. Leave the dummy load, or the terminated plant, connected.
2. Cut the radio's power: unplug its supply, and its USB cable if it has one.
3. Look at the instrument. The carrier must be gone.
4. Only then look for the fault: the radio, its cable, the network.

Some Pluto and LibreSDR firmware cannot tune below 325 MHz, and all our carriers
are below that. This command shows what the radio allows, and only reads. With
the service stopped, give it the radio's address, `ip:<address>` or, for a Pluto,
`usb:`:

```text
iio_attr -u ip:<address> -c ad9361-phy altvoltage1 frequency_available
```

You should see three numbers, `[lowest step highest]` in Hz. If your carrier is
below the lowest, this radio cannot be used as it is.

## The 24 h run

The 24 h loopback evidence
([the bench step](../protocol/oob-tx-flowgraph.md#the-24-h-rf-loopback-is-a-bench-step))
is an ordinary run of the service, so the off switch works on it.

1. **Build the endpoint**, `seam_serve`, an example program of this repository.
   It feeds the flowgraph its packets. Use a checkout on this host, at the
   revision you installed, as the user who owns it. The first build also
   downloads the pinned Rust version.

   ```text
   sudo apt install rustup gcc libc6-dev
   cargo build --release --locked -p oob-mux --example seam_serve
   ```

   The last line should start with `Finished`.

2. **Install it.** `ls` should show the file.

   ```text
   sudo install -m 0755 target/release/examples/seam_serve /usr/local/bin/
   ls -l /usr/local/bin/seam_serve
   ```

3. **Dummy load first, with the bandpass filter in line.** Take steps 1 to 5 of
   [the first key](#first-key-on-a-new-tx-path). Leave the filter in, and the
   line on the dummy load or the terminated loopback, for the whole run. The
   exception for stage 1 of #224 does not cover this run: without the filter for
   your carrier, do not start it.

4. **Check the leakage sweep.** The last logged one must stay at most seven days
   old until the run ends.

5. **Stop the service.** All commands from here on are as root.

   ```text
   systemctl stop oob-tx
   ```

6. **Make the directory for the socket.** It should show nothing.

   ```text
   install -d -o oob-tx -g oob-tx -m 0750 /run/oob
   ```

7. **Start the endpoint** in a terminal that stays open for the whole run
   (`tmux`, for example). It runs for 28 h, so that you have time to stop the
   transmitter first.

   ```text
   runuser -u oob-tx -- /usr/local/bin/seam_serve --socket /run/oob/seam.sock --duration 28h --log-every 5m > /root/seam-24h.log 2>&1
   ```

   This terminal shows nothing, because the output goes to the file. The
   endpoint runs as `oob-tx`, because only that user and its group can open
   [the socket](../protocol/seam.md#transport). The socket must be the one in
   `/etc/oob/oob-tx.toml`, and not under `/tmp`, where the service cannot see it.

   An endpoint built from a version that has the fix for
   [#218](https://github.com/OnTheStruggleBus/oob-system/issues/218) leaves the file
   `/run/oob/seam.sock.lock` behind when it ends. That is normal. Do not delete it,
   and always start the endpoint as `oob-tx`, as above.

8. **Look at the plant, then start the transmitter** in a second terminal, within
   half an hour of step 7. Write down the time.

   ```text
   touch /run/oob-tx.armed && systemctl start oob-tx; rm -f /run/oob-tx.armed
   ```

   It should show no message. Ctrl-C does not cancel it; `systemctl stop oob-tx`
   does.

   Then do [after every start](#after-every-start): no message does not mean that
   the frequency is confirmed.

9. **Wait a few seconds, then check that the packets arrive.** You should see a
   line with `puller connected`.

   ```text
   cat /root/seam-24h.log
   ```

   Whenever you look in during the run, also ask for this line. It should show
   nothing. If it shows something, the run cannot pass any more. Stop the
   transmitter with `systemctl stop oob-tx`, end the endpoint with Ctrl-C in its
   terminal, and begin again at step 7. Restarting only the transmitter does not
   help: the endpoint still ends 28 h after its own start, so a run begun hours
   in cannot reach 24 h either.

   ```text
   journalctl -u oob-tx --invocation=0 -o cat --no-pager | grep "RESULT will be FAIL"
   ```

10. **Stop the transmitter between 24 h and 27 h after its start.** It has no end
    time of its own. If you stop it earlier, the run is too short. If you stop it
    after the endpoint has ended, the run has underruns. Neither counts.

    ```text
    systemctl stop oob-tx
    ```

    Then do the other steps in [turning it off](#turning-it-off).

11. **Wait until the endpoint ends by itself**, 28 h after its start: its
    terminal gives the prompt back. Then look at its last line. It should contain
    `FINAL`.

    ```text
    tail -n 1 /root/seam-24h.log
    ```

12. **Save the service's log.** It holds the driver's messages too. It should
    show nothing.

    ```text
    journalctl -u oob-tx --invocation=0 -o short-iso --no-hostname > /root/oob-tx-24h.log
    ```

13. **Read the result.**

    ```text
    grep RESULT /root/oob-tx-24h.log
    ```

    The run counts only if that line says `RESULT: PASS`, `elapsed` is at least
    86400 s (24 h) **and** `puller_underruns=0`. An underrun is a moment when no
    packets came from the endpoint in time. The service carries on through those,
    so they do not turn its verdict to `FAIL`. Read the number.

14. **Commit both logs and the level log** under `lab/captures/`:
    `oob-tx-24h.log`, `seam-24h.log`, and the metered log from step 3.

### Never transmit by hand

On this host, do not key a radio with `run_oob_tx.py`, GNU Radio Companion or
a radio's own tools. For a run started that way:

- `systemctl stop oob-tx` does not stop it, and the unit says `inactive` or
  `failed` while the radio transmits.
- The start mark does not cover it.
- Nothing resets the radio if it dies.

[Turning it off](#turning-it-off) says how to find and end one, and which ones
this host cannot see.

## The radio check for the canaries

```text
runuser -u oob-tx -- python3 /opt/oob/flowgraphs/oob_tx_service.py probe
```

It reads the same config, checks the configured radio as in the table
above, and exits 0 or 69 (78 if the config is unreadable). It opens no RF
path and never starts the transmitter. `--no-reset` only looks.

- **It is safe while the flowgraph runs.** The USB check does not claim the
  radio. A radio that another program holds is never reset: if it has died,
  the flowgraph's own watchdog ends the run, and the unit stays off.
- **A radio that is missing from the bus cannot be reset**, because there is
  no device to send the reset to. The check waits 20 s for it, then fails.
- With `device = "none"` it exits 0 without checking anything.
- It neither needs nor sets the start mark.

Two canaries are meant to call it, and neither is built:

| Canary | When | Call | Issue |
| --- | --- | --- | --- |
| container restart (r4 F4-7, r6 F6-9, ADR-002 action item 6) | after the daemon's container restarted | `probe`: a silent USB radio is reset once | [#29](https://github.com/OnTheStruggleBus/oob-system/issues/29) |
| nightly hardware canary (r6 F6-8) | once a night | `probe --no-reset` | [#215](https://github.com/OnTheStruggleBus/oob-system/issues/215) |

Neither may start the transmitter.

## What was checked

On 2026-12-25, in a Debian 13 container (arm64, systemd 257, GNU Radio
3.10.12, Python 3.13), **with no radio**: the install steps above; the null
sink running as `oob-tx`; the refusal with no closed-plant statement, also
when it was withdrawn between two starts; an absent radio; HUP, INT and TERM
from the first instant of a start on, and while a driver call blocks; a real
`iiod` answering the LibreSDR check; and the watchdog on the real flowgraph
with a sink that hangs while opening, stops, crashes, blocks for ever, runs
too slowly or runs away. After each of these the unit stayed off, for 60 s
after `kill -9`, a watchdog fault and a hung opening, and a start by hand
worked. On the virtual USB root hub, with its ID in place of a radio's: the
descriptor request, and the node's owner and mode with Debian's rules in
force.

The start mark: every start without one was refused. `restart`,
`reload-or-restart` and `try-restart` left the unit off, also with a mark set
while it ran, and `restart` did so after `kill -9`, during a start and after a
failed radio check. `needrestart` 3.11 in automatic mode, run by itself and by
`apt`, stopped the flowgraph and could not start it again; with the exclusion
it left the flowgraph running.

On 2026-12-26: the start command cleared the mark after a start that failed on
a masked unit, a missing user, a bad `ExecStart=` or a state directory that
could not be made, and a later `systemctl restart` was refused each time. On
starts held up for 8 s before the unit checked the mark, before the script ran
or while the radio opened, it did not remove the mark too early. After Ctrl-C
during a slow opening the start went on and the stream opened; `systemctl stop
oob-tx` cancelled such a start.

The 24 h procedure, for 60 s and with the real `seam_serve`. The off check: a
flowgraph started by hand was still there after `systemctl stop`, `pgrep`
found it, and `kill`, or `kill -KILL` for a blocked one, ended it. `fuser`
found a program of another name that had the USB node open.

The frequency check, on 2026-12-26 and 2026-12-27, in the same kind of container
with a stand-in SoapySDR driver in place of a Pluto: a right frequency; a refused
one and no answer at the start (nothing was sent, the gain stayed 0); a change
during a run; one and two lost answers; an answer that took 2.5 s and one lost
after 5 s (the run went on and ended as `FAIL`); an answer that never came; and a
stop during a 9 s answer, which took 8 s, or 18 s when the driver then blocked too.
Nothing started again by itself.

**Not checked, and to be done at the bench:**

- any of this on a real Debian 13 host, or on amd64
- a real HackRF One, Pluto or LibreSDR: detection, permissions, launch
- a USB reset of a real radio, whether it comes back, and whether it stops
  the transmitter
- the node's owner, mode and access list with a real HackRF One and a real
  Pluto, which `iio_info` in Debian's rule has to recognise
- how long opening each radio takes, against the 60 s limit
- the frequency check: that a real radio's answer is right, how long one answer
  takes and what it does to the signal, and whether a radio that lost its network
  goes quiet
- a 24 h run with the watchdog on
- how each driver really fails when its radio is unplugged; the watchdog's
  two signs come from reading the driver source
- any RF at all

## What broke while building it

- *An open-ended run could not fail.* `run_oob_tx.py` noticed a stall only
  when it was told to stop, so a dead radio would have left the unit
  `active` for ever. `--watchdog` ends the run.
- *A dead Pluto can look too fast, not stalled.* SoapyPlutoSDR drops the
  samples of a failed write and accepts more, so the watchdog also ends a
  run that gets ahead of the carrier.
- *Automatic restart was the wrong idea.* The first versions restarted the
  flowgraph after a crash, which could key a radio somebody had just plugged
  in (R208-Q1), and did so when someone's HUP, INT or TERM came during a start
  (R208-Q8). Rules about when it was allowed kept growing holes. Marshal's
  ruling removed it.
- *`Restart=no` was not enough.* `systemctl restart` from a package tool would
  still have keyed the radio (R208-A7). Hence the mark. systemd's limit on
  quick starts refused a start without using up its mark, so the unit turns
  that limit off. A start that failed even earlier left its mark too
  (R208-Q14), so the start command ends in `rm -f`.
- *Nobody asked the radio where it was.* SoapyPlutoSDR ignores a refused
  frequency, and UHD moves one without an error, so the service could have
  transmitted on an old frequency and reported a normal start (#228). It now
  asks before it sends anything.
- *An early INT was lost.* It reached Python during its imports and the start
  went on. The signals now wait until the script is ready for them.
- *A signal while a driver call was blocked* ended the watchdog and left the
  teardown without a limit, so the radio stayed on (R208-Q9).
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
