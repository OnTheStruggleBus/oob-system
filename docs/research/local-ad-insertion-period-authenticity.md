# Local ad insertion at a DCT-class digital cable headend, 1998–2005

- **Date:** 2026-12-12
- **Author:** oob-expert (research desk)
- **For:** Marshal's MVP pack decision on **D5** — where in the Oob signal
  chain local commercial insertion happens. The orchestrator recommended
  **pre-mux segment substitution inside `oob-playout`** for MVP, with no
  SCTE 35 cue injection into the TS; Marshal asked for period context
  before ruling.
- **Handoff on acceptance:** oob-architect (the splice-point design that
  D5 settles) and oob-po (Programming & Ad Management Specification §4
  wording).

## Method

Primary sources read: the General Instrument / Reem Safadi patent
US6487721 (filed January 1998, issued November 2002) on digital
advertisement insertion in a bitstream, which is a direct period
primary source for GI/Motorola's own headend architecture; the Wikipedia
entry on SCTE 35 for the standards lineage (secondary, used for dates
and the SMPTE 312M → SCTE 35 chain); Society of Cable
Telecommunications Engineers (SCTE) webstore pages for ANSI/SCTE 30, 35,
67, 104, 118-1/-2/-3 (**all paywalled** — summaries from preview pages
and vendor explainers); Multichannel News / NextTV trade coverage
1999–2007 (SeaChange, Imedia, Terayon CherryPicker, BigBand BMR, nCube,
LIMT/Channelmatic, Adtec); and the Encoding & Transport and Programming
& Ad Management Specifications in the Oob repository for the current
design assumptions.

Secondary sources flagged but **not fetched in full** (NCTA technical
papers' PDFs returned the archive landing page from WebFetch, not the
paper body; the body is public but needs direct PDF retrieval, see
§7): the 2000 NCTA paper "Local Commercial Insertion in the Digital
Headend" (Kar, Narasimhan, Prodan — CableLabs / Motorola Broadband /
Terayon); the 1998 NCTA paper "Digital Program Insertion for Local
Advertising"; the 2004 NCTA paper "Advertising Insertion and VOD — a
Match Made in Heaven" (Jay Schiller, nCube). Their abstracts and
author affiliations were readable; their architecture sections were
not.

Confidence labels used below follow the oob-expert role file:
**documented** (primary source read), **community-corroborated**
(multiple independent trade-press accounts), **single-source** (one
trade-press account), **speculation** (reasoned inference).

## 1. Period reality: how local ads were actually spliced into a DCT-class digital headend

### 1.1 The dominant period architecture — post-mux bitstream splicing

**Documented (US6487721, Safadi / General Instrument, filed 1998-01-30,
issued 2002-11-26):** at a GI/Motorola headend of the late 1990s, local
ad insertion was designed to happen on the **compressed MPEG-2 multi-
program transport stream (MPTS)**, after the encoder/multiplexer and
before the encryptor/modulator. The patent names three co-operating
blocks and places them in this order at the cable headend:

> transcoder (demodulates and decrypts the satellite feed) → inserter /
> splicer (220) → encryptor/modulator → plant

