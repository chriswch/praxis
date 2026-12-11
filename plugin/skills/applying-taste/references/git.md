# Git and PR workflow

How changes are committed, integrated, and published.

- One slice is one set of commits; two slices never share a commit.
- An urgent fix changes only the path that fails and is still split into small PRs; the one that unblocks users ships first.
- Independent changes merge separately: never bundle unrelated changes into one PR to save a deploy. Combine them only when they must merge together.
- A problem found along the way that the change does not need is listed for the user, to become its own ticket or PR, not fixed in passing.
- When one deployable part (web, worker, frontend) starts sending something another must accept or recognize (a parameter, data, a code), the receiving part deploys first, and the description states the order. When the gap would break payments or background jobs, the receiving part is a PR of its own, merged first; otherwise one PR may hold both if its description says what fails during the gap.
- Never put a self-made number (`S-001`, `slice 3`) in a ticket title or a commit: the ticket system already holds where a change belongs and in what order, and a second copy of that state drifts. Such numbers belong only in a single working document that can be regenerated whole.
- Until a branch has a PR or reaches a shared branch such as staging, you may rebase it and push with `--force-with-lease`.
- After that, never rewrite it: no rebase, amend, squash, or force push. Bring other branches in with `git merge`, and make every change, including one from review, a new commit, so each review round can be read on its own. When a merge cannot resolve something, ask the user.
- In a working tree that other agents or tools use at the same time, stage explicit paths, never `git add -A`: the tree may hold files someone else left there.
