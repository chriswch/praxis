# Developing Praxis

Praxis ships as one plugin, `plugin/`: the workflow, `plugin/skills/craft/`, with its script `scripts/wf.py`; and the standards, git rules, and voice it follows, `plugin/skills/applying-taste/`.

Each behavior is written down in exactly one place:
- `SKILL.md` says what the agent does.
- `wf.py` says what the script checks.
- The test names in `tests/test_wf.py` say what each behavior is.

README.md summarizes them for users. When a behavior changes, update README.md in the same commit.

## Commands

- **Run all tests:** `python3 -m unittest discover -s tests`
- **Validate the plugin and the marketplace:** `claude plugin validate plugin` and `claude plugin validate .`. The validator warns that the Claude manifest has no version. Keep it that way; see below.
- **Load this checkout's plugin for one Claude Code session:** `claude --plugin-dir plugin`
- **Try it in Codex without touching your setup:**
  1. Point `CODEX_HOME` at a temporary folder that holds a copy of your `config.toml` (without its `plugins` and `marketplaces` tables) and a link to `auth.json`.
  2. Run `codex plugin marketplace add <this checkout>` (or `chriswch/praxis --ref <branch>`).
  3. Run `codex plugin add praxis@chriswch-atelier`.

## Releases

- **Every commit on `main` ships to Claude Code users at once.** The Claude manifest has no `version`, so each commit is a new version. Keep the tests green before committing.
- **Each major version gets a tag (`v1`, `v2`, …) on the commit that starts it.** The Codex manifest's `version` is `<major>.0.0` and changes only with the next major. `v1` is the earlier skill set: stage skills chained by the first `craft`.

## Rules

- **`wf.py` uses only the Python standard library and runs on Python 3.9,** the macOS system Python.
- **Every `SKILL.md`:**
  - has only `name` and `description` in its frontmatter;
  - stays under 5k tokens, because compaction re-attaches only the first 5k;
  - contains no `${…}`, `$ARGUMENTS`, or `` !` ``, because these only expand when a skill is invoked.

  `tests/test_package.py` checks all three.

## Decisions to keep, and why

- **The Claude manifest has no `version`.** A version keeps users on it until you change it. Without one, every commit is a new version, and auto-update picks it up.
- **The Codex manifest's `version` follows the major version.**
  - Codex reinstalls a Git marketplace's plugins whenever it finds a new commit, whatever the version.
  - A changed version also refreshes installs from a local path.
- **SKILL.md runs the script as `python3 <this SKILL.md's directory>/scripts/wf.py`.**
  - Codex does not substitute `${CLAUDE_PLUGIN_ROOT}`.
  - Only Claude Code puts `bin/` on the PATH, and claude.ai refuses plugins that ship one.
  - Packaged skills may lose the executable bit.
- **`wf` reads `.praxis/config.json` itself instead of taking flags.**
  - The test and setup commands reach `sh -c` unchanged, so `$WF_MAIN` is never expanded by the agent's shell.
  - The file is JSON because Python 3.9 has no `tomllib`.
