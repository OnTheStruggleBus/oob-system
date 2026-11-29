# TVGOS feed research

What static analysis suggests about the feed of the cable edition of TV Guide
On Screen, version 05.01. The rules and the meaning of the status are in the
[corpus index](README.md): **everything on this page is `hypothesized`**.

This page is research input, **not a design and not a specification to
implement against**. It opens no work in `oob-guide`: guide work is W8, behind
later gates, and the fidelity target stays whatever the fleet census finds
([Reproduction Plan §4.1](../Oob%20Reproduction%20Plan%20—%20mini-headend.md#41-w8--guide-classic-i-guide-marshals-requirement)).
The authoring side is the
[VueGuide+ specification](../VueGuide+%20Specification%20—%20Guide%20Authoring%20and%20Management.md).

## Sources

- **Image facts:** [donor image facts](donor-image-facts.md), image I2 unless
  stated. The images this page draws on:
  - I2: extracted from acquired image, sha256:76b9ee9ce388…6ee27f9.
  - I3, for the DCT2500 platform: extracted from acquired image, with the
    digest [unreconciled](donor-image-facts.md#digests-that-disagree) between
    sha256:889f2fd7b5de3943… and sha256:dced54337c4e…af2a0f0.
  - I6, for the object manifest and the operator message records: extracted
    from acquired image, sha256:167218a8b189…e72f56e.
- **Interface facts:** [TVGOS interface facts](tvgos-ui-facts.md), second-hand
  static analysis of I2.
- **Drafts:** two versions of a feed draft from another Oob session. The second
  (2026-11-28) was revised after that session's own adversarial review.
  Where they differ, this page follows the second. It grades its claims by
  source and calls some of them build targets; this page does not take over
  either scheme. Every claim here is `hypothesized`.
- **Unsupplied source** marks a claim the drafts take from a user interface
  extraction that was not supplied, and for which they give no offset. These
  carry the least weight. The second draft's offset corrections rest on a
  string catalog that was not supplied either.

## Which images this covers

- Only I2 has a resident guide application. Everything below about the
  application comes from that one image of a DCT2224.
- The DCT2500 platform (I3) refers to a `TVGOS1` object that it does not hold,
  and a manifest in I6 names download types for several box classes.
- *Open:* whether one feed would serve more than one class of box. The answer
  affects channel allocation and provisioning.

## Transport

- *Inference:* the application acquires its feed by tuning a channel named by
  **frequency, TSID and virtual channel number**. The evidence is the tune
  diagnostic format strings and the structured tune records. Per-field decode
  is unknown.
- Only the tuning target has evidence. What carries the data on that channel
  (a PSI or PSIP carousel, private packets, or an out-of-band path) is
  unknown. The first draft treated "the data rides this channel" as settled;
  the second downgrades it to the leading hypothesis.
- **Whether listings travel in-band or out-of-band is still open (O13).** The
  strings above point to a tuned channel for this build. They do not settle
  it, and they say nothing about the boxes in this project's fleet. The
  [plan's test](../Oob%20Reproduction%20Plan%20—%20mini-headend.md#31-what-the-dct2000-installation-manual-pins-down-in-hand-2026-11-22)
  stands: feed candidate records and watch which side's message counters move.
- The DCT2500 platform (I3) has a reacquisition trigger on the guide key. The
  second draft reports that the guide application in I2 does **not** hold that
  string, correcting an earlier attribution. *Inference:* a feed should still
  tolerate a re-tune in mid-session.
- The drafts give a bandwidth figure from a document that is not in this
  repository, and the second calls it a heuristic. It is not adopted.

## Listings source and locale

- The application knows four listings sources: `iGuide`, `Local`, `National`
  and `None`, each with its own handler set. *Assumption:* a box runs one at a
  time, chosen by provisioning.
- Country code and language are fields on the guide statistics page.
- Four languages: English, French, Spanish and Portuguese
  ([interface facts](tvgos-ui-facts.md#languages)). The second draft reports
  English and Portuguese as complete and French and Spanish as fragments.

## Capability fields

Fields reported around the statistics page (offsets near 0x14BE8E). Their
meanings and bit layouts are unknown.

- Local information flags: `BCE`, `DMT`, `EDL`, `NPC`, `NCS`, `VAP`, `LFD`,
  `NDB`, `ENS`.
- Software filtering state, extended types, VOD clip support, recorder
  enabled, VOD, and high-resolution or scaled video.
- A software version.

## Object versions

- The [manifest in I6](donor-image-facts.md#what-i6-holds) lists the objects a
  deployed box expected to hold, by name and version. It is a download registry
  in the box's flash.
- The guide delivery object (73.04) and the application (05.01) carry separate
  version numbers.
- *Open:* whether the feed itself carries expected versions.

## Logical data model

- Two record tiers: **showing** (a schedule entry) and **info** (program
  metadata) (unsupplied source).
- Groupings called **pack**, **msg** and **seg** (unsupplied source).
- A record ID format, and a client database report that covers gap and
  to-be-announced density
  ([interface facts](tvgos-ui-facts.md#records-and-database)). The format is
  one the client uses to print records. It is not evidence of a wire encoding.
- *Inference:* genre and category tables arrive with the feed, since the image
  holds none.

How any of this is encoded on the wire is unknown.

## Operator messages

- The application has an operator message screen.
- A personality flash (I6) holds
  [length-prefixed message records](donor-image-facts.md#what-i6-holds) dated a
  few months after the build stamp of the 0793 platform. The draft reads them
  as slot-based, with a variant per language. *Inference:* this application
  generation displays them. Their content is not recorded.
- An unavailable-state string (0x14B8BA) is read as what an expired slot shows.
- **Delivery is a hypothesis.** The records were cached in flash; how they
  arrived is unknown. The leading candidate is the download-object path that a
  vendor document, not in this repository, describes for code and background
  objects. That the same path carries message data is not shown.

## Video-on-demand markup

Asset menus use an `@tag=value;` markup with `<` and `>` for hierarchy, and
launch entries map to source IDs
([interface facts](tvgos-ui-facts.md#on-demand-markup)). The wire form is
unknown.

## Data protocol: unknown

The format that carries listings has not been found.

- A search of the application code for table-ID comparisons and dispatch
  tables found no ATSC PSIP cluster (0xC7–0xCD), no DVB EIT cluster (0x4E,
  0x50–0x5F) and no SCTE 65 cluster. The increasing runs it did find were
  incidental text. The same search on the inflated I3 platform was too noisy
  to use.
- No compression format was identified.
- *Inference:* section filtering is done by the platform, so PID and table-ID
  constants live there or are passed to it as data. The application reports a
  software filtering state, which fits this reading.

Nothing may be built on an assumed answer to this section.

## How a box could answer these

A proposal for when the gates allow it. It runs only on the closed plant
(AGENTS.md §7), each step is a captured experiment, and a screen showing an
address or serial goes in the git-crypt tier.

1. Baseline, which passes or fails nothing: with no feed, capture the guide
   statistics page. *Expectation:* filtering not acquired and no connected PID.
2. Second baseline: put an empty carrier at the candidate channel and compare
   the page. This step learns what the fields mean.
3. Send candidate data, comparing the page after each attempt.
4. Separately, and without needing the data protocol: deliver a candidate
   message object and watch the operator message screen.
5. Separately, trace the platform's section-filter driver and the
   application's filter setup in a disassembler. This is a workstream of its
   own, under the cleanroom doctrine.

## Open items

- The data protocol.
- What carries the data on the tuned channel, and whether listings are in-band
  or out-of-band (O13).
- One feed or several across box classes.
- The fields of the tune records.
- Capability and flag meanings, including the
  [grid cell flags](tvgos-ui-facts.md#grid).
- The software filtering state machine.
- Operator message format, delivery path and slot count.
- Whether the feed carries object versions.
- The unsupplied extraction and string catalog: supply them under the corpus
  rules, or drop the claims that rest on them.
