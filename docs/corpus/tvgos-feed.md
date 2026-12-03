# TVGOS feed research

These leads come from earlier static-analysis notes for one cable edition of
TV Guide On Screen. Every finding is **hypothesized** under the
[corpus rules](README.md). The notes are research inputs for W8 after its gate
criteria are met. The fleet census determines the fidelity target
([Reproduction Plan §4.1](../Oob%20Reproduction%20Plan%20—%20mini-headend.md#41-w8--guide-classic-i-guide-marshals-requirement)).
The proposed authoring tool is described in the
[VueGuide+ specification](../VueGuide+%20Specification%20—%20Guide%20Authoring%20and%20Management.md).

## Sources

The [donor image notes](donor-image-facts.md) associate the guide application
with I2. The [interface summary](tvgos-ui-facts.md) comes from earlier notes
that referred to unavailable extracts. The DCT2500 platform notes came from
I3, whose source identity is unresolved. None has been confirmed on this
project's boxes.

## Transport

- Tuning diagnostics suggest that the application can select a channel by
  frequency, transport stream ID and virtual channel number. This leaves the
  delivery path and the meaning of individual tuning fields open.
- O13 remains open. The research does not establish in-band versus out-of-band
  delivery, the carrier's payload format or whether other box classes use
  the same feed.
- The DCT2500 platform notes report a guide reacquisition trigger. The notes
  do not tie that trigger to the I2 application.
- The reported software filtering state suggests that the platform may handle
  section filtering. The notes establish neither the filtering parameters nor
  a compression format.

## Listings source and locale

The notes suggest several listings sources, each with its own processing path.
How the box selects a source is unknown. Guide diagnostics report country and
language fields. See [language observations](tvgos-ui-facts.md#languages).

## Capability and version fields

Guide diagnostics appear to report filtering state, software version, local
information flags and media capabilities. The flags and their interpretation
are open. The notes distinguish application and delivery object versions,
without establishing whether the feed carries either.

## Logical data model

The earlier notes suggest two logical layers, schedule entries and program
metadata. The evidence is weak because the referenced extracts were not
supplied. The [record and database summary](tvgos-ui-facts.md#records-and-database)
describes client diagnostics. It does not establish a wire format. Whether
genres or categories arrive with the feed remains open.

## Operator messages and on-demand menus

The application notes describe a message display and a hierarchical on-demand
asset menu. Message format, delivery and slot count remain unknown. The
[on-demand observations](tvgos-ui-facts.md#on-demand-markup) are limited to
client behavior suggested by static analysis.

## Behavioral follow-up

When the gates allow, compare guide diagnostics on the closed plant with no
feed, an empty candidate carrier, and the selected test input. Record a
separate capture for each claim. Keep captures with identifying information in
the approved secret tier under AGENTS.md §5.
