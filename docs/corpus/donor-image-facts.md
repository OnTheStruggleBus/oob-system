# Donor image facts

Static facts from eleven DCT-family and DVi-family images. The rules and the
meaning of the status are in the [corpus index](README.md): **everything on
this page is `hypothesized`**.

- **Recorded:** 2026-11-28, rewritten from a static analysis made in another
  Oob session. Updated 2026-11-29 from that analysis's second version, revised
  after its own adversarial review ("the revision" below). Nothing was
  executed. This page's author did not open any image and has not re-checked an
  offset, count or string against one. The only checks made here are arithmetic
  ones on the drafts' own numbers. Marshal checked two points against the
  images on 2026-11-29: the personality-flash opening bytes and the I3
  section-2 extent. Each is marked *checked against the image* below. A check
  against an image does not change the status: no box has confirmed either.
- **Provenance:** community-distributed files and zips. Source URL,
  retrieval date and tool are **not recorded**.
- **Handling:** §3.3 requires each image to be sealed in the git-crypt tier
  with a provenance-log entry. Neither is recorded for any image here. The
  revision describes such a tier under `lab/`, but this repository holds no
  sealed image and no git-crypt configuration. Do not flash these images to any
  box.

## Images

| ID | Image | Size (bytes) | SHA-256 (shortened) |
| --- | --- | --- | --- |
| I1 | DCT2224 platform object, `0793original.bin` | 677,974 (0xA5856) | `5d0d7cd977c6…05ad51` |
| I2 | DCT2224 whole SPI flash read (16 Mbit) | 2,097,152 | `76b9ee9ce388…6ee27f9` |
| I3 | DCT700 / DCT2500 platform 3.38, `plat338.bin` | 1,005,629 | **unreconciled**, see below |
| I4 | DCT700 boot 2.52, `Boot0252.bin` | 131,072 | **unreconciled**, see below |
| I5 | DCT2500 boot 2.45, `Boot0245.bin` | **unreconciled** | **unreconciled**, see below |
| I6 | DCT2224 personality flash, `PH61.bin` | 262,144 | `167218a8b189…e72f56e` |
| I7 | DCT2224 personality flash, `PH62.bin` | 262,144 | `e9b08c4498c3…880ce5f` |
| I8 | DVi3000 application, early, `app.bin` | 4,063,232 | `1c8596694d95…d70e1fa` |
| I9 | DVi3000 application, 2007, `APP.BIN` | 4,063,212 | `a77b051ff051…7da5bd4` |
| I10 | DVi3000 boot, `boot.bin` | 131,072 | `fdc5a4e9c658…eb622d4` |
| I11 | DVi3000 boot, `BOOT.BIN` | 131,072 | `7a2d590f579a…255946f` |

The digests here are shortened. §3.3 leaves that choice to the owner, and
Marshal chose it for these pages on 2026-11-28 ("Keep shortened"). A further
file whose name marks it as modified is excluded and was not analyzed.

### Digests that disagree

The two versions of the analysis give different values for I3, I4 and I5. The
revision says it recomputed its values from the zips it was given.

| ID | First version | Revision |
| --- | --- | --- |
| I3 | `889f2fd7b5de3943…`, 1,005,629 bytes | `dced54337c4e…af2a0f0`, 1,005,629 bytes |
| I4 | `2b3be1240d9c5cd2…`, 131,072 bytes | `d42d868cc890…382dc70`, 131,072 bytes |
| I5 | `70357d15253f7bed…`, 131,128 bytes | `08dd1d3be355…37c6165`, 131,072 bytes |

The revision flags the two boot files as a different file set or a
transcription error, and marks its boot findings as pending re-verification. It
does not mention that I3 changed too. **Which file the I3, I4 and I5 findings
describe is not established.**

## DCT2224 platform object (I1 and I2)

I1: extracted from acquired image, sha256:5d0d7cd977c6…05ad51.
I2: extracted from acquired image, sha256:76b9ee9ce388…6ee27f9.

