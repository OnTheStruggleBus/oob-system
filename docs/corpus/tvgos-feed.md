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
  stated.
- **Interface facts:** [TVGOS interface facts](tvgos-ui-facts.md), second-hand
  observations from the same image.
- **Unsupplied source** marks a claim the drafts take from a user interface
  extraction that was not supplied, and for which they give no offset. These
  carry the least weight.

## Transport

- *Inference:* the application acquires its feed by tuning a channel named by
  **frequency, TSID and virtual channel number**. The evidence is the tune
  diagnostic format strings and the structured tune records. Per-field decode
  is unknown.
- **Whether listings travel in-band or out-of-band is still open (O13).** The
  strings above point to a tuned channel for this build. They do not settle
  it, and they say nothing about the boxes in this project's fleet. The
  [plan's test](../Oob%20Reproduction%20Plan%20—%20mini-headend.md#31-what-the-dct2000-installation-manual-pins-down-in-hand-2026-11-22)
  stands: feed candidate records and watch which side's message counters move.
- The platform has reacquisition triggers, including the guide key (I3
  diagnostic strings; the analysis repeats them for I2 without an offset).
  *Inference:* a feed has to tolerate a re-tune in mid-session.
- The draft gives a bandwidth figure from a document that is not in this
  repository. It is not adopted.

## Listings source and locale

- The application knows four listings sources: `iGuide`, `Local`, `National`
  and `None`, each with its own handler set. *Assumption:* a box runs one at a
  time, chosen by provisioning.
- Country code and language are fields on the guide statistics page.
- Four languages: English, French, Spanish and Portuguese
  ([interface facts](tvgos-ui-facts.md#languages)).

## Capability fields

Fields reported around the statistics page (offsets near 0x14BE8E). Their
meanings and bit layouts are unknown.

- Local information flags: `BCE`, `DMT`, `EDL`, `NPC`, `NCS`, `VAP`, `LFD`,
  `NDB`, `ENS`.
- Software filtering state, extended types, VOD clip support, recorder
  enabled, VOD, and high-resolution or scaled video.
- A software version. Delivery-object version and application version appear
  to be separate numbers.

## Logical data model

- Two record tiers: **showing** (a schedule entry) and **info** (program
  metadata) (unsupplied source).
- Groupings called **pack**, **msg** and **seg** (unsupplied source).
- A record ID format, and a client database report that covers gap and
  to-be-announced density
  ([interface facts](tvgos-ui-facts.md#records-and-database)).
- *Inference:* genre and category tables arrive with the feed, since the image
  holds none.

How any of this is encoded on the wire is unknown.

## Operator messages

The application has an operator message screen. The record format and delivery
of those messages rest on images that have no digest yet, so nothing about
them is recorded here. *Open:* whether they arrive as a downloaded object, a
path that might be tested without knowing the data protocol.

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

1. With no feed, capture the guide statistics page as the baseline.
2. Put an empty carrier at the candidate channel and compare the page.
3. Send candidate data, comparing the page after each attempt.
4. Separately, trace the platform's section-filter driver and the
   application's filter setup in a disassembler. This is a workstream of its
   own, under the cleanroom doctrine.

## Open items

- The data protocol.
- Transport: in-band or out-of-band (O13).
- Capability and flag meanings.
- The software filtering state machine.
- Operator message format, delivery and slot count.
- The unsupplied extraction: supply it under the corpus rules, or drop the
  claims that rest on it.
