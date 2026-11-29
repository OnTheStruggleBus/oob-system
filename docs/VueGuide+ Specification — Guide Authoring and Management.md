# VueGuide+ Specification — Guide Authoring and Management

- **Date:** 2026-11-28
- **Status:** Proposed — records a scope ruling and awaits Marshal's review.
  It opens no build work: guide work is W8, behind later gates.
- **Companion to:** [Reproduction Plan §4.1](Oob%20Reproduction%20Plan%20—%20mini-headend.md#41-w8--guide-classic-i-guide-marshals-requirement),
  [Console §4.9](Management%20Console%20Specification%20—%20Oob%20Console.md#49-guide),
  [ADR-003](ADR-003%20—%20Configuration,%20Extensibility%20and%20Distribution%20Model.md)

## 1. The scope ruling

Marshal's ruling, as relayed by the orchestrator session on 2026-11-28. The
wording below is the relay's:

> VueGuide+ is the operator-side authoring and management tool — the box is
> the behavioral oracle.

The relay adds that the real TVGOS application on the box dictates how the
guide renders; that VueGuide+ is the operator tool for creating and managing
guide content (listings, messages, on-demand menus, customization); and that
users with the TV Guide interface use VueGuide+ to customize and manage it.

This replaces an earlier draft that described VueGuide+ as a reimplementation
of that application's interface.

On the same day Marshal added, in this page's authoring session: "Box is ref
still counts". It is read here as answering whether the rule also holds if the
fleet census finds i-Guide: the box is the referee whichever resident
application it runs. Which application that is stays a census finding
([Plan §4.1](Oob%20Reproduction%20Plan%20—%20mini-headend.md#41-w8--guide-classic-i-guide-marshals-requirement)).

## 2. Who does what

| Part | Role |
| --- | --- |
| Resident guide application on the box, whichever the census finds | Renders the guide. What it accepts and shows is the referee (AGENTS.md §2) |
| VueGuide+ (`oob-guide`) | The operator's means to author and manage guide content, and to turn it into what the box accepts |
| Oob Console | Holds the screens: [Console §4.9](Management%20Console%20Specification%20—%20Oob%20Console.md#49-guide) is the guide control room. This page adds no second operator interface |

VueGuide+ keeps the parts already defined for it: the listings synthesizer,
the guide feed and, if it is ever reached, the fallback grid. The ruling does
not mention the fallback, so the plan's text on it is unchanged.

## 3. What the operator manages

Box-side leads are `hypothesized` static-analysis reports from
[TVGOS interface facts](corpus/tvgos-ui-facts.md) and
[TVGOS feed research](corpus/tvgos-feed.md). None is a confirmed format.

| Content | The operator manages | Box-side leads | Unknown |
| --- | --- | --- | --- |
| Listings | Schedule entries and program information from the schedule database | Record ID format; per-language labels; no resident genre table | The data protocol, and whether it travels in-band or out-of-band (O13) |
| Operator messages | Text, language variants, which message is active and when it expires | A message screen with an empty state | Record format, delivery path, number of slots |
| On-demand menus | The asset tree and the mapping from launch entries to sources | `@tag=value;` markup with hierarchy forms | The wire form. Depends on the [on-demand specification](VOD%20&%20PPV%20Simulation%20Specification%20—%20mini-headend.md), which is proposed |
| Customization | Presentation settings the box accepts: genre palette, brand slot, guide themes | Country and language values; a settings address on the rating block | Which of these the resident application takes from data at all |

The message composer is already marked a W8 stretch item in Console §4.9.
This page does not change that.

## 4. Content model

A proposed logical model for authoring, not a wire format:

- **Showing:** a schedule entry (channel, start, end, program).
- **Info:** program metadata (title, episode, description, cast, rating,
  advisory, genre, year, audio, captions).
- **Genre table:** authored data, empty until the operator or the sample
  content fills it.
- **Message:** text per language, active state, expiry.
- **Asset menu:** assets, their parent links and launch mappings.
- Prices carry an amount and a currency. How they look on screen is the box's
  business.

If the box-side record ID format holds up under capture, authored records need
an identifier that can be expressed in it.

## 5. Rules that already apply

- Guide content is configuration: it lives in the `oob-dac` store, changes
  through the Console or API, and is validated, revisioned and journaled
  (ADR-003). No git, no pull requests.
- User-made content and imported packs are labelled `user-defined`. Guide
  themes may travel in community packs.
- Listings and messages are self-authored. No broadcaster content ships or
  travels in a pack (AGENTS.md §5).
- The brand skin is a per-deployment slot; none ships.
- Period behavior is preserved. VueGuide+ does not hide redraw lag or
  degradation on the box (AGENTS.md §8).

## 6. Not VueGuide+ requirements

Grid layout, text fitting, fonts, favorites, tuning screens, purchase and
parental screens and the box's diagnostic pages belong to the resident
application. VueGuide+ does not reproduce them. Where they limit what content
can show, that limit is learned from the box and applied when content is
authored.

## 7. How it would be shown to work

Acceptance criteria are set per issue by oob-po. The evidence they would rest
on is a capture under `lab/captures/` showing that:

- an authored listing appears in the resident grid;
- an authored message appears on the message screen;
- an authored on-demand menu can be navigated on the box;
- an authored customization changes what the box shows.

Until such a capture exists, nothing here is `verified`.

## 8. Open questions

- **Where the screens live.** §2 assumes Console §4.9.
- Whether the one-line definitions of VueGuide+ elsewhere (AGENTS.md §4, the
  README) should name authoring and management.
- The data protocol, the message format and the transport (§3).
- Static analysis of the guide image reports music channel metadata fields
  (`hypothesized`,
  [TVGOS interface facts](corpus/tvgos-ui-facts.md#music-channel-metadata)),
  but music metadata is not in the ruling's list.
