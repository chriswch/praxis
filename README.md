# Praxis

Praxis is an agent workflow for Claude Code and Codex. It takes a problem from its symptom to a solution shown to work, and one feature from a request to reviewed commits, grouped into pull requests.

For a feature, it finds the root problem and a root solution, researching the candidates and testing each one with throwaway spikes before it picks, clarifies the requirements, designs the data model and API, and builds each story test-first in the feature's own git worktree. A fresh reviewer checks every story. When you ask for the pull requests, a writer who has not seen the work writes their text, and Praxis publishes them only when you say so.

## How a problem is solved

```
Where to stop   your words decide: the cause, a proposal, the finished
                change, or a judgment on someone else's proposal
  |
Problem         the root problem, its root cause, and the evidence
Approach        official and mainstream practice researched before any
                solution, or a line on why not; 2-3 candidates compared
Spikes          throwaway scripts test what every candidate rests on;
                only then is the one that fits the project recommended
Questions       only the decisions that are yours, each with a
                recommendation; the rest is decided and listed
  |
Carry it out    only when you asked for it; done when the original
                problem is seen gone
Report          the answer, the domain, the implementation, then what
                you have to decide; facts apart from inferences
```

It works on any problem: a bug, an alert, a choice of tool, a machine's setup, a pull request to judge. When a later step proves an earlier one wrong, it goes back.

## How a feature is built

A run of the workflow follows the same Problem, Approach, Spikes, and Questions.

```
start     a worktree at .praxis/<feature>/worktree, from the remote
          default branch; your own checkout is never touched
  |
Plan      the root problem, its root cause, and the evidence; the
          root solution, picked from candidates that were researched,
          compared, and each spiked; goal, rules with key examples,
          out of scope, assumptions; questions for you; stories that
          can each ship on their own
Design    data model and schema (type, nullability, reason per field),
          API, layering, spikes for its own assumptions; destructive
          changes need your approval
  |
  +- for each story
  |  Build    scenarios -> commit plan -> for each commit: tests,
  |           freeze, code, a change note, then commit only when its
  |           tests pass
  |  Review   a fresh reviewer, up to 3 rounds; then each commit of
  |           the story is tested again on its own
  |
Feature review   the whole branch, checked against the requirements
Finish           the commits grouped into pull requests, and a final
                 message
```

Pull requests are a separate skill, for this run's commits or any others:

```
Gather    the commits of each PR, the change notes, the plan, the
          ticket, the PR template, related branches and PRs, an open
          PR's current text
Write     by someone who has not seen the work: title, description,
          inline comments, and a PR comment for a script someone
          must run by hand
Check     every inline comment sits on a line its PR adds
Publish   on your word: one branch per PR, stacked PRs, comments
```

- **One PR per concern, in as many commits as it takes.** The run makes one commit per step (tidying, schema change, behavior, cleanup), each passing its own tests. Once everything is built and reviewed, and the sizes are known, it groups them: one PR for the whole ticket, minus schema migrations, a part that must deploy first, the backend or the frontend where your repository has them reviewed separately, and a different concern that is large or that changes what users or callers already get. You can ask for another grouping before anything is published.
- **Disclosed test edits.** Before a behavior commit's code is written, its tests are frozen. If the commit changes them afterwards, the final message says so.
- **Local commits only.** Nothing leaves your machine until you ask for it, and Praxis never merges.

### Modes

- **auto** (default): runs to the end, stopping only when it needs you:
  - a question it cannot settle from the code, your rules, or research, including evidence that a decision your request settles cannot deliver its goal or only patches the symptom, a gap where the options give users different behavior, a convention or a tool everyone on the project would have to follow, and any part of the request it could not read, such as an image;
  - a missing permission or environment;
  - a test that already fails on the base commit;
  - a destructive schema or API change you have not approved in your own words;
  - any other step that destroys data, cannot be undone, or reaches other people or shared systems, before it takes it.
