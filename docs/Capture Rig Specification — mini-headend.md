# Capture Rig Specification — mini-headend

**The E1 enabling track: how a sacrificial DCT2000-class box is read by a PC with no human in the loop**

- **Date:** 2026-11-23
- **Status:** Proposed (E1 design). Consolidates and extends the capture-rig
  kit in the Hardware Acquisition List (P0-3). Items marked *open* need a
  bench check before this spec is treated as settled.
- **Parent docs:** `mini-headend Project Overview` (§8 document map),
  `Project Milestones & Stage Gates` (§4 E1 row, §6.3 capture-rig tools),
  `Hardware Acquisition List` (P0-3 capture rig; rev 5 radio note),
  `Management Console Specification` (§4.3 Discovery Lab),
  `ADR-002` (traffic class C5 for lab injection)
- **Direction:** Marshal, 2026-11-23 (E1 scope, signal-source map and open
  items as recorded below).

---

## 1. Purpose

E1 is an enabling track. Its **done** condition feeds **G1 entry**: a
capture rig that produces files into `lab/captures/` for three sources at
once — the front-panel LED, the on-screen d-screens, and the DCT2500 RS-232
console — with OCR accuracy spot-checked against manual d-screen readings.

The rig exists so that **each experiment iteration needs zero human
interaction**: a template goes out, the box's response is recorded from
every surface it exposes, a verdict is written, and one commit records the
run. Without it, the connect-message search depends on a person reading the
front panel after every injection (Hardware Acquisition List P0-3, r3 F3-2).

E1 adds no RF path. The OOB carrier is still produced by the flowgraph into
a terminated, dummy-load-first plant (AGENTS.md §7). The capture rig reads
the box, and presses its remote-control buttons to open the screens it reads
(§3.4).

## 2. Signal-source map on the box

| # | Source | What it shows | Electrical tap? | Direct-to-PC path |
| --- | --- | --- | --- | --- |
| (a) | **Front-panel 7-segment LED** | E-codes such as `E 00`, `E 09`, `E 11` | **None.** The only surface with no electrical tap | USB camera → OpenCV + Tesseract (§3.3) |
| (b) | **On-screen d-screens** on the composite video out | Diagnostic screens `d 01`, `d 02`, `d 10`, `d 14`, `d 15`, `d 16` (payload map in §4) | Video output of the box | RCA composite → USB capture card (§3.1) |
| (c) | **RS-232 diagnostic console** (DCT2500) | Console text; the highest-fidelity text source | Serial port | RS-232 → USB-serial adapter (§3.2) |

Notes on the map:

- The d-screens are rendered on video out. The brief's "composite/RF video
  out" is served here by composite. An RF-only path would need a tuner in
  front of the capture card, which is outside the P0-3 kit (open item CR-3).
- The table lists what the rig reads. The rig also has one input to the box: an
  **infrared remote sender** (§3.4), because the d-screens in (b) open only
  after a button sequence.
- The RS-232 console exists on DCT2500s. The Hardware Acquisition List
  records that the fleet includes DCT2500s. The per-box-type connector and
  RAC inventory is open (CR-2), so this spec does not claim the console on
  any other box type.

## 3. Direct-to-PC capture paths

### 3.1 Composite to USB capture card (the d-screens, no camera)

The d-screens are read **direct to the PC via RCA**. A composite-to-USB
capture card is the path. No camera is involved.

- Driver: v4l2 (Milestones §6.3). One frame is grabbed on each screen change
  and on each harness timeout.
- Each frame is stored raw, with a hash, next to the experiment's other
  captures (§6). Text is extracted with the OCR pipeline in §5.
- The Hardware Acquisition List P0-3 entry "Composite/HDMI capture card"
  is the kit item. HDMI is accepted only where the video output is HDMI.

### 3.2 RS-232 to USB-serial (the console, highest fidelity)

The DCT2500 diagnostic console is scraped over **RS-232 to a USB-serial
adapter**. A null-modem cable or adapter is used where the port requires.

- Driver: picocom with expect scripts (Milestones §6.3, the fleet's
  instrumented tier per r3 F3-8).
- The raw byte stream is logged with timestamps. This is the reference
  against which the camera and the capture card are checked when both exist.
- Where the console is present it is the first choice for diagnostic text.
  Where it is absent, §3.1 and §3.3 carry the load.

### 3.3 Front-panel LED to USB camera (the only surface without a tap)

The front-panel 7-segment LED is read by a **USB camera** running OpenCV and
Tesseract. This is the **only** source of the three with no electrical tap,
so the camera is the one dependency the rig cannot avoid unless open item
CR-1 resolves (the serial console mirrors the LED).

