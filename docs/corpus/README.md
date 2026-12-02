# Corpus

The public corpus holds independently written factual research summaries.
Follow the
[cleanroom doctrine](../Oob%20Reproduction%20Plan%20—%20mini-headend.md#33-acquired-binary-artifacts--cleanroom-doctrine)
(Reproduction Plan §3.3). Firmware, dumps, copied source material and detailed
source records stay outside the public project. A future private intake will
serve submissions for designated researchers.

## What a corpus spec may hold

- Project-authored descriptions of technical and behavioral facts.
- Clearly attributed inferences and a candid account of provenance gaps.

## What it never holds

- Firmware binaries, flash dumps or source archives, including encrypted
  copies.
- Copied code, executable bytes, vendor text, artwork or other copyrighted
  source content.
- Keys, credentials, identifying data or private operator, deployment or
  subscriber records. This includes record metadata and cached messages.

## Status

Everything here is **`hypothesized`** (AGENTS.md §2): it comes from static
analysis of community-distributed images that no box on this project has
confirmed. Nothing is `documented`, which means manual-sourced, and nothing
is `verified`, which needs a box capture under `lab/captures/`.

[ADR-001](../ADR-001%20—%20Emulated%20GI%20Cable%20Headend%20for%20DCT2000%20Revival.md)
§4 ranks firmware-assisted parsing after the specification,
structure-guided and patent routes. These pages record leads already
extracted. They do not replace those routes or promote any message family.

## Pages

- [Donor image facts](donor-image-facts.md): what static analysis found in
  eleven DCT-family and DVi-family images.
- [TVGOS feed research](tvgos-feed.md): what those facts suggest about the
  guide feed, and what is still unknown.
- [TVGOS interface facts](tvgos-ui-facts.md): screens and data formats
  reported for the guide application.
