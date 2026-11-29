# Corpus

Corpus specs record facts taken from acquired artifacts that are not held
in this repository. They follow the
[cleanroom doctrine](../Oob%20Reproduction%20Plan%20—%20mini-headend.md#33-acquired-binary-artifacts--cleanroom-doctrine)
(Reproduction Plan §3.3). Implementation works from these pages, never with
an image open.

## What a corpus spec may hold

- Behavioral facts: version strings, error tables, diagnostic strings,
  expected OOB frequencies and wire-format constants, each with the digest of
  the image it came from.
- The analyst's inferences, labelled as inferences.

## What it never holds

- Code, artwork or images. Menu and screen copy is described, not quoted.
- Key material.
- Serials, Unit Addresses, device certificate identifiers, server addresses,
  or anything else that identifies one box or one deployment.
- Subscriber data, operator identity, operator messages or broadcaster
  content (AGENTS.md §5).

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