- **`.praxis/` goes into `.git/info/exclude`.** Team repositories cannot commit it.
- **Worktrees live at `<repo>/.praxis/<feature>/worktree`.** Untracked version files such as `.ruby-version` are found by walking up to the main checkout.
- **`pr-done` registers the subject the commit actually got,** and publish uses it as the PR title. Commit hooks may rewrite the message, for example to add a ticket key.
- **Problem, Approach, and Spikes are sections of Plan, not a step of their own.** Step mode already pauses after Plan, and none of them has a check that needs its own step. `wf next` refuses to leave Plan while one is empty, so skipping research or spikes is always written down with its reason.
- **Spikes run in Plan as well as Design.** An assumption the plan rests on that turns out false costs a redesign, or a restart in the middle of Build.
- **Spikes live in the feature folder, and Build starts from a clean worktree.** `wf pr-done` stages everything in the worktree, so a spike left there would be committed with the first PR.
- **No spike runs again after Build.** The sociable tests prove in-process behavior on the finished code, and a stubbed external service returns what a spike recorded. Running a spike again only proves the external service again, and running finished code against a real service can have side effects, such as notifications sent to real users.
- **A decision the request settles stands against research; a solution it only proposes does not.** A settled spec, such as a ticket's, carries context the agent lacks, such as what the team agreed on, so only evidence that it cannot deliver its goal reopens it, and only with the user. A proposed solution is one candidate among those research finds.
- **Review fixups are committed with `--no-verify`.** Commit hooks may rewrite the `fixup!` subject that autosquash looks for. The gate reruns the PR's tests afterwards.
- **The reviewer's model and effort are Agent tool parameters, not an agent file.** The tool's `model` parameter overrides an agent file, and a user's global rules may ask for a cheap model on every dispatch.
- **Publish checks `gh repo view` before it pushes anything.** Otherwise a `gh` account that cannot see the repository leaves branches pushed with no PRs.
- **Everything ships in one plugin.** Plugin dependencies exist only in Claude Code, and reading files across plugins has no portable way.
- **Praxis ships one specific style, not a neutral one.** Its standards and voice apply wherever nothing higher in the precedence has an opinion, so a repository with no conventions still gets consistent code.
- **The standards, git rules, and voice are a skill of their own, `applying-taste`.** Sessions that do not run the workflow need them too, and a copy kept anywhere else drifts.
- **The git rules are in `references/`, not `standards/`.** The reviewer sees only local commits on a working branch, and rules about branches made it report findings that do not apply.
- **Standards hold only rules that apply in any language and framework.** Practice for one framework or one repository goes in that repository's standards documents or taste.
- **Voice applies only to the text published with a PR.** Every later step builds from `plan.md`, and what the voice would do to the built result is unknown.
- **Publish checks every inline comment against its PR's commit before it pushes anything.** Review fixups move lines, and GitHub accepts a review comment only on a line of the PR's diff.
- **Inline comments are posted one by one, not as one review.** A `COMMENT` review requires a review body; a single review comment does not ([GitHub docs](https://docs.github.com/en/rest/pulls/reviews#create-a-review-for-a-pull-request)).
- **Inline comments are JSON.** `wf` sends their fields to GitHub as they are, for the same reason `.praxis/config.json` is JSON.

## Extending

Ask in order; the first "yes" decides where new content goes.

1. **Can a tool decide it** (formatter, linter, migration check)? Then it belongs to the repository's own tools or CI. A standard only names the tool.
2. **Is it a team convention for one repository?** Then it goes in that repository's standards documents, or in its `AGENTS.md`/`CLAUDE.md` if it has none.
3. **Is it a one-line decision for one repository?** Then it goes in that repository's `.praxis/taste.md`.
4. **Does it change how the workflow runs?** Then it goes in `SKILL.md`. A deterministic check goes in `wf.py`.
5. **Is it a code rule that holds in any language and framework?** Then it goes in the matching `plugin/skills/applying-taste/standards/<topic>.md`. A new topic gets its own file, and is named in applying-taste's `description` and file table, in craft's standards table (file, steps, what it applies to), and in README's list of what the standards cover. `wf` gives the reviewer every `skills/*/standards/*.md`.
6. **Is it about how the text published with a PR reads?** Then it goes in `plugin/skills/applying-taste/references/voice.md`. The reviewer never gets `references/`.
7. **Is it about how changes are committed, integrated, or published?** Then it goes in `plugin/skills/applying-taste/references/git.md`.
8. **Is it also needed outside a run, after you have asked an agent for the same job twice?** Then it becomes a new skill, `plugin/skills/<gerund-object>/`.
   - Its code rules go in its own `standards/`, and other reference material goes in `references/`.
   - The workflow reads it at the path `wf status` prints and never invokes it, so its frontmatter holds only `name` and `description`, and its internal links are relative.
   - Add a line to the workflow's `SKILL.md` that names the step that reads it.

Skill names are permanent once released: a plugin has no migration path for renaming a skill.

## Writing a rule

Every standards file is read whole at each step that uses it, and by every reviewer, so each line has to earn its place.

- **Add a rule only when it is already in use:** the maintainer applies it in review or in their own changes, or a run went wrong without it. A rule found only in a book waits.
- **One point, one place.** Search `standards/` and `references/` for a rule on the same point first, and change that rule instead of adding a second.
- **A rule about code, tests, or comments goes in `standards/`,** even when it also concerns commits or PR text, so the reviewer can quote it.
- **One instruction per bullet, in plain words.** Add the failure it prevents only where the rule would look arbitrary without it, and an example only where the words alone are ambiguous.
- **Use the established term when there is one** (gateway, characterization test), and name no author or book.
- **Leave out what goes stale:** counts ("the five gateways"), dates, versions, incidents, ticket keys. The source and the reasoning go in the commit message.
