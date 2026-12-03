# Oob release tag template

Marshal selects the next unused `rel/<carrier>` in the
[hunt-table order](../docs/Project%20Milestones%20%26%20Stage%20Gates%20%E2%80%94%20mini-headend.md#7-gate-register-living-log)
and the exact commit on `main` to release. Copy just the annotation body
below into a text file and replace every placeholder. Use `n/a` for
fields that do not apply. Cite box-visible claims with their capture
paths under `lab/captures/`. Keep sensitive content out of the annotation.
Gate dispositions are recorded separately with `gate/gN` tags.

To create the annotated tag, set `release_tag` to the selected tag,
`release_main_commit` to the full commit SHA, and
`release_message_file` to the filled text file. Run the command below.

```sh
git tag -a --cleanup=verbatim -F "$release_message_file" "$release_tag" "$release_main_commit"
```

## Annotation body

```text
Oob <release tag> — <short release title>

**Main commit** `<full commit SHA>`

## Changes

- <User-visible change and PR or issue link>

## Verification

- **QA review** <link or n/a>
- **CI run** <link for the release commit>
- **Documentation** <doc-site artifact for the release commit>
- **Gate and captures** <existing gate tag and capture paths, as applicable, or n/a>

## Upgrade notes and known limitations

- <Operator actions, compatibility caveats, or n/a>
```
