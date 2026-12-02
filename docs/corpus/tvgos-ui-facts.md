# TVGOS interface facts

These independently written observations summarize second-hand static analysis
of the I2 guide application listed in [donor image facts](donor-image-facts.md).
The underlying extracts are unavailable for this summary. All findings remain
**hypothesized**. The [corpus rules](README.md) describe publication and evidence
requirements.

## Screens

The notes describe a main menu, a channel-and-time grid, program details,
an operator-message screen, purchase and parental settings, on-demand asset
menus and service diagnostics. Program details include ordinary metadata such
as a title, description, episode, cast, rating, audio and caption indicators.

## Grid

The notes suggest rows of sixteen cells, indicators for cell state and a time
header. The meaning of the cell indicators is unknown. The notes also report
resources that may help fit program text to grid cells.

## Languages

The notes report English, French, Spanish and Portuguese material, with uneven
coverage in the analyzed build. Country and language may come from
provisioning.

## Records and database

A client-side record display suggests a multi-part identifier. The field
meanings and any wire encoding remain open. A database diagnostic appears to
report content slots, listing gaps, purge reasons and memory use.

## On-demand markup

The notes suggest a hierarchical asset menu with links in both directions and
launch entries associated with service sources. Session diagnostics indicate
several playback states. The wire format is unknown.

## Music channel metadata

The notes report fields for title, artist, album, composer and label, with a
service identifier. Their presence in the image does not establish how they
are delivered.

## Service pages

The notes describe guide statistics, on-demand session state, tuning
information, database status and the connected PID.
