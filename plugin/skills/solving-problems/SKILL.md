---
name: solving-problems
description: Takes a problem from its symptom to a solution shown to
  work - finds the root cause and its evidence, researches official and
  mainstream practice, tests every candidate solution with throwaway
  spikes, picks the one that fits the project, and asks the user only
  for the decisions that are theirs - then stops at the diagnosis or the
  proposal, or carries it out and checks that the problem is gone. Use
  when asked why something happens, how to fix, solve, or improve
  something, which tool or approach to choose, or whether a ticket, a
  proposal, or a pull request solves its problem, in code or outside
  it. To build a feature with Praxis use craft, which includes these
  steps.
---

# Solving problems

Work through the sections in order. When a later one proves an earlier one wrong, go back. Where a problem needs no spike, say why in one line.

If the problem is doing harm right now (data exposed, users blocked), say so at once and ask to contain it first, with the smallest step that can be undone and that keeps the evidence. That is not the solution.

## Where to stop

The request says how far to go; when it does not, stop at the proposal.

- **Why something happens:** the cause, and what you recommend. Change nothing.
- **How to solve it, or what to choose:** the proposal, with its spikes run and its questions listed. Change nothing.
- **Fix it, build it, set it up:** through Carry it out.
- **Whether a ticket, a proposal, or a pull request is right:** from the problem it names, work out your own Problem and Approach before you read its solution, then report both and compare them.

## Problem

- What the user wants, what happens now, and for whom.
- The root problem, not the symptom: what is wrong or missing, its root cause (for something new, the underlying need and the hard part), and the evidence: code paths, logs, data. There can be more than one cause.
- Reproduce a bug first. A cause is confirmed when it explains every symptom and has survived a check that could have disproved it; mark any other as a hypothesis.

## Approach

- The root solution: one that removes the root cause instead of patching the symptom, and how it does.
- Research before you propose any solution, however small or obvious the problem looks: official docs for the versions in use, then mainstream practice, then community sources, citing the URLs you read. If you skip it, say why in one line of your answer.
- Compare 2-3 candidates when ways to do it differ in what users see or in the cost of changing course later, when the work uses a library, platform, API, or protocol in a way this project has not, or when the cause is unclear.
- Start from the cause, not from what exists: the current implementation is one candidate, and so is a solution the request only proposes; a better one wins, listed as Assumed. A decision the request settles, such as a spec or a ticket's chosen design, stands; note a better candidate here. When unsure, treat it as settled.
- Once the spikes are done, come back and recommend the candidate that fits this project's size and current state. Say which recommended practice you leave out, and why.

## Spikes

- Spike every candidate before you recommend one, not only the one you favor: each assumption it rests on, unless an existing test or production code already shows it. An option you put to the user is a candidate too.
- A spike is a throwaway script that answers one question and changes nothing outside this machine. Keep it out of the project's files.
- Record the question, the command, the trimmed output, and the assumption it supports or breaks; a broken one sends you back to Approach, to change or drop that candidate. One you cannot run here is an unverified assumption.

## Questions

Ask the user about:

- a request that can be read in ways that lead to materially different work, and any part of it you could not read, such as an image;
- evidence that a settled decision cannot deliver the goal or only patches the symptom, with a design that would;
- a gap whose options give users different behavior, and that neither the evidence nor research settles;
- a decision that would leave part of the request unmet;
- a convention or a tool that everyone working on the project would have to follow;
- a step that destroys data, cannot be undone, or reaches other people or shared systems, before you take it.

Decide the rest yourself, internal design included. List as Assumed, with its reason, each decision the user might have made differently.

Each question stands on its own: what you found, the options and what each costs, and your recommendation. Ask together the questions that do not depend on each other; list one that depends on another's answer as waiting for it.

## Carry it out

- Design and write code by the applying-taste skill. A feature, or a change that needs several pull requests, continues as a craft run, one run per feature.
- When a second fix in a row fails in a new place, stop: you are fixing symptoms. Go back to Problem.
- It is done when you have seen the original problem gone where it happened, which passing tests do not show. Until you can look there, say what is left to check.
- List what else the same cause has already damaged.

## Report

The answer; then how it worked, what went wrong, and what changes, in the words of the people it serves, without code names; then the implementation; then what the user has to decide: the questions, and what you Assumed. Keep facts, each with its source, apart from what you inferred.

## Notes

When the work will outlast this conversation or continue as a craft run, keep it in one file with the headings `## Problem`, `## Approach`, `## Spikes`, `## Requirements` (what you Assumed), and `## Questions` (only open ones). In a repository, that is `.praxis/<name>/plan.md` in the main checkout, with the scripts in `spikes/` beside it. `<name>` uses only letters, digits, `.`, `_`, and `-`, and `.git/info/exclude` lists `.praxis/`. A craft run started with the same name continues from that file.