- **step**: also pauses after every step; Build pauses once per story. Your reply continues the run.

### What it writes

Everything goes under `.praxis/` in your repository, which Praxis adds to `.git/info/exclude`, so it is never committed.

| Path | Holds |
|---|---|
| `.praxis/config.json` | how to run the repository's tests, and how to prepare a new worktree |
| `.praxis/taste.md` | this repository's taste: where its standards documents are, and rules you stated for it |
| `.praxis/<feature>/plan.md` | problem, approach, spikes, requirements, questions, stories, design, review findings, pull requests; a problem solved outside a run uses only the first five, and only when the work outlasts the conversation |
| `.praxis/<feature>/spikes/` | the throwaway scripts that test the plan's assumptions |
| `.praxis/<feature>/prs/` | each commit's change note: what it changes and why, for the reviewer and for whoever writes the pull request |
| `.praxis/<feature>/pr/` | each PR's title, description, inline comments, and PR comment, once you ask for the pull requests |
| `.praxis/<feature>/worktree/` | the feature branch |

## Install

### Claude Code

```shell
/plugin marketplace add chriswch/praxis
/plugin install praxis@chriswch-atelier
/reload-plugins
```

Every commit to `main` is a new version. To get updates automatically, open `/plugin`, go to **Marketplaces**, select **chriswch-atelier**, and choose **Enable auto-update**.

### Codex

```shell
codex plugin marketplace add chriswch/praxis
codex plugin add praxis@chriswch-atelier
```

Codex refreshes the plugin when it finds a new commit, both in a background check at startup and on `codex plugin marketplace upgrade`.

Codex's default sandbox blocks the network and keeps `.git` read-only. That stops the fetch, the worktree, the commits, and publishing. Allow both in `~/.codex/config.toml`, and add the `.git` of each repository you run Praxis in:

```toml
[sandbox_workspace_write]
network_access = true
writable_roots = ["/absolute/path/to/your-repo/.git"]
```

### Requirements

- `python3` 3.9 or later. The macOS system Python is enough.
- git 2.31 or later.
- A remote named `origin` with a default branch.
- `gh`, logged in to an account that can see the repository, to publish.

Start Claude Code or Codex from inside the repository. That way per-directory settings, such as a direnv `.envrc` that picks the `gh` account, are in effect.

## Use

- **Solve a problem:** describe it, and say how far to go: why it happens, how to solve it, or fix it. An agent can load the skill on its own; to ask for it, use `/praxis:solving-problems` in Claude Code and `$solving-problems` in Codex. When the solution is a feature, a run started with the same name continues from its notes.
- **Start a feature:** describe it and ask for Praxis. In Claude Code use `/praxis:craft`; in Codex use `$craft`. Add "in step mode" to pause after every step.
- **First run in a repository:** the agent writes `.praxis/config.json` and a line in `.praxis/taste.md` that points to the repository's standards documents. Check both once. `test_cmd` must contain `{files}`.

  ```json
  {"test_cmd": "bundle exec rspec {files}", "test_glob": "spec/**/*_spec.rb", "setup": "cp \"$WF_MAIN/config/database.yml\" config/"}
  ```

- **Resume:** open a session in the repository and ask to continue the run. The state lives in `.praxis/<feature>/`.
- **Changes after the run:** ask for them. Each one goes into the commit it belongs to, and every commit's tests run again.
- **Pull requests:** ask for them. Someone who has not seen the work writes each PR's text from the commits, the change notes, and the plan (a fresh subagent, when the session made the commits), and you get the folder to read. Then say publish, and whether you want drafts: Praxis pushes one branch per PR, named by the repository's branch convention from its taste or its standards documents, opens the stacked PRs, and posts each one's inline comments and, for a script someone must run by hand, its PR comment. In Claude Code the skill is `/praxis:writing-pull-requests`; in Codex, `$writing-pull-requests`. It works on any commits, not only a run's.
- **Changes after publishing:** each one is a new commit on the branch of the PR it belongs to. Praxis never rewrites a published branch: no rebase, amend, squash, or force push.
- **Outside a run:** Praxis's standards and git rules are their own skill, so any task can follow them without the workflow. In Claude Code use `/praxis:applying-taste`; in Codex use `$applying-taste`. An agent can also load it on its own when it designs, writes, tests, or reviews code.
- **Clean up:** after the PRs merge, remove the worktree (`git worktree remove`), delete the branch named after the feature, and delete `.praxis/<feature>/`.

