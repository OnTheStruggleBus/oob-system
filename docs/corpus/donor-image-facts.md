# Donor image facts

These project-authored summaries describe earlier static-analysis notes for
DCT-family and DVi-family images. Every finding is **hypothesized** under the
[corpus rules](README.md). The public project does not distribute those images.

## Provenance and handling

The earlier notes describe images obtained from community distributions. This
page was written from those notes. The source URLs, receipt dates, tools and
flags, and private custody records are unconfirmed. The notes do not establish
authenticity or a chain of custody. These gaps remain open for the designated
researchers to reconcile through the future private intake. Public GitHub is
for independently written facts and research summaries.

The references below are local labels for the earlier notes. They do not
identify download locations, devices or deployments.

| Reference | Images reported in the notes |
| --- | --- |
| I1, I2 | DCT2224 platform object and an SPI flash image |
| I3, I4, I5 | DCT700/DCT2500 platform and boot images |
| I6, I7 | DCT2224 personality flash images |
| I8–I11 | DVi3000 application and boot images |

The two drafts disagree on which exact files were used for I3, I4 and I5.
Treat findings for those images as provisional until the researchers reconcile
the inputs. Claims that could not be separated from private records are omitted.

## DCT2224 platform and guide

The notes report a 07.93 platform object in I1 and I2. Their platform portions
were reported as about 99% identical, with differences concentrated around
the vector and boot regions. The analyzed structures are consistent with the
m68k family. The purpose of the differences is unknown, and agreement alone
cannot establish authenticity.

Only I2 was reported to contain a resident guide. The notes identify the
application as TV Guide On Screen 05.01. This identifies one donor build.
The fleet census determines Oob's target.

The notes describe an object directory with fixed-width name fields and
separate fixed-width attribute records. They also describe guide statistics
for filtering state, software version, memory, country, language and the
connected PID. Tuning diagnostics suggest a channel selection involving
frequency, transport stream ID and virtual channel number.
[TVGOS interface facts](tvgos-ui-facts.md) and
[TVGOS feed research](tvgos-feed.md) cover the guide findings and their limits.

## DCT700 and DCT2500 platform and boot

The notes report platform version 3.38 and separate boot objects. The platform
container declares two sections. The analyzed file was reported to contain one
gzip-compressed section and a short trailer. The decompressed size and its
header length field differed by eight bytes. Whether the second section ships
separately or the image was incomplete is unknown.

The platform notes describe VxWorks and diagnostics for hunting, download
acceptance, emergency alerts and on-demand services. They report no resident
guide application. The boot notes suggest platform decompression and signed
object handling. The exact file identities, signature checks and trust
relationships remain unresolved.

## DCT2224 personality flashes

The notes report similar initial code structure consistent with m68k. They
do not identify a resident guide in either image. These are hardware-family
observations. Private record contents, metadata and deployment configuration
are outside the scope of the public summary.

## DVi3000 set

The notes report two application and two boot images. They describe diagnostics
for conditional access, video on demand and emergency alerts, plus service
information tracking for PAT and NIT versions. Boot notes suggest certificate
support, with validation behavior unresolved. This is background on a later
generation outside the current bench plan.

## Checking these facts

A fleet census can corroborate a reported platform and resident application.
Other box-visible behavior still needs its own capture. The provenance gaps
above remain separate from any future hardware result.
