# Research

Cited research notes from oob-expert (research desk). Each note names its
question, lists sources with URLs, labels its claims (**documented /
community-corroborated / single-source / speculation**), and states the
design consequence so the architect and Marshal can decide. Notes land
in the same commit as the work that needs them (AGENTS.md §3) and the
book build picks them up as sub-chapters automatically
(`ops/docs-summary.py`), so adding one needs no document-map row.

Standing rules for notes here:

- **No paywall bypasses.** When the primary source sits behind a
  paywall (SCTE, ANSI, IEEE), the note cites the webstore page or an
  index, summarizes from freely available context, and flags the
  acquisition as an open item for Marshal (AGENTS.md §11; sister to
  O7 for SCTE 55-1).
- **No secrets, no keys, no box-identifying captures.** Research notes
  cite by path if they need to reference a `lab/captures/` file under
  the git-crypt tier; they never quote one (AGENTS.md §5).
- **Confidence labels are not optional.** A speculated claim is labelled
  so, and a well-labelled "unknown" is a good deliverable (the
  oob-expert role file).