### The two files agree

I2 holds the 0793 platform object at the same base offset, 99.1 % identical
to I1 (6,101 differing bytes). The differences are confined to a vector-table
region (0x00000A–0x000467), the boot block (0x00060C–0x001D0D) and four
sites of at most 74 bytes. A 68k vector table ends at 0x3FF, so the region
runs past the table; the copyright notice listed under
[Identity](#identity) (0x441) falls inside it.

- The agreement shows that the two files are consistent with each other. It
  does not show that either is genuine: the flash read is as the distributing
  community describes it, not a read captured by this project.
- The differing regions are where a deliberate modification would sit, and
  modified objects are known to circulate.
- *Inference:* box-specific boot patching. The boot block has not been
  disassembled, so nothing supports this over modification.

### Identity

| Fact | Offset | Value |
| --- | --- | --- |
| Version trailer | 0xA584C | `0-8-0793` |
| Build stamp, followed by an object table with section sizes | 0x9AE8E | `Sep 09 2004 14:12:49` |
| Operating system banner | 0x98E78 | Names Ready Systems |
| Copyright notice | 0x441 | Names General Instrument |
| Reference to `TVGOS` | 0x9D745 | One occurrence |

- *Inference:* the trailer follows a vendor object-naming pattern (fixed
  digit, ROM ID 8, version 0793). The analysis takes the pattern from a
  vendor document that is not in this repository.
- Ready Systems was the vendor of the
  [VRTX](https://en.wikipedia.org/wiki/Versatile_Real-Time_Executive)
  real-time operating system. Both versions of the analysis read the banner as
  the pSOS family, which came from a different company; that reading is not
  adopted.
- **CPU:** m68k family. The table at the start of the image is a 68k
  exception table (initial stack pointer 0x00200400; reset PC 0x0040610A, at
  offset 4) and the guide code has standard 68k function prologues. The
  revision also names 0x00400B0C as an alternate or secondary reset handler
  site. It is not the reset PC, since the table has one reset vector, and the
  analysis does not say what refers to it. *Inference:* I1 and I2 share the
  stack pointer and reset PC, because the first difference range starts later,
  at 0x00000A (the offsets of the four small sites are not given). An earlier
  pass of the analysis said PowerPC; the revision withdraws that. It also
  cites a public board photograph showing an MC68LK331, which was not checked
  here. Compare the community-quoted 68k controller in
  [Prior Art §3.2](../Prior%20Art%20&%20External%20References%20—%20mini-headend.md#32-cromwell-intlcom-motorola-dct-2000-diagnostics--community-tier-one-unit).

## DCT2224 guide objects (I2 only)

I2: extracted from acquired image, sha256:76b9ee9ce388…6ee27f9.

The revision checks the string offsets in this section against a string catalog
that was not supplied.

### Object directory at 0x130380

Name fields are 12 bytes, NUL-padded. Attribute records are 32 bytes and
share one field, 0x01F4 (500).

| Offset | Object | Type code | Inferred role |
| --- | --- | --- | --- |
| 0x130382 | `TVGUIDE1` | 0x0D | Executable guide application |
| 0x13038E | `LOCLFG1` | 0x07 | Local configuration |
| 0x13039A | `TVGOS1` | 0x01 | Guide data and service component |
| 0x1303A6 | `IR_BLAST` | 0x03 | IR blaster control |

- `TVGUIDE1` carries version **05.01** at 0x13071A. The analysis also dates it
  2004-09-09, but the only build stamp it cites is the platform object's.
- Guide code follows the directory; string resources run from about 0x148000
  to 0x15C500.

### Which guide this is

*Inference:* TV Guide On Screen, of the TV Guide Interactive family, and not
the A25 i-Guide rebrand. The basis is the product name used in the interface,
and `iGuide` appearing only as the name of a listings source. The first version
also argued that version 05.01 predates A25; the revision **withdraws** that,
because the application version and the A25 product code are separate version
lines. It places the platform's build date in the period of the change between
the two products, from a training document that is not in this repository. No
Gemstar string was found; UTF-16 and split strings were not searched, and
compressed regions were not opened.

### What the strings show

Described, not quoted:

- Main menu strings (0x14867E, 0x149622).
- Recording and series features (0x1494D6, 0x149602), in a box without a
  recorder (*inference:* shared code).
- Interactive advertising and click-logging hooks (0x14B942, 0x14B98C).
- A video-on-demand client: session status (0x14B9F4), timeouts, interruption
  by an emergency alert, an order log (0x14BD7A: order time, source ID, start
  time, title) and a tune block labelled `TBF` (0x14BC96–0x14BD3E: frequency,
  QAM 64 or 256, MPEG service number, TSID). The meaning of `TBF` was not
  established.
- A guide statistics page (title at 0x14B92A, fields from about 0x14BE6C):
  software filtering state, software version, memory size, country code,
  language, extended types, VOD clip support, two status words (S1, S2) and a
  version. A currently connected PID readout is at 0x14C32E.
- A screen for operator messages (0x14B8A8).
- A font decompression failure diagnostic (0x14B90C). The compression format
  is unidentified, and no inflate, zlib or LZO strings occur in the
  application region.
- No genre or category tables.

The unit came from a commercial cable deployment. Nothing identifying the
operator is recorded.

### Tuning and source selection

- Diagnostic format strings `VCN/Freq: %lu %s` at 0x1431C4 and
  `TSID/Error: %lu %s` at 0x1431D8. The first version gave 0x1491C4, a
  transcription error.
- Structured tune records at 0x143168–0x143280: tag 0x09, lengths 2 to 5,
  trailing `00 13` fields and bytes that look like modulation context.
- A listings-source table at about 0x14984C with the values `iGuide`
  (0x149862), `Local`, `National` (0x149876) and `None`. Each source has a
  record with a two-byte tag (0x15, 0x17, 0x19, 0x31 and 0x43 among them), a
  set of three handlers and descriptor bytes. The dispatch structure is
  inferred and was never executed.

## DCT700 / DCT2500 platform 3.38 (I3)

I3: extracted from acquired image, with the digest unreconciled between
sha256:889f2fd7b5de3943… and sha256:dced54337c4e…af2a0f0. The revision also
gives sha256:5b2975fea495…fdc87a9 for the inflated section 1 (2,463,276
bytes), a derived file that is regenerated rather than kept.

### Container format

| Offset | Content |
| --- | --- |
| 0x00 | Magic `10 00 00 0f` |
| 0x08 | Name field, `PLAT0338` |
| 0x10 | Section table with two entries: decompressed length, compressed length |
| 0x20 | CRC fields (first version) |
| 0x40 | gzip stream, header `1f 8b 08 00 00 00 00 00 00 03` |

| Section | Decompressed length field | Compressed length field | In the file |
| --- | --- | --- | --- |
| 1 | 0x259624 | 0xF57C0 | Yes: the gzip stream, from 0x40 up to 0xF5800 |
| 2 | 0x249C78 | 0xF9EC | **No** |

- Section 1 inflates to 2,463,276 bytes (0x25962C). Its length field is
  2,463,268. The 8-byte difference is unexplained.
- If present, section 2 would occupy [0xF5800, 0x1051EC): its compressed
  length, 0xF9EC, added to section 1's end. The file ends at 0xF583D, leaving
  a 61-byte (0x3D) trailer, so section 2 is absent. *Checked against the
  image* (Marshal, 2026-11-29). The revision gave the end as 0x1054EC, an
  arithmetic error. It also read 0x249C78 as 2,425,464 bytes; the value is
  2,399,352.
- *Inference:* the file is truncated, or section 2 ships separately. Its
  content is unknown.

### Platform

- Section 1 is VxWorks, with a Wind River copyright dated 1984–2002. Build
  stamp `Apr 29 2009`; 7,031 strings. This is a different operating system
  lineage from I1.
- Boot and platform ship as separate objects (boot 2.45 and 2.52, platform
  3.38).

### Diagnostic strings

| Area | Strings |
| --- | --- |
| EMM hunt | `Start to EMM Dwell`, `EMM Dwell Complete`, `EMM Dwell time out - go to next carrier`, `$EMM PRVDR ID`, `Last EMM Refresh Time = %d`, `EMM DATA` |
| General | `DCT Received Valid Time Flag`, `DCT 2000 IRQ3 Debug Dump/Init`, `DCT Model ID`, `DCT API System Config` |
| Object acceptance | `Rejecting non-platform object with flash storage`, `Conditional/Unconditional tune ignored - platform not yet valid` |
| Emergency alert | `EASbit=%s, DVS208=%s, SCTE18=%s` (one of 175 related strings) |
| VOD service types | `ANALOG_VOD`, `DIGITAL_VOD`, `DIGITAL_MPEG2_UDP_VOD`, `IP VoD`, `packaged=%c, nvod=%c, blacked out=%c` |
| Guide | `TVGOS1` (one reference), `<GUIDE> CLEAR COUNTS`, `Guide key toggles Reacq` |

- *Inference:* the platform waits for EMM data on a carrier and moves to the
  next one on timeout. No dwell duration was extracted. A vendor document
  gives a 2-second hunt dwell
  ([Reproduction Plan §3.1](../Oob%20Reproduction%20Plan%20—%20mini-headend.md#31-what-the-dct2000-installation-manual-pins-down-in-hand-2026-11-22));
  nothing here shows that it is the same timer.
- `DVS208` sits beside SCTE 18. The `DVS` prefix is the form of SCTE Digital
  Video Subcommittee document numbers; this repository cites SCTE 55-2 as
  DVS-178. The analysis called it a Motorola designation, which is not
  adopted. Whether DVS 208 is the draft number of SCTE 18 was not confirmed.
- `Guide key toggles Reacq` belongs to this image. The revision reports it
  absent from I2.
- No guide application is resident.

## Boot images (I4 and I5)

I4 and I5: extracted from acquired images, with both digests
[unreconciled](#digests-that-disagree). All findings here are pending
re-verification.

- The analysis reports zlib 1.1.4 in the boot ROMs. I5 also has a signed
  object marker, `SIGN1:00`. *Inference:* boot inflates platform objects and
  checks their signature.
- I5 embeds an X.509 device certificate whose organization is General
  Instrument. Its per-device fields are not recorded. Its validity period has
  ended; whether boot enforces expiry is a bench question, to be observed and
  not assumed. The certificate's presence shows no chain of trust: no issuing
  certificate, signature path or verification code was identified.
- Certificates in I4 are **unresolved**: the analysis's detail finding found
  no certificate strings there, while its summary tables credit both boot
  images with certificates.

## DCT2224 personality flashes (I6 and I7)

I6: extracted from acquired image, sha256:167218a8b189…e72f56e.
I7: extracted from acquired image, sha256:e9b08c4498c3…880ce5f.

- Neither starts with an exception vector table. Both begin with the same m68k
  subroutine call, to an address beyond the end of a 256 KB device. The first
  version's vector-table reading, including a different memory map for I7, is
  withdrawn.
- The first 8 bytes are `4E B9 00 41 D6 6C 46 FC`: `JSR $0041D66C` (6 bytes),
  then the opcode `46 FC`, a `MOVE` to the status register. The openings are
  identical for at least 16 bytes:
  `4E B9 00 41 D6 6C 46 FC 27 00 20 7C 00 00 00 00`. *Checked against the
  image* (Marshal, 2026-11-29). The revision called the first eight bytes
  identical but listed only the six of the `JSR`.
- *Inference:* the code expects to run from another address, perhaps after a
  copy to RAM. Nothing past these opening bytes was disassembled to confirm
  it.
- No guide application is resident in either.
- I7 is sparse: operating system object names, a virtual console device name
  and digit tables. No operator messages.

### What I6 holds

- Length-prefixed operator message records at 0x255A and 0x295A, dated early
  2005, after the build stamp of the 0793 platform. Their content is not
  recorded.
- A download-object manifest from about 0x2A820: a registry of named objects
  with versions. Configuration blocks at about 0x30839–0x30FCE combine them
  into variants.
- Favorites interface strings, described in
  [TVGOS interface facts](tvgos-ui-facts.md#favorites-from-a-personality-flash).

| Manifest entry | Version |
| --- | --- |
| Platform, `0-8-0793` (matches the I1 version trailer) | 07.93 |
| Boot, `00c-0254` | 02.54 |
| Guide delivery object | 73.04 |
| On-demand application | 01.60 |
| On-screen graphics object | 01.10 |

Download-type names in the manifest refer to DCT2000-class, DCT2500 and
DCT64xx targets. Other entry names describe one deployment's configuration and
are not recorded. The manifest says what one deployed box expected to hold; it
is not a checklist for this project's boxes.

## DVi3000 set (I8 to I11)

I8: extracted from acquired image, sha256:1c8596694d95…d70e1fa.
I9: extracted from acquired image, sha256:a77b051ff051…7da5bd4.
I10: extracted from acquired image, sha256:fdc5a4e9c658…eb622d4.
I11: extracted from acquired image, sha256:7a2d590f579a…255946f.

The analysis identifies the set as an HD set-top, the DVi3000, using a vendor
document that is not in this repository. The model is not on the current bench
plan; these facts are a reference for the later HD generation. The analysis
does not always say which image of a pair a finding came from.

| Area | Finding |
| --- | --- |
| Conditional access | MediaCipher strings: `MC CASSM::Version Info`, `GKI_EMM_REPLY`, `GKI_MC_NEVER_PAIRED`, `MediaCipher Provisioning: Failed. Error: 0x%x`, `MC17: Bad Handshake`, `EMM provider ID = 0x%X` |
| Guide | None resident: I9 has no TV Guide, i-Guide or Gemstar string and one reference to a guide |
| Video on demand | 82 related strings, among them `vodPurchaseId=%x sessId=%d` |
| Emergency alert | 79 related strings |
| Service information | A map manager tracks PAT and NIT versions |
| Boot (I10, I11) | `EmmProvID 0x%04X`; certificate subject and issuer strings naming General Instrument |
| Service meter (I8) | A screen with labels for DAC and guide status, PA and channel, modulation, and power in dBmV |

- The format strings show that a provider ID is printed, not which value it
  holds.
- The boot certificate strings show presence only. No issuing certificate,
  signature path or verification code was identified.
- The analysis also examined data from a deployed unit's non-volatile memory.
  Nothing from it is recorded here, because it holds subscriber and deployment
  data (AGENTS.md §5).

## Guide census

| Image | Guide application resident |
| --- | --- |
| I1 | No; platform object only, with one `TVGOS` reference |
| I2 | Yes: TV Guide On Screen 05.01 |
| I3 | No; one `TVGOS1` reference |
| I4, I5 | No |
| I6, I7 | No |
| I8, I9 | No |
| I10, I11 | Boot objects; not in the analysis's census |

## Left out on purpose

The [corpus rules](README.md#what-it-never-holds) exclude parts of the source
analysis: the content of operator messages, anything naming the operator or its
addresses, subscriber data, per-device certificate fields, deployment object
names, and menu or screen copy. The excluded file marked as modified is not
described.

## Checking these facts

A bench box that reports resident versions matching an image would
corroborate that image against hardware. The revision proposes this for I1 and
I2: a bench DCT2224 reporting version 0793 with TV Guide branding. It would not
verify the other facts here; each of those needs its own capture.
