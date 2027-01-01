# Hardware Acquisition List — mini-headend

*2026-12-27, rev 8. Consolidates the Reproduction Plan §8 buy list, the
r3/r4 review deltas (F3-2 capture rig, F3-3/F4-3 D0 tooling, F4-1 radio
roles, F4-4 batteries, F4-7 networking), and the Milestones & Stage Gates
§6 tool stack into one prioritized list. Priority follows the gate plan:
buy in P-order and each purchase unblocks a named gate or track. Surplus
finds stay opportunism (O1) — they appear here with zero planning weight.*

**Rev 2 changes (Marshal's cost direction, 2026-11-22):** the two-SDR
line items (~$430+ as listed) are restructured into a cost-optimized
radio plan — Pluto-first TX at $0, RTL-SDR-class upstream RX at ~$40,
HackRF *clone* (~$105–150) demoted to metered fallback. See P0-1 and
P2-1. Note: this revises the radio-role assignment implied by
undispositioned finding r4 F4-1 (HackRF primary); the metering F4-1
requires happens either way, and this plan is offered for Marshal's
disposition alongside r4. (r4 was since accepted, 2026-11-22.)

**Rev 3 changes (Marshal's direction, 2026-11-22):** **LibreSDR** folded
in as an *eventual option* — source listing logged (AliExpress item
3256807990830574). Profile and caveats in P3-4; referenced from the
P0-1 fallback set and the hub kit (Appendix A). Not an immediate buy.

**Rev 4 changes (Marshal's question, 2026-11-22):** commercial /
purpose-built hardware survey added as P3-5 — period GI gear (extends
O1), the DekTec DTA-2115B metrology-grade modulator (benchmark
reference), commercial QAM alternatives (SEM-spare/hub class), and
receiver-side verification instruments. All watch-list entries with
zero planning weight.

**Rev 5 changes (Marshal's direction, 2026-11-23):** the OOB TX is a
**supported set** — ADALM-Pluto (range-hacked at the hunt carriers),
HackRF One clone, and LibreSDR (P3-4 is now in the set; its buy status is
unchanged and no purchase is implied). The **primary is chosen at the
G0.5 bench** by the F4-1 level log, not pinned here. This note records the
hardware-option delta; the r4 F4-1 record is unchanged and not
dispositioned by this revision. P0-1 now presents the supported set; the
rev 2 Pluto-first ordering is history. The capture-rig kit (P0-3) is now specified
in the [Capture Rig Specification](Capture%20Rig%20Specification%20—%20mini-headend.md).
Rev 5 adds no buy and no spend.

**Rev 6 changes (Marshal's 2026-12-24 supply list and 2026-12-25 brief,
#206):** the return-path bench parts are added as P2-4, with the diplexer
and tuner decisions and the rejected parts. P2-1 supports two return
receivers, the RTL-SDR Blog V3 and V4; the V3 is the one to buy new. Text
that had the Pluto or LibreSDR receiving the 5–42 MHz return band is
corrected: neither can. The LibreSDR is now listed as on the bench. Marshal
allows buying the P2-4 parts now as opportunism; that changes no gate and no
schedule. The P0-2 bandpass filter is unchanged and stays mandatory.

**Rev 7 changes (Marshal, 2026-12-25, #45):** an infrared remote sender is
added to the capture-rig kit (P0-3). No model or price is listed, because none
has been checked.

**Rev 8 changes (Marshal, 2026-12-26, #229):** the B220 joins the OOB TX
radios, and "allowed" becomes two labels, *supported* and *tested* (P0-1). The
radios on hand are corrected from his words: there is no ADALM-Pluto and no
HackRF, the transmitter radio at the bench is a B220 by USB, and the receiver
for the return path is an RTL-SDR Blog V3c. Rev 8 adds no buy.

**Already in the estate (no purchase):** Motorola SEM V8 P/N
507199-001-00 (ACP confirmed — QAM + FPK encryption), the DCT fleet
(DCT2000 + DCT2500 + DVR models), Debian 13 host, analog plant (IAD2432 +
Asterisk + mgetty NAS) for STARFONE. On the bench: a **B220** by USB (OOB TX
radio, not yet supported or tested, P0-1), an **RTL-SDR Blog V3c** for the
return path (P2-1), and an Antop 3-way splitter used as the combiner.

**Not in the estate:** an ADALM-Pluto and a HackRF ("I don't have the Pluto or
Hack RF", Marshal, 2026-12-26). Earlier revisions listed the Pluto as owned. He
first called the bench radio his LibreSDR, which is also the brand on such
boards. Whether he has a networked LibreSDR (P3-4) as well is not known.

---

## P0 — Buy now (unblocks G0.5 and G1)

### P0-1. OOB radio — a labeled set; primary chosen at the G0.5 bench

**The OOB TX is a set of radios** (Marshal, 2026-11-23 and 2026-12-26): HackRF
One clone, ADALM-Pluto (range-hacked), LibreSDR and B220. The primary is chosen
at the G0.5 bench by the F4-1 level log. The rev 2 Pluto-first ordering is
history.

#### OOB TX radios: authorized, supported, tested

| Radio | Authorized | Supported | Tested |
| --- | --- | --- | --- |
| HackRF One clone | yes | yes | no |
| ADALM-Pluto (range-hacked) | yes | yes | no |
| LibreSDR (networked) | yes | yes | no |
| B220 (USB, through UHD) | yes | **not yet** (#230) | no |

**No radio is tested today.** *This table is here only until #230 moves it into
the radio list, `flowgraphs/host/radios.toml`, which does not exist yet.*

| Label | What it means | What it needs |
| --- | --- | --- |
| **Authorized** | Marshal has added the radio to the project | His merge of the pull request that proposes it, or his recorded ruling |
| **Supported** | Oob's software can drive the radio. It does not say that anyone has run it | An entry in the radio list (until that exists, a row in the table above), automated tests, and a section in the [service guide](runbook/oob-tx-host-service.md) |
| **Tested** | That exact board met the accepted limits on a real bench, at the carriers named | A committed log that names the board, firmware, FPGA image checksum (if it has one), software versions and Oob revision. Never a serial number |

**What the labels do not mean:** none of them makes a radio the primary, passes
a gate, or allows anyone to transmit.

**Adding a radio.** Anyone may propose adding one to this list by pull request.
Marshal's merge authorizes that radio and nothing else. **Software for it still
needs his authorization first.** The radio then becomes *supported* and *tested*
one step at a time, as above. AGENTS.md §0 has the rule and says what the pull
request updates.

*Where this comes from:* Marshal, 2026-12-26: "Yes add it and instead of
allowed let's change that to "supported" and "testes" so we distinguish what we
can support vs what we have tested, but allow future radio adds as the market
expands", and in his next message "tested not testes". The exact meanings, and
the route for adding a radio, are the project's proposal for his words. He
accepts them by merging the pull request that adds them (#229).

#### The radios

These facts are **bench inputs, not a priority order**. No radio is to be
bought by default: "Its got to work within the radios we have now" (Marshal,
2026-12-26).

1. **B220 (on hand; USB, through UHD).** The radio that
   [#224](https://github.com/OnTheStruggleBus/oob-system/issues/224) tests.
   Nothing about it has been measured. **Until #224 is `Ready`, leave it
   unplugged** apart from the first check there. Opening it may briefly send a
   signal, so it needs a dummy load on each of its two transmit ports before
   its USB cable goes in.
2. **The other three (none known to be on hand; bought only if Marshal decides
   so after the bench result):**
   - **ADALM-Pluto (AD9363).** Needs the AD9364-identity range hack at *every*
     hunt carrier (r4 F4-1), and the actual level metered at the chosen carrier
     through the full F3-7 chain into a dummy load. It is a viable primary if
     the budget closes to the −10…+5 dBmV window at the box input with the
     mandatory bandpass filter in line. That filter (P0-2) also cleans its
     sub-150 MHz spurs.
   - **HackRF One *clone* (~$105–150), not a genuine unit (~$340).**
     rtl-sdr.com's clone-vs-original bench comparison found the price
     gap hard to justify; for a constant-envelope 1.024 Msym/s QPSK
     carrier into a filter + attenuator, clone phase noise is not the
     bottleneck. Bare clone board (no PortaPack), listing with returns,
     metered before entering the chain. Covers the whole hunt table in
     spec, no hack. It also covers the upstream band, but it is
     half-duplex: one unit cannot be the OOB TX and the STARVUE receiver
     at once. The upstream receiver is the P2-1 dongle.
   - **LibreSDR (~$120–180 at the logged AliExpress listing; other
     sellers up to ~$260–320 — verify seller and price).** PlutoSDR-
     firmware-compatible clone (AD9363 + Zynq 7020): **native
     70 MHz–6 GHz** (whole hunt table, no range hack), 0.5 ppm-class
     VCTCXO (answers the drift/GPSDO escalation path), built-in
     Ethernet (network-attached like the SEM: no USB
     passthrough, ADR-002). Caveat: a bench review observed a TX center
     (LO) spike in a DATV test that a genuine Pluto did not show — right where a
     narrowband carrier lives — so it goes through the same metered
     dummy-load bench rule; full profile in P3-4. Choose this over the
     HackRF clone if the Pluto-family flowgraph path (SoapyPlutoSDR, or
     gr-iio) and Ethernet placement
     are worth more than the HackRF's wider community support (a bench
     input, not a ranking).
3. **Decision point:** G0.5 exit records the primary and its level log as
   evidence (the r4 F4-1 metering requirement, unchanged). Purchase follows
   that decision.

- **Unblocks:** G0.5 exit (OOB TX committed), G1 entry.

### P0-2. F3-7 RF chain (r3 F3-7)

The chain between SDR and plant, bought as one kit:

| Item | Spec / notes |
| --- | --- |
| Bandpass filter | For the chosen OOB carrier (104.2/110.25 class, decided at census); also suppresses Pluto/LibreSDR spurs (r4 F4-8: FM-band adjacency makes this mandatory, not optional) |
| Small gain block / PA | Sized after metering radio output through the chain — buy only if the level budget doesn't close (r4 F4-1 delta) |
| Variable/step attenuators | 0–30 dB class, to land ≈0 dBmV at the box input (window −10…+5 dBmV) |
| 2-way combiner | Merges OOB carrier with SEM QAM output |
| Directional tap / coupler | Plant feed + measurement port |
| 75 Ω dummy loads / terminators | Several — dummy-load-first is doctrine (closed-plant rule) |
| RG6 + F-connectors + tools | Compression fittings preferred; shielded passives throughout |
| 2-way splitter | Census bench (feed one box at a time off the tap) |

- **Unblocks:** G0.5 exit (level log through the chain into a dummy load).

### P0-3. Capture rig (E1, r3 F3-2 — "highest-leverage purchase in the plan")

*Specified in the [Capture Rig Specification](Capture%20Rig%20Specification%20—%20mini-headend.md) (rev 5 of this list).*

| Item | Spec / notes |
| --- | --- |
| USB camera | Fixed-focus, macro-capable; pointed at the sacrificial box's front panel for 7-seg OCR (OpenCV + Tesseract, whitelist-trained on E-codes/d-screen digits) |
| Composite/HDMI capture card | d-screen OSD grabs — the d-screens render on video out, so this scrapes d 01/d 02/d 10/d 14/d 15 automatically |
| USB RS-232 adapter | DCT2500 console scrape (fleet confirmed to include DCT2500s); null-modem cable/adapter as the port requires |
| Infrared remote sender | Lets the harness press the box's remote buttons, so the d-screens open with nobody at the box (Capture Rig Specification §3.4). Approved by Marshal 2026-12-25 (#45). **No model chosen:** it must be controllable from the PC and send the codes the box answers to; check both before buying (CR-7) |

- **Unblocks:** G1 entry (E1 exit = zero-human-interaction evidence per
  experiment). Without it the connect-message search dies of tedium
  (r3 F3-2).

### P0-4. D0 flash tooling (r3 F3-3, r4 F4-3 — pre-M1, gates three workstreams)

| Item | Spec / notes |
| --- | --- |
| TL866 II Plus (minipro-compatible) | Flash dump/restore route 1 |
| TSOP-48 adapter set | Socket + in-circuit clip; DCT2000 NOR flash package — confirm against the sacrificial box's board rev before ordering the clip variant |
| 68k BDM wiggler | Route 2 (gdb stub); verify BDM header population on the board at census — if absent, route 2 becomes clip-and-solder or an alternate programmer, and E2's "two validated routes" exit needs a re-plan |
| FX2 logic analyzer | sigrok/PulseView bus probing — the RE workbench's fallback when the paper trail runs out (cheap; buy with the rest) |

- **Unblocks:** E2 exit → G4 entry (no download enable without verified
  recovery), W8 donor path, O13 parser RE. Buy with P0 so validation
  finishes before G1 closes (r4 F4-3 promotes D0 to a named pre-M1 task).

### P0-5. NVRAM batteries (r4 F4-4)

- Soldered lithium cells + holders matching the fleet's boards (verify
  cell type at first open-box D0 session); log per-box battery state at
  census. **Opportunistic fix only** — the factory-init message path
  makes dead-battery boxes fully functional with zero soldering; replace
  batteries when a box is open anyway.

---

## P1 — Buy before G2/G3 (clear tier + FPK tier)

### P1-1. Managed switch (r4 F4-7)

- Between playout host and SEM to keep GigE multicast clean (IGMP
  behavior with the SEM's GigE port is untested — the switch is the
  controlled environment for that test). Small 5–8 port managed unit is
  sufficient. (A networked LibreSDR, if one is used, lands on this
  switch too.)

### P1-2. Copper 1000BASE-T SFP — *conditional*

- Only if the SEM's GigE SFP cages are unpopulated at bench bring-up
  (E4); use a module from the SEM manual Appendix B approved-vendor
  list. **Verify before buying.**

### P1-3. SEM spares and consumables

- Nothing required; rack ears/power cords only if the unit arrives
  without them. (A spare SEM is O1 surplus opportunism — see P3-3.)

---

## P2 — Buy before G4/G5 (code download drills + return path)

### P2-1. Upstream RX SDR — RTL-SDR class (~$30–45)

**Cost-optimized plan (rev 2):** the STARVUE window (5–42 MHz) carries
narrow channels (192 kHz / 3.2 MHz plan). A dongle holds about 2.56 Msps
without dropping samples, which fits a 192 kHz channel but not a full
3.2 MHz one. A receive-only dongle is the first receiver.

**Marshal's rules (#206):** the tuner is an R820T2/R820T, confirmed with
`rtl_test`. An R860 meets the rule: it is the
[same part renamed](https://www.rtl-sdr.com/about-rtl-sdr/), and software
reports it as an R820T. On the plant, the dongle connects only to the
diplexer's SUB leg (P2-4), never to a combiner port.

**Supported return receivers: the RTL-SDR Blog V3 and V4.** Asked whether
the V4 is acceptable, Marshal answered "Can we support both?" (2026-12-25),
read as yes to both. That amends the tuner rule for the V4 only. Other R828D
dongles and the V4L "Lite" are not ruled on. The V4 is supported by
decision, not by a bench test.

The upstream examples on record, 8.096 MHz (Capture Rig Specification §4.1,
an unchecked transcription) and 9.0 MHz (Marshal), are below the ~24 MHz
floor of an R820T2/R860 tuner. The two units reach them differently:

1. **RTL-SDR Blog V3 (~$45 with antennas; R860 tuner, which meets the
   rule as written) — the one to buy new.** Marshal has a V3c ("I have a V3c
   RTL SDR", 2026-12-26), so none has to be bought. It uses direct sampling below
   ~24 MHz and its tuner above. Direct sampling mirrors 0–14.4 MHz and
   14.4–28.8 MHz onto each other: pick a channel well clear of 14.4 MHz and
   check the mirror frequency. Off the plant it doubles as the leakage-sweep
   spectrum monitor for the closed-plant doctrine.
2. **RTL-SDR Blog V4 (R828D tuner) — fine if already owned or found at a
   fair price.** A built-in upconverter covers the low end, so tune to the
   channel as normal and leave direct sampling off: it
   [yields nothing on a V4](https://www.rtl-sdr.com/V4). It needs a V4-aware
   driver, and an older one may give no signal or a wrong frequency. Confirm on
   the bench that the driver in use handles it. Market note (2026-11): the
   V4 went end-of-life (R828D stock exhausted) and remaining units were
   climbing to ~$65 from $29.95 dongle-only / $39.95 with antennas. Marshal's
   list has it at about $35.
3. **Check the V3c on the bench ($0) before relying on it.**
   `rtl_test` names the tuner but does not prove low-end coverage, so also
   receive a known signal at the planned upstream frequency. An R828D reading
   alone does not make it a V4. An R820T2/R820T dongle with no direct
   sampling needs a box channel at about 24–40 MHz.

**Not receivers for this band:** the ADALM-Pluto and LibreSDR (AD9361-family
LO floor about 70 MHz), and E4000-tuner dongles (floor 52 MHz).

(A HackRF or an SDRplay RSP1A remains the buy only if upstream
bursts prove to need better dynamic range than a dongle provides, or the
box uses the 3.2 MHz channel — decide from the first STARVUE capture, not
before. A HackRF in use as the OOB TX cannot also be the receiver.)

- **Unblocks:** G5 entry.

### P2-2. STARFONE modem-bank fill (stretch S1)

- **No purchase needed for the current fleet.** Marshal, 2026-12-25: "I don't
  have any boxes that use the physical modem for starfone only OOB return
  path". That is his statement, not census evidence (E3 is open). No gate
  requires a modem call.
- If a phone-return box joins the fleet and S1 is taken up:
  the mgetty NAS exists in the estate, so fill gaps only: period modems for
  the bank and any IAD2432 line cards short of the box count. Verify
  estate inventory first.

### P2-3. Sacrificial/donor DCT units (W6, W8; F4-5)

- E-waste feedstock purchases *as needed*: additional sacrificial
  DCT2000s for download drills, and donor units **specified by target
  platform** (Platform/Family/Model ID from the census — a DCT2500
  object doesn't run on a DCT2000). Cheap by design; buy when the census
  says what's short, not before.

### P2-4. Return-path bench parts (W7, #206)

From Marshal's 2026-12-24 supply list, with corrections from #206. Parts are
75 Ω F-type unless noted. His estimate is about $45–70; the QAM-leg pads are
an addition and are not in it.

| Item | Qty | Spec / notes |
| --- | --- | --- |
| Return receiver | 1 | RTL-SDR Blog V3 or V4, see P2-1 for prices (not in the estimate above). The supply list has only the V4, as optional; an RTL-SDR Blog V3c is already on the bench |
| Diplexer, Holland SBD class | 1 | Sub 5–40 MHz / forward 54–1000 MHz; splits TX from RX. Only its COMBINED port connects to the box. A second one is optional |
| 10 dB inline pad | 2 | Return leg. Pad type below |
| 20 dB inline pad | 2 | Return leg. Pad type below |
| 6 dB inline pad | 1 | Send leg, optional. Pad type below |
| QAM-leg inline pads: 20, 10, 6 and 3 dB | 1 of each (39 dB) | **Not on the supply list**, and in addition to the pads above. Start with all four fitted, see Levels |
| RG6 F-male jumper, 3–6 ft | 6 | |
| 75 Ω terminator, **F-male** | 3 | Splitter and diplexer ports are F-female (the supply list said F-female terminators). For unused ports, and for COMBINED whenever the box is off the bench |
| F-female → SMA-male adapter | 1 | Dongle; plugs straight into its SMA jack. Check first that the dongle has one |
| RG174 SMA male-male pigtail, 6–12 in | 1 | Does not mate with the adapter above. To use it, buy an F-female → SMA-female adapter as well |
| SMA-male → F-female adapter | 2 | OOB TX radio, plus a spare. The B220 needs more, for its other ports: see #224 |
| F-female barrel | 2 | |
| 2-way splitter | 1, optional | Forward sniff tap. The return dongle does not go on it (P2-1) |

**Pad type, for every pad above:** 75 Ω F-type, flat across 5–1000 MHz, and
DC-blocking.

- **Flat from 5 MHz.** Buy only a pad whose data sheet gives its attenuation
  down to 5 MHz. Band-selective types ("forward path" or "return path"
  attenuators) are the wrong part: one that works only on the forward band
  could leave the dongle with far less than the 60 dB counted on.
- **DC-blocking.** The V3 and V4 can put
  [4.5 V on the antenna port](https://www.rtl-sdr.com/rtl-sdr-blog-v-3-dongles-user-guide/),
  and legacy DVB-T drivers turn that on by default. Pads that pass DC could
  carry it toward the diplexer and box. Blacklist those drivers as well.
  **Whatever the brand, check every pad with a meter before using it:** it
  must read open circuit from center conductor to center conductor.
- **Examples.** Extreme Broadband Engineering's
  [BDILA-PB series](https://www.hollandelectronics.com/wp-content/uploads/2020/03/BDILA_-_In-Line_Attenuators.pdf)
  (the data sheet is hosted on Holland's site) covers 5–1002 MHz. The sheet
  titles it "Power Blocking", but the same table has a row "Power Pass (max):
  50V DC, 600mA", so it does not settle the DC question. It has no 10 dB
  value; use 12 dB in its place. Holland's FAM-* (catalog p. 34, linked
  below) covers 5 MHz–3 GHz in every value listed here, but the catalog does
  not say whether it blocks DC. Not BDILA-PP or Holland FAMP-*, which pass
  DC. Stock and price were not checked.

**Levels**

- **Return leg: fit all 60 dB of pads before the box is powered, then set them
  from the `d 09` readout.** Setting them from the readout is Marshal's
  instruction; starting with all 60 dB is a #206 safety step. Remove pads from
  the measured level and re-read `d 09` after each change. LEVEL spans 24–60
  dBmV (±5), and dBm = dBmV − 48.75 in 75 Ω. The target at the dongle is about
  −30 to −20 dBm. It was not set for the V3's direct-sampling input or the
  V4's upconverter path: re-derive it on the bench for the model and mode in
  use.
- **Recommended floor on the return leg: keep at least 40 dB fitted.** This
  document recommends it, worked out from the `d 09` maximum; it is not
  Marshal's figure or a #206 requirement. The box can raise its level later,
  and 40 dB keeps 60 / 65 dBmV at about −29 / −24 dBm. It guards against
  overload; it is not a proven damage limit for the dongle. The cost is a
  quieter signal, below the target: about −49 to −39 dBm for a box at 40–50
  dBmV, and about −65 dBm at 24 dBmV. If the box cannot be received with 40 dB
  fitted, log it and ask Marshal before going lower.
- **QAM leg: start with all 39 dB fitted, then remove.** A 45 dBmV/ch SEM
  through a 3-way combiner (about 6 dB) and the diplexer (0.7 dB typical)
  then lands at about −0.7 dBmV at the box. A 35 dBmV/ch SEM gets there with
  the 10 dB pad removed. The brief's 20 dB pad alone would leave both above
  the −10…+5 dBmV window.
- **OOB leg: about −5 dBmV at the box** (−5 dBc against the QAM). Set it with
  TX gain, starting at minimum, and the P0-2 step attenuators, with the
  bandpass filter in line. The optional 6 dB pad does not replace metering.
- **Dummy load first.** Meter and log the QAM and OOB legs at COMBINED into a
  75 Ω dummy load before the box is connected.

**Diplexer isolation is typical, not guaranteed.** Holland's
[catalog, p. 47](https://www.hollandelectronics.com/wp-content/uploads/2024/01/Holland-Catalog-LoRes.pdf)
gives the SBD 25 dB of rejection each way, typical. Measure it at the bench.
**40 MHz is the hard limit for upstream channels** (Marshal, 2026-12-25:
"yes, 40 MHz is the hard limit"). The whole occupied channel must fit
within it, not only its center (#210). The SBD's specification table ends the
sub leg at 40 MHz and gives nothing for 40–54 MHz, although the catalog's
description says 1–42 MHz.

**Rejected**

| Part | Why |
| --- | --- |
| Satellite/OTA diplexer (e.g. MIXER CS-101UV, 5–800 / 950–2050 MHz) | Crosses over near 900 MHz, so it gives no TX/RX isolation here |
| Holland SBD-88 / SBD-204 (DOCSIS variants) | Forward passbands start at 102 / 258 MHz and would reject the 70–100 MHz hunt carriers. Those two figures are from Marshal's brief; no source has been found for them |

**Return-leg filters: conditional only.** A 42 MHz F-type low-pass if FM
overload shows on the return capture; an AM-broadcast reject filter if AM
images show. This covers the return leg alone. The transmit bandpass filter
(P0-2) is mandatory: it sits on the OOB leg before the combiner, and the OOB
level log is taken with it in line.

- **Serves:** G5 (W7). Buying these parts is opportunism. The return receiver
  (P2-1) meets one of the three G5 entry criteria, "upstream-RX SDR in hand".
  That does not open the gate: G2 must still pass and the W7 work must be
  scheduled. The other parts meet no entry criterion.

---

## P3 — Optional / escalation only

### P3-1. GPSDO

- Only if d 02 ever shows carrier drift (F4 escalation path, not a
  default buy). A TCXO-upgraded radio is the first remedy — note the
  LibreSDR (P3-4) already ships a 0.5 ppm-class VCTCXO, which may
  retire this item entirely if it is the radio in use.

### P3-2. Extra capture-rig units

- Second camera/capture card when more than one box runs experiments
  concurrently, or for Interconnect hub telemetry (post-G6 pattern).

### P3-3. O1 surplus watch — zero planning weight

- OM-2000 (conformance reference), DAC-6000 (R11 escalation only), RADD,
  TvPC/MCSC cards (side quest), spare **SEM V8 507199-002** (ACP-less;
  clear-tier redundancy, r4 F4-2) or another -001 (full redundancy).
  Logged by the research desk; buy on sight, plan on nothing.

### P3-4. LibreSDR, networked (logged 2026-11-22, status updated 2026-12-27)

- **Source listing:** AliExpress item 3256807990830574 (~$120–180 class
  at logging; other sellers list up to ~$260–320 — verify seller,
  returns, and current price before any order).
- **What it is:** PlutoSDR-firmware-compatible clone — AD9363
  transceiver + Zynq 7020, runs the unofficial Pluto firmware port, so
  the project's flowgraph (SoapyPlutoSDR by default, gr-iio as the
  alternative) and libiio tooling work unchanged.
- **Why it fits this project:** native **70 MHz–6 GHz** range (the
  whole hunt table with no firmware hack); 0.5 ppm-class VCTCXO +
  external reference option (drift answers P3-1); built-in Gigabit
  Ethernet (network-attached like the SEM — the flowgraph host reaches it
  over the network with no USB passthrough, and it can be racked away from
  the host);
  second RF channel accessible for a future TX/RX split above ~70 MHz (it
  cannot receive the 5–42 MHz return band, P2-1).
- **Caveats (bench before trust):** a review observed a TX center (LO)
  spike in DATV testing absent on a genuine Pluto — for our narrowband
  QPSK carrier that spike sits mid-channel, so the P0-1 metering rule
  (dummy load, spectrum + level log) applies in full; seller variance
  and a thinner support trail than genuine Analog hardware; Ethernet
  support varies by software stack (verify SoapyPlutoSDR and gr-iio over
  the network before relying on it; SoapyPlutoSDR through the
  [host service](runbook/oob-tx-host-service.md) with
  `device = "libresdr"`, dummy load first).
- **Status:** not known to be on hand; no buy is implied. Marshal's
  2026-12-24 list and the #206 brief name a LibreSDR, but the radio at the
  bench is a B220 by USB (2026-12-26, P0-1). Whether there is a networked
  LibreSDR as well is not known. This section does not describe the B220.
  Possible roles: (a) an OOB TX radio (P0-1), if its level log
  and flowgraph/Ethernet fit make it the bench-chosen primary;
  (b) a second radio where full-duplex + Ethernet is worth having above
  ~70 MHz, never the upstream receiver;
  (c) the Interconnect hub radio (Appendix A), where its Ethernet
  native placement is the best fit of any radio on this list.

### P3-5. Commercial / purpose-built watch (logged 2026-11-22)

Survey of commercial hardware designed for this job class. **All
zero-planning-weight watch entries** — the SDR path and the SEM already
cover every function below cheaper; these are opportunism, fallback
depth, and benchmarks.

**A. Period GI gear — literally designed for this (extends O1):**

| Unit | Role if found |
| --- | --- |
| OM-1000/2000 | The real OOB modulator — TS in over UDP/IP or RS-530, proper 55-1 carrier out. The ultimate conformance reference for our SDR chain; worth real money to the project if one surfaces cheap |
| RPD-1000/2000 | STARVUE upstream demod — the G5 return path done in period hardware |
| DAC-6000 / RADD-6000 | R11 escalation only (message ground truth if discovery stalls past the M1 timebox) |
| DLS / KLS-1000 / NC-1500 | Completeness; documentation and mating-ops value |

**B. Metrology-grade modulator — DekTec DTA-2115B** (predecessor
DTA-2115, discontinued): all-standard PCIe test modulator, fully agile
**32–2186 MHz** (whole hunt table natively), DVB-S QPSK at
0.088–85 MBd with programmable roll-off, plus an **arbitrary I/Q sample
playback mode** (0.088–85 Msps via StreamXpress/DTAPI) that could take
GNU-Radio-computed 55-1 baseband straight to RF. Lab-grade specs:
−116 dBc phase noise @ 10 kHz, ±0.5 ppm, 10 MHz/1pps sync input, MER
≥42 dB. Price reality: the DTA-2115-GOLD bundle listed at **€6,960**
(no stock). **Verdict: the money-no-object correct instrument and a
terrible purchase against a radio already on hand** — logged as the signal-quality
benchmark and as a rent/borrow candidate if the SDR chain ever needs an
independent reference transmitter.

**C. Commercial QAM alternatives — SEM-spare / hub class:**

| Unit | Notes |
| --- | --- |
| DekTec DTE-3114 | Standalone **quad QAM-A/B/C** modulator, TS-over-IP in, GigE with IGMP + SNMP, agile 36–1002 MHz — same network-attached shape as the SEM; slots into the r4 F4-2 W4 fallback chain and the hub QAM list |
| Carrier-grade edge QAMs (Vecima, Harmonic NSG class) | MPTS-over-GigE in, many QAMs out; surface on surplus at hobbyist prices occasionally — check Annex B support and licensing state before buying |
| HDMI→QAM gadgets (Blonder Tongue, Thor, Pico) | Pragmatic but period-wrong; already the hub fallback in the Interconnect spec, unchanged |

**D. Receiver-side verification instruments:** cable field meters
(VIAVI/JDSU DSAM class) — QAM MER/BER with constellation views, sweep,
ingress analysis, return QAM generator; some DSAM-era units reportedly
carried forward-data-channel checks for DSG plants — **unverified:
confirm FDC capability against the specific firmware before buying**.
DekTec's professional cable receiver line (54–1002 MHz, J.83 A/B/C,
MER/SNR/BER metrology + Xpect monitoring) is the bench-grade version.
Verdict: convenience instruments for level logs and leakage sweeps; the
RTL-SDR (P2-1) already covers the cheap version of this job.

**E. S-A/Cisco DNCS-era gear:** wrong wire format (55-2 ATM/DSM-CC) —
relevant only to the far-future second front in the S-A ecosystem spec;
not watched.

---

## Appendix A — Interconnect hub kit (post-G6, no schedule weight)

Per the Interconnect spec §3, per hub: SBC (RPi 5 / x86 mini-PC, 8 GB
class), OOB radio chosen from the P0-1 radios by the bench level log
(**LibreSDR** (P3-4) has the Ethernet-native placement that suits an
unattended hub; a Pluto, a HackRF clone or, once supported, a B220 are the
other options) — QAM source in preference order
(surplus SEM 507199-002 → DekTec DTE-3114 or carrier-grade EQAM
[P3-5 C] → HDMI→QAM gadget → GNU Radio QAM on a second SDR), mini F3-7
chain (combiner, tap, attenuator, dummy loads, RG6), optional RTL-SDR +
capture rig for R4 return path, optional smart PDU for remote box
power-cycling. R1 is a loopback bench kit — much of it borrows from the
master bench.

## Appendix B — Estate verification checklist (before any P1/P2 order)

1. SEM bench (E4): SFP cages populated? QAM/UC count matches listing
   (8/4)? Firmware rev + FPK license selectable? First-contact archive
   taken (SEM-EM jar + MIBs → git/git-crypt)?
2. Analog plant (only if STARFONE, S1, is taken up; P2-2): mgetty NAS line
   count vs fleet; modem inventory.
3. Census (E3): sacrificial unit picked; board rev → flash package →
   P0-4 clip variant confirmed; BDM header present/absent; battery
   states logged; instrumented DCT2500 designated (or absence recorded,
   r3 F3-8).
4. RF bench: chosen primary carrier from census d 02 observations;
   filter ordered for *that* carrier; the G0.5 level log decides P0-1's
   primary.

*Cross-references: Reproduction Plan §8 (stack + original buy list),
Milestones & Stage Gates §4 (E-tracks) and §6 (tool stack), reviews r3
(F3-2/F3-3/F3-7) and r4 (F4-1/F4-2/F4-3/F4-4/F4-7).*
