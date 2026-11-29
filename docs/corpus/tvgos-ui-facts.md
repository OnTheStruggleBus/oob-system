# TVGOS interface facts

What static analysis reports about the interface and data formats of TV Guide
On Screen 05.01. The rules and the meaning of the status are in the
[corpus index](README.md): **everything on this page is `hypothesized`**.

- **Recorded:** 2026-11-28, rewritten from a draft made in another Oob
  session; updated 2026-11-29 from later versions of that session's analysis.
- **Source:** I2 in [donor image facts](donor-image-facts.md), extracted from
  acquired image, sha256:76b9ee9ce388…6ee27f9. The
  [favorites section](#favorites-from-a-personality-flash) alone comes from I6.
- **Weight:** second-hand. The drafts cite these offsets through an interface
  extraction and a string catalog that were not supplied, and the author of this
  page opened neither of them nor an image. Offsets and format strings are as
  the drafts give them.

These are static-analysis reports about the guide application, not
observations of a box. They are not requirements for anything Oob builds: the
box renders its own guide
([VueGuide+ specification](../VueGuide+%20Specification%20—%20Guide%20Authoring%20and%20Management.md)).
Menu and screen copy is described, not quoted.

## Screens

| Screen | What it does | Offset |
| --- | --- | --- |
| Main menu | Entry point to the other screens | 0x14867E |
| Guide grid | Listings by channel and time | see below |
| Program information | Title, episode, description, cast, rating, advisory, genre, audio and caption indicators | none given |
| Operator message | Shows a message from the operator, with an empty state | 0x14B8A8 |
| Purchase and parental | Price display; a rating block that sends the viewer to a settings web address (the address is not recorded) | 0x15C3D8 |
| On-demand menus | Asset menus; see below | 0x14C382–0x14C76A |
| Service pages | Diagnostic readouts; see below | various |

## Favorites, from a personality flash

I6: extracted from acquired image, sha256:167218a8b189…e72f56e.

These strings are in a [personality flash](donor-image-facts.md#what-i6-holds),
not in the guide image. They are **not evidence about the guide application**.

- Described: a favorites list with a sort choice, an off-air state, an action
  that clears the list, a prompt for adding a channel, an empty state and a wait
  state (0x36A0C–0x36B25).
- Blocks of about 0x46A bytes repeat. *Inference:* one block per language.

## Grid

- Rows of 16 cells. Per-cell state appears as 16-character templates over a
  very small alphabet (0x1486F2, 0x14881E, 0x14894A). *Unknown:* what each
  flag means.
- A time-header layout pattern (0x14BDFE).
- A dictionary of short common English words and suffixes (0x14A77E).
  *Inference:* it is used to fit and justify cell text.

## Languages

English, French, Spanish and Portuguese. Per-language entries for the
to-be-announced label are at 0x14C038, 0x14C045, 0x14C052 and 0x14C062, and
for the adult-rating label at 0x14C072, 0x14C07A, 0x14C082 and 0x14C08A.
Country code and language appear to be provisioned values (about 0x14BE8E).
A later draft reports English and Portuguese as complete and French and Spanish
as fragments.

## Records and database

- Record ID format `%03u-%05ld-%05ld-%03u` (0x14B8CE). The meaning of each
  field is unknown. The client prints records with it; it is not evidence of a
  wire encoding.
- A database status report (0x14C09C) covers content slots, the density of
  gaps and to-be-announced entries, purges with 16-bit reason codes, and the
  accounting of two heaps labelled S and L.

## On-demand markup

Format strings between 0x14C382 and 0x14C76A:

| Use | Format string |
| --- | --- |
| Asset ID | `@assetID=%lu;` |
| Provider ID | `@ProviderID=%s;` |
| Provider asset ID | `@ProviderAssetID=%s` |
| Parent asset ID | `@parentAssetID=%lu;` |
| Asset flags | `@assetFlags&&%d;` |
| Source ID | `@sourceID=%lu;` |
| Forward in the hierarchy | `@title<%s;@assetID<%lu;` |
| Reverse in the hierarchy | `@title>%s;@assetID>%lu;` |

- A diagnostic string, `Launch List SourceID[%lu] = %lu`, indicates that
  launch entries map to source IDs. No offset is given for it.
- The menus have empty states for no listings and for no categories.
- A connection readout uses four session state codes, which the draft reads as
  play, fast forward, rewind and pause.

## Display formats

Described: prices as dollars and cents, or as a currency character followed by
a two-decimal value (about 0x14BFF0); two date and time layouts; hexadecimal
error and status codes.

## Music channel metadata

Fields for title, artist, album, composer, label and a music-service ID
(0x14BF94).

## Service pages

The image carries readouts for: guide statistics; the on-demand session
status; a tune log by frequency and TSID; the `TBF` tune block; an order log;
the database status report; the connected PID; and on-demand miscellany
(tuner, interface version, return channel, launch list). The
[donor image facts](donor-image-facts.md#what-the-strings-show) list what the
guide statistics page reports.
