---
name: writing-pull-requests
description: Writes and publishes pull requests for commits that already
  exist, one PR or a stack - the title, a description that explains the
  domain before the implementation, the author's inline comments, and a
  PR comment for a script someone must run by hand - then checks every
  inline comment against its PR's diff, opens the PRs, or updates an
  open PR's description. Use when asked to open, publish, or update a
  pull request or to write its text, in any repository, including for
  the commits a Praxis craft run left.
---

# Writing pull requests

The reader is a reviewer who knows the codebase but has not seen this change, and often not its domain. Later readers use the description as the record of why; the diff only shows what. If you made the commits, have a fresh subagent write the text from this file, so it reads the code the way the reviewer will.

## Gather

Read the ticket and any notes from the work (a craft run's change notes, one per commit), the repository's PR template, its title and language conventions (`.praxis/taste.md`, standards documents), and related branches and PRs for the same ticket (`git branch -r --list '*<ticket>*'`). For an open PR, start from its current description: people may have edited it.

If a craft run left a plan (`.praxis/<feature>/plan.md`), also read its Problem, Requirements, and Design, for the rules before and after. Take only what this PR does: the plan covers the whole feature, including rejected approaches and other PRs, and the code may have moved past it.

Each PR is a run of neighbouring commits. Take the grouping from the user or from the plan's `## Pull requests`; where neither gives one, group the commits by `applying-taste/references/git.md`, in the folder next to this skill's.

## Write the description

Fill the template's sections in its order and keep its footer; tick only the boxes the commits make true. Write in the language of the repository's PRs, keeping technical terms in English.

1. **Why**: the need, in a sentence or two, with the ticket link.
2. **Domain**: the rules and behavior before, the problem with them, and the rules and behavior after, in the words the product and the business use. No class, method, table, or file names: someone who knows the product but not the code must follow it. Explain a domain term the reviewer may not know when it first appears.
3. **Implementation**: which part of the system carries each rule, and the design decisions with their reasons. What was deliberately left out, and what would bring it in.
4. **Notes**: only what someone must do or watch, each kind under a `###` subheading in the PR's language (in zh-TW: 系列順序, 合併前, 上線順序, 已知未涵蓋). Say in words whether each item is done or still to do; no checkboxes, which GitHub counts as the PR's tasks.

Known gaps are the part reviewers most need and writers most often drop. Look for them: a value a related branch sends that this one ignores, and other ways in (imports, APIs, other screens) that still follow the old rule. For each, say what breaks, for whom, and who decides or where it gets fixed, not the code to write. Never cut a gap to save space.

Keep it short: one sentence per line, each point once. Leave out what the diff already shows: file lists, test lists, commands, counts. Link another ticket instead of writing its key. Check every claim against the code at the tip.

## Inline comments

Only where the diff leaves a reviewer asking why: this line's role, the previous behavior, a constraint, dated evidence. One point, one or two sentences, on a line the PR adds. Never restate the code.

A PR comment is only for a script someone must run by hand: why it exists, what it does, when and how to run it, how to verify.

## Files

Into `.praxis/pr/<last branch, with / as ->/`, for each PR `i` in stack order: `<i>.md` (first line `# <title>`, then the description); `<i>.inline.json`, a list of `{"path", "line", "body"}` with `line` numbered in the tip commit; `<i>.comment.md` when there is a script.

## Check and publish

`pr` is `python3 <this file's directory>/scripts/pr.py`, run in the repository.

- `pr check <folder> <base> <tip>…`, tips in stack order. Move or drop a comment it refuses, then show the user the folder and the titles.
- Only when the user says so: `pr publish [--draft] <folder> <base> <tip>:<branch>…`, each branch named by the repository's convention. For a stack, then add a Series order to each description (one line of purpose, the `#n` list with this PR marked, rollout constraints) and run `pr edit <folder> <i>:<number>…`.
- To update an open PR: change only what new commits or the user's request change, keep what people added, then `pr check` and `pr edit`. Once published, a change is a new commit on the branch.