- The camera is a fixed-focus, macro-capable unit aimed at the sacrificial
  box's front panel (Hardware Acquisition List P0-3).
- The region of interest is calibrated once per box type and stored with
  the box-type notes, not with the box instance.

### 3.4 PC to infrared remote sender (opens the d-screens)

Marshal approved adding an infrared remote sender to the rig on 2026-12-25
(orchestrator session: "2 is a good idea", answering "May we add an infrared
remote sender to the capture rig (#45)?"). Without it a person has to press the
buttons that open the diagnostics, and the zero-interaction purpose (§1) is not
met.

- The harness sends the diagnostics entry sequence with it. §4.1 gives that as
  POWER, then OK within 2 seconds. That is hypothesized until CR-5 confirms it.
- Sending a button press proves nothing by itself. The harness checks the
  **title** of the grabbed screen (§4.1). If the expected screen did not open,
  the experiment fails; it is not skipped.
- No model is chosen, and no remote code set has been checked against a box
  (CR-7).

## 4. d-screen payload map

Each d-screen carries a payload the harness reads. Field layouts are taken
from the manuals and are **hypothesized** until a spot-check of OCR output
against a manual reading confirms them (E1 exit).

| Screen | Payload read | Used for |
| --- | --- | --- |
| `d 01` | Authorization reason | Canary (`AUTH` check, AGENTS.md §6); enrollment steps |
| `d 02` | Carrier and data lock; `PID 1 received` | G1 core-tier exit: data activity and carrier lock |
| `d 10` | Download module set | Code-download experiments (G4) |
| `d 14` | Connect type; PID and message counters | G1 full-tier exit: connect type logged; per-experiment delta |
| `d 15` / `d 16` | PAT and PMT contents; GI CA descriptors | PSI/SI validation (r4 F4-6); d 15 is the nightly canary scrape |

Any screen that shows a serial number or a Unit Address is a
**box-identifying** capture (§6, git-crypt tier).

The `d` numbers in this table are DCT2000 numbers. §4.1 records a source
that numbers some of the same screens differently.

### 4.1 Vendor field reference (Motorola GBI)

**Source.** *Motorola General Business Information, Set Top Box, Rev. 2.2,
2005* (the GBI), a vendor technician training deck. It is a Motorola
copyright document and is not committed; only facts are recorded here, in our
own words. Only a text extraction of it was used; the deck itself is an
acquisition item
([Prior Art §6.1](Prior%20Art%20&%20External%20References%20—%20mini-headend.md#61-acquisition-plan-dct2000-prior-art)).

**Status: unchecked transcription**, not box-verified. The facts this
section takes from the GBI, field meanings included, came from a text
extraction of the deck and have **not been independently checked against
it**, so none of them is `documented` yet: until a fact has been compared
with the deck, treat it as `hypothesized`. How a screen is laid out, spelled
and numbered on a given box stays `hypothesized` even after that comparison,
until a capture from that box confirms it. The identifiers and module names
in the extraction are DCT2500 ones; do not assume another box type shows the
same screens or fields. The DCT2500 identifiers from d 01 are in the
[Reproduction Plan §4.3](Oob%20Reproduction%20Plan%20—%20mini-headend.md#43-motorola-model-feature-matrix-gbi).

#### Entering the diagnostics

Press POWER to turn the box off, then within **2 seconds** press OK on the
remote or SELECT on the front panel. Community sources give a looser
description ([Prior Art §3.1 and §3.2](Prior%20Art%20&%20External%20References%20—%20mini-headend.md)),
so confirm the sequence on the box (open item CR-5).

#### Menu and numbering

| `d` | Title | `d` | Title |
| --- | --- | --- | --- |
| 01 | General Status | 12 | Interactive Info |
| 02 | OOB Status | 13 | MAC Frequency Table |
| 03 | In Band Status | 14 | Control Channels |
| 04 | Audio/Video Status | 15 | Message Types |
| 05 | Unit Address | 16 | In Band PAT |
| 06 | Firmware Version | 17 | In Band PMT |
| 07 | Current Channel Status | 18 | Task Status |
| 08 | Renewable Security | 19 | USB Status |
| 09 | Upstream Modem | 20 | IB MCA Status |
| 10 | App Code Modules | 21 | Keyboard/LED |
| 11 | Memory Config | | |

The same title can carry a different number on another box:

| Title | DCT2000 number | GBI number |
| --- | --- | --- |
| Message Types | `d 14` | `d 15` |
| In Band PAT | `d 15` | `d 16` |
| In Band PMT | `d 16` | `d 17` |
| Task Status | `d 17` (community only) | `d 18` |

The DCT2000 numbers come from the
[Reproduction Plan §3.1](Oob%20Reproduction%20Plan%20—%20mini-headend.md#31-what-the-dct2000-installation-manual-pins-down-in-hand-2026-11-22)
and, for Task Status, the community screen list in
[Prior Art §3.2](Prior%20Art%20&%20External%20References%20—%20mini-headend.md).
The GBI numbers for Message Types, PAT and PMT match the ones the plan
reports from the DCT2500 manual.

**Harness rule.** A screen number means something only together with the box
type. The harness identifies a grabbed screen by its **title** and records
the box type with it. This applies to the nightly canary: its `d 15` scrape
is the PAT screen in DCT2000 numbering and the Message Types screen in GBI
numbering.

#### d 01 and d 02

d 01 General Status carries the platform, family and model identifiers, the
tuner type and the remodulator channel.

| d 02 OOB Status field | Values | Meaning |
| --- | --- | --- |
| DATA | `*` | Marked while OOB data is being received; normally steady |
| EMM DATA | `*` | Marked when EMM data is received; normally intermittent |
| SNR | dB, plus GOOD / FAIR / POOR | OOB signal-to-noise ratio and its quality label |
| CARRIER LOCK | YES / NO | OOB carrier lock |
| COUNT | number | Goes up on each loss of OOB connectivity |
| HUNT MODE | NONE when locked | Hunt state (dwell and triggers: Plan §3.1) |
| CUR FREQ / LKC | frequency | Current frequency and last-known carrier |
| EMM PRVDR ID | `0x0001` shown | EMM provider ID; our stream uses 0x0000 or 0x0001 (AGENTS.md §8) |

Two consequences for the harness, both to be confirmed on the box: one frame
can miss an intermittent EMM DATA mark, so an EMM activity check takes
repeated grabs; and a COUNT that rose between two grabs records a drop that
neither grab shows.

#### d 03 In Band Status

| Field | Values | Meaning |
| --- | --- | --- |
| CARRIER LOCK | YES / NO / ANALOG | In-band carrier lock |
| PCR LOCK | YES / NO | Program clock reference lock |
| SNR | dB, plus quality label | In-band signal-to-noise ratio |
| MODULATION MODE | Analog / QAM64 / QAM256 | Modulation of the tuned channel |
| SHORT TERM ERROR COUNT | 0 to 65535 | FEC errors in a 5-second interval; cleared every 5 s |
| LONG TERM ERROR COUNT | number | FEC errors in a 24-hour interval; cleared every 24 h |
| TUNED FREQ | MHz | Tuned frequency |

Both error counts reset on their own interval, so every grab is timestamped.

#### d 07 Current Channel Status

| Field | Values | Meaning |
| --- | --- | --- |
| State | CONNECTED / NOT | Connection state |
| Type | ANALOG / DIGITAL | Channel type |
| CLR / ENC / FPK | one of the three | Clear, encrypted, or Fixed Program Key |
| Status | AUTH / Not A | Whether the channel is authorized |
| Preview, Purchasable, Purchased | YES / NO | Purchase flags |
| EPOCH Num / Type | not given | Epoch number and type |
| Auth Reason | not given | Authorization reason |
| Service / Status / ID, CH, Tuned Freq | not given | Service identity, channel and frequency |

The GBI places an authorization reason here; the table in §4 reads it from
`d 01`. Which screen the canary reads is settled on the box (CR-5).

#### d 09 Upstream Modem

Headed `STARVUE II DIAGNOSTICS`.

| Field | Values | Meaning |
| --- | --- | --- |
| STATUS | DISABLED, `-`, `t` | One-way box, idle, transmitting |
| FREQUENCY | MHz (8.096 shown) | Upstream frequency |
| LEVEL | dBmV, ±5 dBmV; range 24 to 60 | Upstream RF transmit power |
| IPPV | ENABLED / DISABLED, UNSENT count | Impulse pay-per-view state and unsent purchases |
| LAST POLL REQ / ACK | timestamps | Matching times mean the box is answering polls |

#### d 10 App Code Modules

The deck's status values, spelled as the extraction gives them: LOADING,
DELETED, ENABLING, DSABLING, DISABLED, DELETING, POSTPND, ENNORUN and
DISNORUN. Its examples, `00c-2500 v03.18` and `TV_Guide v75.22`, both show
**ENABLED**, which is not in that list. The DCT2500 user guide
([Prior Art §3](Prior%20Art%20&%20External%20References%20—%20mini-headend.md#3-box-side-hobby-documentation))
also names DOWNLD. Treat the list as incomplete.

#### d 12 Interactive Info

| Field | Meaning |
| --- | --- |
| IP, UPM | As labelled on screen |
| UPSTREAM / DOWNSTREAM ID | Upstream and downstream identifiers |
| STATE | Sign-on state; RUNNING is healthy (other states: Plan §3.1) |
| MAC ABORT CNTR | MAC abort counter |
| GOOD / ERROR PACKETS | Packet counters |
| SOCKET PORT STATE (ports 0 to 5) | UNUSED, or an active state |

The plan reports socket port states on `d 13` from the DCT2000 manual. Treat
a `d 12` grab as box-identifying (git-crypt tier) until its address and
identifier fields have been classified.

## 5. OCR pipeline

1. **Input.** Camera frames of the LED digits (§3.3); capture-card frames of
   the d-screen text (§3.1).
2. **Pre-processing (OpenCV).** Crop to the calibrated region of interest,
   deskew, threshold. Calibration is per box type and is stored with the
   box-type notes.
3. **Recognition (Tesseract).** Trained with a **character whitelist** on
   E-codes (`E 00`, `E 09`, `E 11`, and the rest of the manual set) and on
   d-screen digits. Free text is not recognized. A whitelist keeps a
   misread from producing a plausible wrong code.
4. **Output.** One structured record per frame: source, timestamp, frame
   hash, recognized string, and per-field confidence. The record is the
   machine-readable form; the frame is the evidence.
5. **Acceptance.** At E1 exit, OCR output is spot-checked against manual
   d-screen readings. The sample size and method are set at E1 exit (open
   item CR-4). A claim about box state is made only from the raw capture,
   never from the OCR record alone (AGENTS.md §2).

## 6. Harness contract

**Flow.** A message template goes out through the SDR, the box responds, and
the three capture paths record the response. The flow is:

```
message template (oob-msg, status + template hash)
   -> class C5 injection through the command layer (ADR-002 §7)
   -> pacer -> flowgraph -> SDR (chosen at the G0.5 bench)
   -> box
   -> capture paths: (a) LED camera, (b) d-screen capture card, (c) RS-232 console
   -> lab/captures/<experiment>/  (raw frames, serial log, OCR records, manifest)
   -> verdict -> one commit
```

**Files.** Each experiment writes one directory under `lab/captures/`. It
holds the raw frames, the serial log, the OCR records, and a manifest that
names the template hash, the box, and the timestamps.

**Encryption tier.** A capture that shows a serial number, a Unit Address,
or any other box-identifying value goes in the **git-crypt tier** (AGENTS.md
§5). The first box captures land encrypted (Milestones G1 entry). Nothing
identifying is committed in plaintext.

**Commit rule.** One commit per experiment, with the shape *message template
hash → box response (OSD state and scraped diagnostics) → verdict*. The
commit uses the `lab(exp):` prefix (AGENTS.md §6). The protocol document
grows from these commits, not from notes.

**Reset actuator.** Zero interaction also needs a way for the harness to
power-cycle the sacrificial box. The optional smart PDU in the Hardware
Acquisition List is the candidate. Without an actuator the rig still
captures, but a person must reset the box, and the zero-interaction purpose
is not met (open item CR-4 covers the choice).

**Safety.** The rig adds no RF path and no destructive box operation. An
experiment that does involve a destructive operation (cold initialize, code
download, flash write) runs on the sacrificial box only, with typed
confirmation from Marshal (AGENTS.md §7).

## 7. Open items

- **CR-1 (bench-verify).** Does the DCT2500 RS-232 console mirror the
  front-panel LED codes? If it does, the camera dependency in §3.3 can be
  removed for those codes. Check on the sacrificial box before the camera
  is treated as required for every code.
- **CR-2.** Per-box-type connector and RAC inventory: which box types expose
  composite video out, an RS-232 console, and which connector and RAC
  variant they use. The fleet census (E3) feeds this.
- **CR-3.** An RF-only video path for any box without composite out. This is
  not in the P0-3 kit and needs a tuner in front of the capture card.
- **CR-4.** The OCR spot-check method and sample size, and the choice of
  reset actuator for the harness (§6). Both are set at E1 exit.
- **CR-5 (bench-verify).** Confirm on the sacrificial box, from captures:
  the diagnostics entry sequence and its time window; the screen numbers and
  titles; the field spellings in §4.1; which screen carries the
  authorization reason; and where `PID 1 received` appears (the §4.1 `d 02`
  fields do not include it).
- **CR-6.** Many §4.1 values are words (status and state names), while the
  §5 whitelist covers E-codes and digits. Decide how the OCR pipeline reads
  them without letting a misread produce a plausible wrong value.
- **CR-7 (bench-verify).** Choose the infrared sender (§3.4), and find the
  remote codes each box type answers to. Confirm on the sacrificial box that the
  entry sequence arrives inside its time window and opens the right screen.