## Versions

This is Praxis v2: `solving-problems`, how any problem is solved; the workflow skill, `craft`, with its script; `applying-taste`, the standards and git rules the workflow follows; and `writing-pull-requests`, which writes, checks, and publishes the pull requests, with its own script.

v1, the earlier set of stage skills chained by the first `craft`, is tagged `v1`.

## Rules the agent follows

Precedence, from highest:

1. **Repository taste** (`.praxis/taste.md`)
2. **The repository's committed conventions:** its standards documents, `AGENTS.md`, `CLAUDE.md`, lint and CI config
3. **Praxis's standards:** one specific style for design, naming, errors, dependencies, tests, schema and data changes, and comments, independent of language and framework
4. **Current official or mainstream practice** for the repository's versions, with a cited source
5. **Existing code**, only where nothing above has an opinion

A higher rule overrides a lower one only on the point it states. These rules apply to new code and to code a story changes anyway. A repository with no conventions of its own still gets Praxis's style.

Research picks the approach; the precedence decides how its code is written, and a candidate that breaks a higher rule is out. A decision your request settles, such as a ticket's spec, stands unless evidence shows it cannot deliver the goal, and then Praxis asks you. A solution your request only proposes is one candidate, and a better one found by research replaces it. Either way, the final message names the alternative.

PR text follows Praxis's voice, except where the repository's PR template and documentation conventions say otherwise. The voice covers only the text published with a PR: its description, inline comments, and PR comment. `plan.md`, the change notes, and the agent's messages do not follow it. It explains the rules and the behavior in the domain's own terms first, as they were and as they are now, then the implementation, and it keeps every known gap.

## Design philosophy

- **Build what the request needs, and nothing more.** No speculative fields, options, or abstractions. Special cases wait until they actually happen.
- **Evidence before design.** The plan states the root cause with its evidence and a solution that removes it rather than patching the symptom, compares approaches from official and mainstream sources, and runs a throwaway spike for every assumption it can check, of every candidate, before it picks one, so the design rests on behavior the agent has seen run. Once Build starts, the tests take over: in-process behavior runs for real, and a stubbed external service returns what a spike recorded.
- **One living document.** `plan.md` is the only handoff between steps. The agent rereads its inputs at the start of every step, so compaction or a new session loses nothing.
- **Scripts check, the model judges.** The bundled `wf` script records where the run is and refuses to move on when a deterministic check fails. Everything that needs judgment is left to the agent.
- **Tests prove behavior.** Tests are sociable: they use real collaborators, including the project's own database, and mock only third-party services, the network, and the clock. They cover the happy path plus failures with real consequences.
- **The reviewer judges what landed, not what was intended.** It never sees the plan or the conversation; only the feature review also gets the requirements. Each commit's change note carries the reasons and evidence for its decisions. It reports only four things:
  - behavior that does not match the change note;
  - a failure with real consequences;
  - code that can be deleted;
  - a broken rule.
- **PR text is written last, by a writer who has not seen the work.** It is written once, against the commits that actually land, for a reader who knows the codebase but not the change, and every claim in it is checked in the code. No second agent edits it: a script checks what needs no judgment, and you read it before it is published.
- **You stay in control of what leaves your machine.** Spikes change nothing outside your machine, destructive changes need your approval in your own words, publishing waits for your word, and merging is always yours.

## Developing Praxis

See [docs/development.md](docs/development.md).
