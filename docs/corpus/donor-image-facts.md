# Donor image facts

Static facts from five DCT-family images. The rules and the meaning of the
status are in the [corpus index](README.md): **everything on this page is
`hypothesized`**.

- **Recorded:** 2026-11-28, rewritten from a static analysis made in another
  Oob session. Nothing was executed. The author of this page did not open any
  image and has not re-checked an offset, count or string.
- **Provenance:** community-distributed files and zips. Source URL,
  retrieval date and tool are **not recorded**.
- **Handling:** §3.3 requires each image to be sealed in the git-crypt tier
  with a provenance-log entry. Neither is recorded for any image here. Do not
  flash these images to any box.

## Images

| ID | Image | Size (bytes) | SHA-256 (shortened) |
| --- | --- | --- | --- |
| I1 | DCT2224 platform object, `0793original.bin` | 677,974 (0xA5856) | `5d0d7cd977c6…05ad51` |
| I2 | DCT2224 whole SPI flash read (16 Mbit) | 2,097,152 | `76b9ee9ce388…6ee27f9` |
| I3 | DCT700 / DCT2500 platform 3.38, `plat338.bin` | 1,005,629 | `889f2fd7b5de3943…` |
| I4 | DCT700 boot 2.52, `Boot0252.bin` | 131,072 | `2b3be1240d9c5cd2…` |
| I5 | DCT2500 boot 2.45, `Boot0245.bin` | 131,128 | `70357d15253f7bed…` |

The digests here are shortened. §3.3 leaves that choice to the owner, and
Marshal chose it for these pages on 2026-11-28 ("Keep shortened"). A further
file whose name marks it as modified was not analyzed.

## DCT2224 platform object (I1 and I2)

I1: extracted from acquired image, sha256:5d0d7cd977c6…05ad51.
I2: extracted from acquired image, sha256:76b9ee9ce388…6ee27f9.

### The two files agree

I2 holds the 0793 platform object at the same base offset, 99.1 % identical
to I1 (6,101 differing bytes). The differences are confined to the exception
vector table (0x00000A–0x000467), the boot block (0x00060C–0x001D0D) and four
sites of at most 74 bytes. *Inference:* box-specific boot patching. Two
unverified files agreeing supports both; it proves neither genuine.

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
  real-time operating system. The source analysis read the banner as the pSOS
  family, which came from a different company; that reading is not adopted.
