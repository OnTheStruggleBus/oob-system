#!/usr/bin/env bash
set -euo pipefail

repository=${GITHUB_REPOSITORY:?}
run_url="${GITHUB_SERVER_URL:?}/$repository/actions/runs/${GITHUB_RUN_ID:?}"
summary=${GITHUB_STEP_SUMMARY:?}
namespace=automation/main-to-dev

git fetch --no-tags origin refs/heads/main:refs/remotes/origin/main refs/heads/dev:refs/remotes/origin/dev
main=$(git rev-parse refs/remotes/origin/main)
dev=$(git rev-parse refs/remotes/origin/dev)

if git merge-base --is-ancestor "$main" "$dev"; then
  printf 'No sync needed. dev %s already contains main %s.\n' "$dev" "$main" >> "$summary"
  exit 0
fi

if merge_result=$(git merge-tree --write-tree --name-only --no-messages "$dev" "$main"); then
  expected_tree=$merge_result
else
  merge_status=$?
  if [[ $merge_status -ne 1 ]]; then
    exit "$merge_status"
  fi
  {
    printf '## Dev sync requires conflict resolution\n\n'
    printf 'Main `%s` and dev `%s` conflict in these paths.\n\n' "$main" "$dev"
    printf '%s\n' "$merge_result" | sed -n '2,$s/^/    /p'
  } >> "$summary"
  exit 1
fi

branch="$namespace/$dev/$main"
branch_ref="refs/heads/$branch"
prs=$(gh api --paginate "repos/$repository/pulls?state=open&base=dev&per_page=100" \
  --jq '.[] | [.number, .head.ref, .head.repo.full_name, .user.login, .html_url, ((.body // "") | contains("<!-- oob-dev-sync -->"))] | @tsv')

current_url=
stale_prs=()
while IFS=$'\t' read -r number ref repo login url managed; do
  [[ $repo == "$repository" ]] || continue
  if [[ $login == 'github-actions[bot]' && $managed == true && $ref =~ ^automation/main-to-dev/[0-9a-f]{40}/[0-9a-f]{40}$ ]]; then
    if [[ $ref == "$branch" ]]; then
      current_url=$url
    else
      stale_prs+=("$number")
    fi
  elif [[ $ref == "$branch" ]]; then
    printf 'The sync branch is already in use by a pull request outside this workflow.\n' >> "$summary"
    exit 1
  fi
done <<< "$prs"

if remote_ref=$(git ls-remote --exit-code --refs origin "$branch_ref"); then
  # Fetch the object before inspecting it, including when checkout pruned its ref.
  git fetch --no-tags origin "$branch_ref"
  head=$(git rev-parse FETCH_HEAD)
  if [[ $head != "${remote_ref%%$'\t'*}" || $(git show -s --format=%P "$head") != "$dev $main" || $(git rev-parse "$head^{tree}") != "$expected_tree" ]]; then
    printf 'The existing sync ref has unexpected parents or content.\n' >> "$summary"
    exit 1
  fi
else
  lookup_status=$?
  [[ $lookup_status -eq 2 && -z $current_url ]] || exit 1
  head=$(git -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
    commit-tree "$expected_tree" -p "$dev" -p "$main" -m 'ops: sync main into dev')
  [[ $(git show -s --format=%P "$head") == "$dev $main" ]]
  [[ $(git rev-parse "$head^{tree}") == "$expected_tree" ]]
  git push origin "$head:$branch_ref"
fi

# A concurrent update can make this snapshot obsolete before its PR is filed.
tips=$(git ls-remote --exit-code --refs origin refs/heads/main refs/heads/dev)
if [[ $(awk '$2 == "refs/heads/main" {print $1}' <<< "$tips") != "$main" ||
      $(awk '$2 == "refs/heads/dev" {print $1}' <<< "$tips") != "$dev" ]]; then
  printf 'Main or dev moved while preparing this sync. Dispatch the workflow again on main.\n' >> "$summary"
  exit 1
fi

if [[ -z $current_url ]]; then
  body=$(mktemp)
  trap 'rm -f "$body"' EXIT
  cat > "$body" <<EOF
<!-- oob-dev-sync -->
## Summary

Bring approved main changes into dev while preserving both histories.

## Gate / Workstream

- Gate: no gate change
- Workstream / track / phase: ops
- Board item link: n/a, routine branch synchronization

## Branch and integration

- PR type: main → dev sync
- Source issue or authorized exception: automated clean sync under AGENTS.md §6
- Feature scope authorization: n/a, reviewed source history only
- Shared files, interfaces and dependencies: review the sync diff
- Rollup records: n/a
- Sync records:
  - Upstream main source: \`$main\`
  - Upstream dev base: \`$dev\`
  - Proposed head: \`$head\`
  - Expected and actual tree: \`$expected_tree\`
  - Conflict resolutions and deviations: none

## Findings & open items touched

None introduced by the sync merge.

## Evidence

No new box-visible claims. [Workflow run]($run_url) verified the merge tree and both parents.

## Docs (same-commit rule)

- [ ] Verify the sync brings the source docs with the code
- [ ] Verify cargo doc, OpenAPI drift and any applicable runbook entry

## Test evidence

- [ ] Required dev PR checks, including nextest, clippy, fmt and cargo-deny
- [ ] Schema and lineup CI if applicable
- [ ] Assess canary impact

## Safety declarations

- [ ] Verify no secrets, dumps or key material in plaintext
- [x] No destructive box operation
- [x] RF plant untouched
- [ ] Verify the diff contains no live-plant, licensed-service or third-party content

## Review routing (required before merge)

- Contributor GitHub login: github-actions[bot]
- Authoring role: repository sync workflow
- Issue: n/a
- Assigned reviewer logins: orchestrator assigns QA and architect
- Assigned PO GitHub login: n/a for a sync without scope changes
- Verified review links and exact reviewed head: pending
- [ ] oob-qa — bug review on the current head
- [ ] oob-architect — drift review on the current head
- Commits without an Oob-Role trailer: n/a for the merge commit and inherited main history

## Disputed findings

None.

## Merge readiness

- [ ] Required reviews are completed and current
- Base-only merges since the last review: none
- [ ] Both recorded input SHAs still match upstream and accepted dev scope survives
- [x] Linked PO acceptance n/a for the clean sync without scope changes
- [ ] Required hosted PR checks passed
- [ ] Ready for Marshal to use **Create a merge commit**
- [ ] Definition of done met
EOF
  current_url=$(gh pr create --repo "$repository" --base dev --head "$branch" \
    --draft --title 'ops: sync main into dev' --body-file "$body")
fi
printf 'Current dev sync PR: %s\n' "$current_url" >> "$summary"

# Close only obsolete PRs opened by this workflow, after a replacement exists.
for number in "${stale_prs[@]:-}"; do
  [[ -n $number ]] || continue
  gh pr close --repo "$repository" "$number"
done