The splicer "operates on the compressed MPEG-2 transport stream. Cue
commands sit in the transport layer, so the inserter can find them
without decoding several layers of the stream." Commercials come from a
local **ad server (230)** holding pre-compressed MPEG-2 content, and a
**scheduler/controller (260)** coordinates. ([US6487721 — Apparatus and
method for digital advertisement insertion in a
bitstream](https://patents.google.com/patent/US6487721)) This is a
primary GI/Motorola source that predates SCTE 35 and uses SMPTE 312M
syntax as its cue carrier — exactly the window the Oob fleet lived in.

**Community-corroborated** across 1999–2003 Multichannel News /
NextTV / TV Technology coverage: the splicer is a separate stage from
the mux, it swaps PIDs on the compressed stream, and the ad server
stores and clocks the commercial out at the right moment. ([Digital
splicing — TV Technology, May 2007](https://tvtechnology.com/news/digital-splicing),
[Business Models: Digital program insertion — TV Technology,
2002](https://tvtechnology.com/miscellaneous/business-models-digital-program-insertion),
[Splicing Local Ads Digitally: Part 1 — Leslie Ellis, Multichannel News,
19 May 2003](https://www.nexttv.com/news/splicing-local-ads-digitally-part-1-142278),
[Local-Into-Digital Ad Splicing, Part Two — Multichannel News, 2 June
2003](https://nexttv.com/news/local-digital-ad-splicing-part-two-157272))

In picture form:

```text
  network sat feed ─► IRD/transcoder ─► digital mux/groomer ─┐
                                                              │ MPTS
                                                              ▼
                      ┌───── SCTE 35 cue in the TS ─────► bit splicer ──► scrambler ──► QAM ──► plant
                      │                                       ▲
  spot library  ──────┴──── SCTE 30 (server↔splicer) ─────────┘
  (ad server)
```

### 1.2 The other three methods seen in the field

- **Analog ad insertion carried forward into digital** (common in
  small operators and transition-era MSOs). The network feed is
  decoded to baseband NTSC, a conventional analog splicer swaps the
  commercial (Channelmatic / LIMT / Adtec hardware), then a local
  encoder re-compresses the resulting NTSC for QAM carriage.
  **Community-corroborated** by trade coverage: Cable One used Adtec
  for systems under 25,000 subscribers; LIMT acquired Channelmatic in
  1997. CableLabs noted the cost — placing local digital encoders
  after analog insertion gear can "triple the number of encoders
  required in headends with numerous commercial insertion zones."
  ([Insertion Firms Target Digital Streams — Multichannel News,
  Dec 1999](https://nexttv.com/news/insertion-firms-target-digital-streams-139087),
  [Local Ad Insertion: Smaller Ops Need Different Tools —
  Lightwave](https://lightwaveonline.com/broadband/article/55022941/local-ad-insertion-smaller-ops-need-different-tools))

- **Pre-mux segment substitution at the playout layer.** **Not
  documented as the period practice at a DCT-class headend.** Local
  ad avails belonged to downstream cable operators acting on a
  national network's feed that arrived already muxed; swapping at the
  playout authoring layer would have required re-origination that the
  operator did not own. Where it did happen was at the **network**
  side (e.g., a broadcaster inserting into its own feed before
  distribution) — a different player in the chain than the cable
  operator Oob is reproducing. **Speculation (clearly labelled):**
  the only spots a 1998–2005 cable operator reliably inserted
  pre-mux were on a **local origination (LO) channel** — the
  community-access style channel the operator produced itself; there
  the operator was the playout authority and could substitute at the
  authoring layer. That is a small fraction of the avail inventory.

- **SCTE 35 cue on the program TS, downstream splicer acts on it.**
  Post-ratification practice at MSO scale (SCTE 35 and 30 both
  approved 2001). ([SCTE OKs DPI API — Lightwave Online, Sep
  2001](https://lightwaveonline.com/broadband/article/55022734/scte-oks-dpi-api))
  The CableLabs/SCTE community had worked on this since 1998; SCTE 35
  descends from **SMPTE 312M**, which was built for near-seamless
  splicing of constant-bitrate MPEG-2 but "not well suited to cable's
  statistical multiplexing environment," so SCTE's DPI ad hoc group
  adapted it. ([SCTE-35 — Wikipedia](https://en.wikipedia.org/wiki/SCTE-35),
  [Business Models: Digital program insertion — TV
  Technology](https://tvtechnology.com/miscellaneous/business-models-digital-program-insertion))

### 1.3 Which method at what scale

**Community-corroborated** by 1999 trade coverage:

- **Top-tier MSOs (Comcast, Time Warner, Cox, Cablevision, Charter,
  AT&T Broadband, etc.):** SeaChange SPOT System, holding **~80–85%
  of US local cable ad insertion by 2000**. SeaChange's own SEC
  filing calls the SPOT System "the leading digital advertisement and
  other short-form video insertion system for the multichannel
  television market in terms of installations in the United States."
  ([Insertion Firms Target Digital Streams — Multichannel News,
  Dec 1999](https://nexttv.com/news/insertion-firms-target-digital-streams-139087),
  [SeaChange SEC filings 10-K/10-KA
  2001](https://www.sec.gov/Archives/edgar/data/1019671/000092701601500628/d10ka.txt),
  [A SeaChange to VOD](https://www.nexttv.com/news/seachange-vod-86419))
  Early digital-stream insertion was an **add-on** to the existing
  SPOT analog gear, co-demonstrated in 1999 with Imedia's MPEG
  splicer (the "CherryPicker"). nCube was a "very distant second"
  and worked with Terayon on digital-into-digital insertion at the
  same 1999 show.
- **Mid-tier MSOs and large standalones:** BigBand Networks' BMR
  (Broadband Multimedia-Service Router) picked up digital ad
  splicing in the mid-2000s (Cox New England, Time Warner Cable
  Houston). ([Time Warner Cable selects BigBand Networks for Houston
  deployment —
  TVTechnology](https://www.tvtechnology.com/news/time-warner-cable-selects-bigband-networks-for-houston-deployment),
  [BigBand Adds Ad
  Splicing](https://www.nexttv.com/news/bigband-adds-ad-splicing-138229))
- **Terayon CherryPicker (DM 6400 Network CherryPicker)** —
  carried the Imedia lineage after Terayon bought Imedia for ~$100M
  in July/September 1999, then acquired by Motorola for ~$140M
  in 2007. ([Terayon Buys Imedia for
  $100M](https://nexttv.com/news/terayon-buys-imedia-100m-161474),
  [CB Insights — Imedia
  Corporation](https://www.cbinsights.com/company/imedia-corporation),
  [Motorola Completes Terayon
  Acquisition](https://www.nexttv.com/news/motorola-completes-terayon-acquisition-258937))
- **Small operators:** often continued analog-in-digital-out for
  cost reasons well into the mid-2000s, with Channelmatic / LIMT /
  Adtec gear or the analog SeaChange SPOT. ([Insertion Firms Target
  Digital
  Streams](https://nexttv.com/news/insertion-firms-target-digital-streams-139087),
  [Local Ad Insertion: Smaller Ops Need Different
  Tools](https://lightwaveonline.com/broadband/article/55022941/local-ad-insertion-smaller-ops-need-different-tools))

**Design consequence:** The period-authentic MSO-scale answer is
**post-mux bitstream splicing driven by SCTE 35 cues**. The
small-operator answer is **analog-in-digital-out**. Pre-mux segment
substitution at the playout layer is **not** the period headend
practice this project reproduces; it belongs to a network origin, not
to the cable-operator role Oob plays.

## 2. DCT2000-family role in SCTE 35 and local ad insertion

### 2.1 The box itself

**Community-corroborated** across SCTE 35 specification text (preview)
and multiple vendor explainers: SCTE 35 cues are a **headend-side**
signalling mechanism and the splice happens before the stream reaches
the box. The 2004 USPTO patent family US7913277 and successors
expressly note that "the SCTE 35 2004 standard does not provide an
approach for providing insertion instructions and/or other commands
to receivers" — the gap those patents fill is exactly the reason
to argue that pre-2004 cueing was never box-aware. ([US7913277 — Metadata
extraction and re-insertion
...](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7913277),
[US6487721](https://patents.google.com/patent/US6487721))

SCTE 35 cue PIDs carry MPEG `stream_type` 0x86 in the PMT (documented
public standard). The Oob Encoding & Transport Specification §7 is
already written on this basis and labels the DCT2000's reaction to a
0x86 stream as **hypothesized — the box is expected to skip it**;
that remains the honest status until a capture confirms it. In
period deployments, if a DCT2000 had choked on a cue PID the splicer
vendors would have been caught in interop testing in 1999–2001; they
were not, and the standard shipped.

**Confidence: documented (standards practice) + hypothesized (the Oob
box capture, still to be run).** This matches the Encoding & Transport
Specification's own labelling.

### 2.2 The resident guide (i-Guide, Passport Echo, Navigator, TV Guide Interactive)

**No documented instance** of a resident DCT2000-class guide app surfacing
local-ad-break awareness. Trafficking, avail management, as-run and
affidavit were headend-side functions in the period (SeaChange's
Advertising Management System, added 1999; the SCTE 118 family
formalising the traffic-system ↔ insertion-system interface later).
Local ads were invisible to the box: they arrived as regular video on
the same program PIDs, with no side-channel signalling the resident
guide knew how to read. ([SeaChange SPOT System SEC
filing](https://www.sec.gov/Archives/edgar/data/1019671/000092701601500628/d10ka.txt),
[ANSI/SCTE 118-3 preview
page](https://www.scte.org/documents/6945/SCTE_118-3_2019_R2024.pdf))

**Confidence: community-corroborated.** A conclusive negative would
need the three guide integration manuals (none in repo), but the
period practice is uniform enough across the trade coverage that
proposing a different model would need source rather than refusing it
would.

**Design consequence:** the DCT2000 box cannot distinguish a
pre-mux-substituted ad from a post-mux-spliced ad. **Box-visible
fidelity is identical for the two architectures.** The fidelity
difference lives entirely in the headend operator's experience.

## 3. Vendor and software landscape of the period (a short, citable list)

Useful names for the D5 ADR, so the Programming & Ad Management
Specification reads as a period reproduction rather than a modern
reinvention:

| Role | Products (period) | Source |
| --- | --- | --- |
| Ad server + analog splicer (market leader) | SeaChange **SPOT System**; SeaChange **Advertising Management System** (traffic, 1999); SeaChange **MediaExpress** (satellite spot distribution, early 2000) | [Multichannel News 1999](https://nexttv.com/news/insertion-firms-target-digital-streams-139087); [SeaChange SEC 10-K](https://www.sec.gov/Archives/edgar/data/1019671/000092701601500628/d10ka.txt); [SeaChange International, Inc. — Encyclopedia.com](https://www.encyclopedia.com/books/politics-and-business-magazines/seachange-international-inc) |
| MPEG bit splicer / stat mux / grooming | Imedia **CherryPicker** (acquired Terayon 1999); Terayon **DM 6400 Network CherryPicker**; BigBand **BMR Ad Splicing Gateway**; Scopus DPI; Harmonic/Divicom encoders with DPI | [NextTV: Terayon buys Imedia](https://nexttv.com/news/terayon-buys-imedia-100m-161474), [Scopus' DPI system](https://tvtechnology.com/equipment/scopus-dpi-system), [BigBand adds ad splicing](https://www.nexttv.com/news/bigband-adds-ad-splicing-138229) |
| Challenger ad servers (digital-into-digital) | nCube (acquired SkyConnect); Terayon in partnership with nCube | [Multichannel News 1999](https://nexttv.com/news/insertion-firms-target-digital-streams-139087), [Schiller NCTA 2004 abstract](https://www.nctatechnicalpapers.com/Paper/2004/2004-advertising-insertion-and-vod-a-match-made-in-heaven/download) |
| Analog insertion for small ops | Channelmatic (acquired by LIMT, Sweden, 1997); Adtec; Digital MoneyMaker | [Multichannel News 1999](https://nexttv.com/news/insertion-firms-target-digital-streams-139087) |
| GI/Motorola headend ad patent | **US6487721** (Safadi, GI, filed 1998-01-30, issued 2002-11-26) — the primary GI period source | [Google Patents](https://patents.google.com/patent/US6487721) |

**Standards and recommended practices worth naming in the ADR:**

| Standard | Role | Public ref |
| --- | --- | --- |
| **ANSI/SCTE 35** (first version 2001-12-14, from DVS 253; descends from SMPTE 312M) | Cue message in the MPEG-2 TS (`splice_insert`, `time_signal`, `segmentation_descriptor`); stream_type 0x86 in the PMT | [SCTE 35 2023r1](https://www.scte.org/documents/6710/SCTE_35_2023r1.pdf), [SCTE-35 Wikipedia](https://en.wikipedia.org/wiki/SCTE-35), [SCTE OKs DPI API — Lightwave Online](https://lightwaveonline.com/broadband/article/55022734/scte-oks-dpi-api) |
| **ANSI/SCTE 30** (2001, from DVS 380) | Digital program insertion splicing API — Ethernet/TCP, server↔splicer, PTS-timed; requires splicer/server clocks within ±15 ms | [SCTE 30 catalog](https://account.scte.org/standards/library/catalog/scte-30-digital-program-insertion-splicing-api), [ANSI+SCTE 30 2015 preview](https://webstore.ansi.org/preview-pages/SCTE/preview_ANSI+SCTE+30+2015.pdf) |
| **ANSI/SCTE 67** (recommended practice) | How to deploy DPI end-to-end | [ANSI/SCTE 67 2017 preview](https://webstore.ansi.org/preview-pages/SCTE/preview_ANSI_SCTE+67+2017.pdf) |
| **ANSI/SCTE 118** parts -1, -2, -3 | Program-specific ad insertion: traffic↔network, traffic↔insertion, data model | [ANSI/SCTE 118-3 2019 R2024](https://www.scte.org/documents/6945/SCTE_118-3_2019_R2024.pdf), [preview](https://webstore.ansi.org/preview-pages/SCTE/preview_ANSI+SCTE+118-1+2019.pdf) |
| **ANSI/SCTE 104** | Automation↔compression equipment interface (the step before SCTE 35 lands on the stream) | [ANSI/SCTE 104 2023 PDF](https://www.scte.org/documents/6939/ANSI-SCTE_104_2023.pdf) |
| **ITU-T J.181** (2001, revised 2004) | Cable DPI cueing — the ITU cousin of SCTE 35 | [GlobalSpec J.181](https://standards.globalspec.com/std/1237246/itu-t-j-181) |
| **SMPTE ST 312M** | The pre-cable splicing standard SCTE 35 descends from | referenced by [US6487721](https://patents.google.com/patent/US6487721) and the SCTE 35 Wikipedia entry |

**Confidence on the standards: documented (standards catalog pages
read); the normative text is paywalled** — see §7 open items.

## 4. Operator UX of the period

The six-pane picture of a cable ad-ops room circa 2000, assembled from
trade coverage:

- **Avail sheet** per channel, by daypart, counted in "avails per
  hour" — community-corroborated norms in trade press suggest 2–3
  breaks per half-hour and 4–6 minutes of total avail time per
  half-hour, with breaks counted and reconciled against the network's
  avail grant. The Programming & Ad Management Specification §4.1
  already labels those numbers **hypothesized**; this note does not
  move them.
- **Spot library** on a digital video server (replaced VTRs by the
  mid-1990s). ([Digital insertion Rides Simulcast Wave — Leslie Ellis,
  May 2005](https://nexttv.com/news/digital-insertion-rides-simulcast-wave-134541))
- **Traffic & billing** as a separate system (SeaChange AMS;
  pre-SCTE-118). The traffic desk's output is a **spot schedule**
  per channel per avail per daypart, fed to the ad server.
- **Make-goods** — an airing shortfall rolls into the next flight;
  **community-corroborated** as period practice, labelled **lab
  default** in the Programming & Ad Management Specification §4.3.
- **As-run log** — the ad server writes it; sometimes the splicer
  cross-logs. Reconciled against the schedule for billing.
- **Affidavit** — per campaign per flight, delivered to the
  advertiser. Fictitious in Oob (ADR-001 content rule).

This matches the console layout the Programming & Ad Management
Specification §5 already proposes (schedule grid and traffic view;
campaign and flight editor; spot library; avail calendar; as-run
viewer and affidavit export; ops board). The specification is
period-shaped already; D5 does not change that.

## 5. Pre-mux vs SCTE-35 trade-off, applied to Oob's MVP

| Dimension | Pre-mux segment substitution in `oob-playout` (orchestrator's MVP pick) | SCTE 35 cue + downstream bitstream splicer (post-mux) | File substitution at the Downlink (not an Oob function) |
| --- | --- | --- | --- |
| Period authenticity (operator UX) | **Low.** No period GI/Motorola cable headend worked this way; pre-mux belongs to the **network** role, not the **operator** role. | **High.** Matches the Safadi / GI patent and the whole SCTE 35/30 standards family; matches SeaChange, CherryPicker, BMR practice. | Belongs in the Downlink spec; contradicts Marshal's directive that local-ad is an Oob-side cable-operator function. |
| Period authenticity (box-visible) | **Identical to post-mux** — DCT2000 cannot distinguish them (§2). | **Identical.** | **Identical.** |
| Implementability at MVP | **Simplest.** Playout-layer substitution: a program's segment schedule is a list, swap entries, re-mux. No splicer stage. | **Moderate.** Needs SCTE 35 cue generation in `oob-mux` (already specified at Encoding & Transport §7), a splicer stage after the mux, a splicer↔ad-server API resembling SCTE 30, and GOP management at the splice point. | Out of scope for Oob by Marshal's directive. |
| Fit with existing Oob design | **Awkward.** `oob-playout` is a supervisor over ffmpeg/tsp sequencing per-service streams (ADR-002); it does not own the schedule or the ad model today. The spec has the "spot inventory, campaigns, flights, trafficking" chain in Programming & Ad Management §4 — that chain's output has to land somewhere, and that somewhere is logically a splicer, not the playout list. | **Good.** The Encoding & Transport Specification already assigns SCTE 35 to the mux (§7); the splicer slots in cleanly between the mux and the SEM, mirroring the Safadi patent's inserter(220) position. | n/a |
| SCTE 35 presence in the TS | **None.** The cue PID is dropped; evidence rule unaffected (nothing to show the box). | **Yes (stream_type 0x86).** Already planned in Encoding & Transport §7; keeps the box-skip-cue-PID hypothesis available for capture. | n/a |
| Risk of locking the design | **Yes.** If pre-mux becomes the only path, retrofitting a splicer later means moving the ad model out of playout and into a new stage — a substantial refactor. | **No.** The post-mux shape is the period model; both MSO-scale and small-op flows reduce to it. | n/a |

**Reading of the trade-off.** The MVP cost of the splicer stage is
**not zero but not large**: the schedule → cue → splicer path is the
same five-box picture the spec already carries (schedule DB → cue
generator in `oob-mux` → avail detector in a splicer stage → ad server
reading from the spot library → splicer swaps PIDs on the MPTS).
Everything except the splicer stage is specified. The splicer stage,
in MVP terms, can be a thin PID-swap at a closed-GOP boundary (the
Encoding & Transport spec §5 already requires those), with the ad
server and the splicer colocated in-process. The "server ↔ splicer"
API can be an internal Rust trait in MVP, SCTE-30-shaped later.

## 6. Recommendation

**Post-mux SCTE-35-driven bit splicer inside `oob-playout`, with the
ad server as a sibling component in oob-dac's control plane, for
MVP.** Specifically:

1. **Keep the SCTE 35 cue PID in `oob-mux`.** The Encoding & Transport
   Specification §7 already lists it at `stream_type` 0x86; the Programming
   & Ad Management Specification §4.5 already generates it from the
   schedule DB. **Do not drop it for MVP.**
2. **Introduce an `oob-splicer` stage inside `oob-playout`**, after
   the mux output and before the SEM, that consumes SCTE 35 cues and
   swaps the program PIDs for the commercial PIDs at the closed-GOP
   in-point (per Encoding & Transport §5). In MVP, the splicer and
   the ad server (spot library + per-avail selection) are one
   process; the SCTE 30 interface is an internal Rust trait with a
   stable shape so it can become an external IPC later.
3. **Pre-mux substitution at the playout layer remains available for
   one specific period-correct case: the local-origination (LO)
   channel.** There, the operator is the content author; pre-mux is
   authentic. LO is not a general ad mechanism.
4. **Mark the MVP splicer as `lab default` / `hypothesized` on the
   box side** (§2.1): no capture yet proves the DCT2000 skips the
   cue PID cleanly. That capture is a cheap M2 add that pays its way
   in the Encoding & Transport Specification §12 anyway.

**Why this is the right trade even at MVP.** The MVP cost of the
splicer stage is implementation of one closed-GOP PID swap, not the
redesign of any other spec; the alternative pre-mux path costs more in
re-shaping Programming & Ad Management §4 and fights the period
operator UX the Console already assumes. The box cannot tell the
difference (§2.2), so the fidelity cost is paid by the operator, not
by the DCT. Oob reproduces **the operator's experience**, so the
operator's experience is where fidelity has to land.

**If MVP capacity is still too tight,** the fallback is the
orchestrator's original pick (pre-mux segment substitution in
`oob-playout`), **but keep the SCTE 35 cue PID in `oob-mux` anyway**
and structure the playout substitution as a stub for the Phase-2
splicer. Do not skip emitting cues: that is the one decision that
locks out the period-authentic path.

## 7. Open items

### 7.1 Standards text not in repo (paywalled — Marshal's acquisition)

Tracked as open items; **do not fetch past the paywall** (AGENTS.md §11).
Sister to O7 (SCTE 55-1):

- **ANSI/SCTE 35** — Digital Program Insertion Cueing Message for Cable
  (current 2023r1; first version 2001). Primary need. ([catalog
  page](https://www.scte.org/documents/6710/SCTE_35_2023r1.pdf))
- **ANSI/SCTE 30** — DPI Splicing API (current 2021; first version 2001).
  Primary need for the server↔splicer interface. ([catalog
  page](https://account.scte.org/standards/library/catalog/scte-30-digital-program-insertion-splicing-api))
- **ANSI/SCTE 67** — DPI recommended practice. Nice-to-have for
  end-to-end deployment context. ([preview
  page](https://webstore.ansi.org/preview-pages/SCTE/preview_ANSI_SCTE+67+2017.pdf))
- **ANSI/SCTE 118-1 / 118-2 / 118-3** — Program-specific ad insertion
  family (traffic, network, data model). Needed if the Oob Console's
  trafficking surface is to be SCTE-named. ([118-3 PDF](https://www.scte.org/documents/6945/SCTE_118-3_2019_R2024.pdf))
- **ANSI/SCTE 104** — Automation↔compression. Named for completeness;
  the Oob playout drives the compressor itself, so this interface is a
  reference point, not a direct need.
- **ITU-T J.181** — Cable DPI cueing (ITU cousin of SCTE 35). ([GlobalSpec
  index](https://standards.globalspec.com/std/1237246/itu-t-j-181))
- **SMPTE ST 312M** — The ancestor of SCTE 35. Useful historical
  context, not a fidelity need.

### 7.2 NCTA technical papers (public but not fully fetched)

The NCTA Technical Papers archive's download URLs resolved to the
archive landing page in automated fetches (WebFetch); the papers
themselves are public. Try direct PDF retrieval from a browser or ask
Marshal to retrieve:

- **NCTA 2000 — "Local Commercial Insertion in the Digital Headend"**
  — Kar (CableLabs), Narasimhan (Motorola Broadband), Prodan (Terayon).
  Primary period source authored by Motorola Broadband; abstract
  describes the DVS 253 cueing standard and splicer/ad-server division
  of labor. ([listing](https://www.nctatechnicalpapers.com/Paper/2000/2000-local-commercial-insertion-in-the-digital-headend/download))
- **NCTA 1998 — "Digital Program Insertion for Local Advertising"**.
  ([listing](https://www.nctatechnicalpapers.com/Paper/1998/1998-digital-program-insertion-for-local-advertising/download))
- **NCTA 2004 — "Advertising Insertion and VOD — a Match Made in
  Heaven"** — Jay Schiller, nCube. Describes the migration from DTMF
  tones to SCTE 35 cue packets. ([listing](https://www.nctatechnicalpapers.com/Paper/2004/2004-advertising-insertion-and-vod-a-match-made-in-heaven/download))
- **NCTA 2002 — "Considerations for Digital Program Insertion of
  Multiple Video Programs"**. ([listing](https://www.nctatechnicalpapers.com/Paper/2002/2002-considerations-for-digital-program-insertion-of-multiple-video-programs/download))

### 7.3 Vendor documentation we would ideally cite

- **SeaChange SPOT System** operator's manual (period).
- **Terayon DM 6400 Network CherryPicker** integration guide.
- **BigBand BMR Ad Splicing Gateway** operator's manual.
- **Motorola / GI headend ad-insertion integration bulletin** (the
  practitioner's counterpart to US6487721). None in repo.

Agents should not pay for or extract these; this is a Marshal/PM
acquisition list.

### 7.4 Box side

- **Capture needed:** DCT2000 behaviour when a PMT lists a
  `stream_type` 0x86 PID with SCTE 35 cues flowing. Expected to skip
  cleanly; currently **hypothesized** in Encoding & Transport §7. A
  single run on the sacrificial box at M2 settles this for Oob and
  the public protocol record.

## 8. Design consequences, as handoffs

- **oob-architect (D5 settlement).** Period-authentic splice point is
  **post-mux SCTE-35-driven**, not pre-mux at the playout authoring
  layer. If MVP admits one stage of complexity beyond the current
  `oob-playout` supervisor, that stage is the splicer; put it after
  the mux and before the SEM, mirroring the Safadi patent's
  inserter(220) position, with the ad server co-located for MVP and
  an internal SCTE-30-shaped trait for the server↔splicer interface.
- **oob-po (Programming & Ad Management §4 wording).** The pre-mux /
  post-mux question is answered by this note and does not require
  reopening §4; the existing cue/splice-point text (§4.5, §5) is
  already written for the post-mux world. The LO-channel pre-mux
  exception should be added as a single paragraph in §4.
- **oob-pm (open-item list, buy list).** Add the SCTE 35 / 30 / 67 /
  118 / ITU-T J.181 text acquisition items alongside O7 (SCTE 55-1)
  and tag them `open-item` on the project board. Add the four NCTA
  papers as public but to-fetch.
- **oob-qa (M2 drill).** Add "DCT2000 tunes a service whose PMT
  lists a `stream_type` 0x86 cue PID" to the Encoding & Transport
  §12 box-side test list.