- **CPU:** m68k family. The table at the start of the image is a 68k
  exception table (initial stack pointer 0x00200400; reset handlers
  0x0040610A and 0x00400B0C) and the guide code has standard 68k function
  prologues. An earlier pass of the analysis said PowerPC and was corrected.
  Compare the community-quoted 68k controller in
  [Prior Art §3.2](../Prior%20Art%20&%20External%20References%20—%20mini-headend.md#32-cromwell-intlcom-motorola-dct-2000-diagnostics--community-tier-one-unit).

## DCT2224 guide objects (I2 only)

I2: extracted from acquired image, sha256:76b9ee9ce388…6ee27f9.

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

*Inference:* TV Guide On Screen, of the TV Guide Interactive family and older
than the A25 i-Guide generation. The basis is the product name used in the
interface, the version number, and `iGuide` appearing only as the name of a
listings source. The A25 reference point comes from a training document that
is not in this repository. No Gemstar string was found; UTF-16 and split
strings were not searched, and compressed regions were not opened.

### What the strings show

Described, not quoted:

- Recording and series features, in a box without a recorder (*inference:*
  shared code).
- Interactive advertising and click-logging hooks.
- A video-on-demand client: session status, timeouts, interruption by an
  emergency alert, an order log (order time, source ID, start time, title) and
  a tune block labelled `TBF` (frequency, QAM 64 or 256, MPEG service number,
  TSID). The meaning of `TBF` was not established.
- A guide statistics page, around 0x14BE79: software filtering state,
  software version, memory size, country code, language, extended types, VOD
  clip support, two status words (S1, S2) and a version. A currently
  connected PID readout is at 0x14C30C.
- A screen for operator messages (0x14B8A8).
- A font decompression failure diagnostic (0x14B914). The compression format
  is unidentified, and no inflate, zlib or LZO strings occur in the
  application region.
- No genre or category tables.

The unit came from a commercial cable deployment. Nothing identifying the
operator is recorded.

### Tuning and source selection

- Diagnostic format strings at 0x1491C4: `VCN/Freq: %lu %s` and
  `TSID/Error: %lu %s`.
- Structured tune records at 0x143168–0x143280: tag 0x09, lengths 2 to 5,
  trailing `00 13` fields and bytes that look like modulation context.
- A listings-source table at about 0x14984C with the values `iGuide`, `Local`,
  `National` and `None`. Each source has a record with a two-byte tag (0x15,
  0x17, 0x19, 0x31 and 0x43 among them), a set of three handlers and
  descriptor bytes.

## DCT700 / DCT2500 platform 3.38 (I3)

I3: extracted from acquired image, sha256:889f2fd7b5de3943….

### Container format

| Offset | Content |
| --- | --- |
| 0x00 | Magic `10 00 00 0f` |
| 0x08 | Name field, `PLAT0338` |
| 0x10 | Section table: decompressed length (0x259624), compressed length |
| 0x20 | CRC fields |
| 0x40 | gzip stream, header `1f 8b 08 00 00 00 00 00 00 03` |

The stream inflates to 2,463,276 bytes. The table's length, 0x259624, is
2,463,268. The 8-byte difference is unexplained.

### Platform

- VxWorks, with a Wind River copyright dated 1984–2002. Build stamp
  `Apr 29 2009`; 7,031 strings. This is a different operating system lineage
  from I1.
- Boot and platform ship as separate objects (boot 2.45 and 2.52, platform
  3.38).

### Diagnostic strings

| Area | Strings |
| --- | --- |
| EMM hunt | `Start to EMM Dwell`, `EMM Dwell Complete`, `EMM Dwell time out - go to next carrier`, `$EMM PRVDR ID`, `Last EMM Refresh Time = %d`, `EMM DATA` |
| General | `DCT Received Valid Time Flag`, `DCT 2000 IRQ3 Debug Dump/Init`, `DCT API System Config` |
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
  DVS-178. The source analysis called it a Motorola designation, which is not
  adopted. Whether DVS 208 is the draft number of SCTE 18 was not confirmed.
- No guide application is resident.

## Boot images (I4 and I5)

I4: extracted from acquired image, sha256:2b3be1240d9c5cd2….
I5: extracted from acquired image, sha256:70357d15253f7bed….

- The analysis reports zlib 1.1.4 in the boot ROMs. I5 also has a signed
  object marker, `SIGN1:00`. *Inference:* boot inflates platform objects and
  checks their signature.
- I5 embeds an X.509 device certificate whose organization is General
  Instrument. Its per-device fields are not recorded. Its validity period has
  ended; whether boot enforces expiry is a bench question, to be observed and
  not assumed.
- Certificates in I4 are **unresolved**: the analysis's detail finding found
  no certificate strings there, while its summary table credits both boot
  images with certificates.

## Guide census

| Image | Guide application resident |
| --- | --- |
| I1 | No; platform object only, with one `TVGOS` reference |
| I2 | Yes: TV Guide On Screen 05.01 |
| I3 | No; one `TVGOS1` reference |
| I4, I5 | No |

## Held back

Findings from further images in the source analysis (a DVi3000 set and
DCT2224 personality flashes) are not recorded: **no digest was supplied** for
them, and §3.3 requires one. They can be added, under the same rules, once the
images are sealed.

## Checking these facts

A bench box that reports resident versions matching an image would
corroborate that image against hardware. It would not verify the other facts
here; each of those needs its own capture.
