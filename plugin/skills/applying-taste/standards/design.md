# Design

These rules hold in any language and framework.

## Structure

- Prefer the plain construct over the clever one: of two versions that do the same, choose the one the next reader follows without a comment.
- Start from the data: settle the shapes that cross the system's edge (API payloads, command arguments) and the data model first, and build the rest around them. Examples in API documentation show the values and types real data has, never null, empty strings, or placeholders.
- A stored field is nullable only when "no value" is a real state, and null then has one meaning: never let null and an empty string both mean "none". A field every record has from the start is non-null with a default. Types state the true nullability; never coerce a nullable value into a non-null one to quiet a type checker.
- In a payload, a missing key and a null value are different things. In a partial update, a missing key leaves the field unchanged and null clears it; a create or a full replacement says what a missing key means. Keep the two apart in code (for example the set of fields the caller sent) instead of defaulting a missing input to null. When reading an external system, a missing key means what its documentation says, never "none" by assumption.
- An id that can point to more than one kind of thing is stored with a field that names the kind. A boolean is only for a true on/off; two named categories are an enum.
- Store a value only when it cannot be derived on the spot from other fields, a lock, or the external system, and name who reads it; a field without a reader is not added. A multi-step process tells where it stopped from the facts each step leaves, not from a stored status or step marker.
- Express a new state as a new value of an existing field when the meaning, the type, and what it points to all match; otherwise add a field.
- Branch on a known finite set (a type, a status, a code) by naming each value, never by exclusion such as "everything that is not A".
- Make an invalid state impossible to build instead of checking for it in each caller: use a constraint, a type, or a single constructor. When data arrives incomplete, check it once where it enters, turn it into a type that is complete, and let code after that point rely on it without checking again.
- Place a rule by what it depends on:
  - who the caller is: authorization, once, at the start of each entry point (HTTP handler, job), with no second check stacked behind it; scoping each read and write to its tenant still applies;
  - a plan or a plugin: a capability check, once, in the business operation;
  - only the entity's own state, when every write path (imports, consoles, other APIs) must obey it: the entity itself, as a validation or a predicate;
  - uniqueness across rows, or a condition concurrent writes must not break: a database constraint;
  - an external clock, several entities, or the order of steps: the business operation;
  - the shape of the wire format: the entry point.
- A layer, an interface, or a generalization needs a present trigger. Extract an abstraction on the third similar occurrence, not the first, but extract a block copied verbatim at its second copy; until then keep the concrete code, and say in the PR description what would justify extracting it.
- A test double justifies an interface only when the dependency has no real stand-in in tests. A test database or an HTTP stub tool is one.
- Entry points (HTTP handlers, CLI commands, jobs, message consumers) stay thin: they read the input, call one business operation, and shape the output.
- Each business operation lives in one place. Its business rules never read transport details such as request objects, params, or headers.
- A service or use case does one job. A method with another purpose, such as a query helper, moves to its own unit, so no service or repository becomes a catch-all.
- A function lists each parameter it needs, never a whole bag (`params`, `options`) that hides what it reads.
- Domain logic fetches no data: it receives what it needs, and an entity never loads one outside its own aggregate; the caller reads each from where it belongs and combines them.
- The code that reads many records, the business operation or the repository it calls, loads their related data in bulk, since only it knows everything they will need. Code called once per record of such a read, or once per render, queries nothing itself. Where the caller cannot know in advance what will be read, because a template or a client picks the fields, it is loaded for all records of that read in one batch at first use. Memoizing within the request, never in a shared cache, is enough only when the same arguments repeat.
- The business operation owns its transaction: it decides what must succeed or fail together. The request lifecycle, middleware, and dependency wiring never decide it.
- Code reaches an external system (an HTTP API, a vendor SDK, a message broker) only through a gateway written for what its callers need, from the first call. The gateway holds how to reach that system and the translation between its concepts and the project's, for requests, responses, and errors; business rules live in its callers.
- A business rule that both a backend and a frontend need is computed once, by the backend, and returned as one field named for exactly what it checks. A value only the display needs is derived by the frontend from the raw data. The backend never returns a list of conclusions prepared for a screen.
- Delete what nothing calls, with its tests. A caller outside the repository, or an old client still running during a rolling deploy, still counts: keep the interface until its last caller is gone. A class or method that only a one-off script calls does not stay in the application: its logic goes in the script, even when scripts then repeat a little.
- A fix or a refactor keeps the behavior users can observe, and the timing of its side effects, unless that change is what was asked for.

## Naming

- One name has one meaning across the codebase.
- Verbs that mean create, read, update, or delete name only those operations.
- A name states its unit or format (`_days`, `_twd`, `ratio` for 0 to 1) and covers everything the thing does, not only its most common use.
- A literal with a meaning gets a name: an enum value, a code, or a named constant, never a bare `1`.
- A concept that belongs to an external system keeps that system's official name.
- Names, test names, and comments carry no label from a ticket or a plan (`ABC-123`, `AC 1`, `S-001`): people read the code without the ticket. Name the rule the label stands for.

## Errors

- Handle only failures known to happen: one seen in an incident or in the logs, a known bug, or behavior the vendor's documentation states. A speculative failure gets no handling: let it reach the project's error reporting, so a log or an alert shows when it happens, and note it in the PR description as "when X happens, add Y".
- These rules always hold, because their failures are known:
  - data never crosses tenants: in a multi-tenant system, every read and write is scoped to its tenant;
  - credentials never reach a log;
  - no transaction stays open across a call to an external system;
  - every request an entry point receives is checked against the business rules, each where the placement list above puts it, even a field the client already checks, and what they do not allow is rejected, including values and combinations no screen sends: any client, an agent included, can call it directly.
- No silent fallback, and no defensive patch around data an upstream caller should have provided.
- Before deleting a fallback branch, prove in production that the data or configuration it covers for no longer exists.
- Reading data from an external system maps unknown values to an explicit unknown. Writing stays strict.
- Required settings and credentials are checked when the process starts, by building the same object a request or job will use, so a misconfigured deploy fails at boot instead of in the middle of a user's action.

## Dependencies and tooling

- Use the framework's own mechanism before adding a library or a layer. Keep dependencies few and mainstream.
- A setting that is not secret lives in the code, even when it differs between environments, as long as the environments are a small fixed set: the code holds one value per environment and picks it by one environment name read at startup, which must be set and known or the process does not start. Only secrets, and values that must change without a deploy, come from the environment.
- Work with the framework, not around it: never patch its internals, or widen a type to its catch-all (such as `Any`), to make code or tests pass.
- What a standard tool can check, such as lint rules and types, is left to the tool and CI. What it cannot, such as architecture, naming, and file layout, is followed from the docs: add no custom checker or meta-test for it.
- Lint and type-check exemptions are listed file by file and only shrink: no glob or blanket exemption that makes a run look clean, and no new exemption for new code.
- Add no git hooks: lint and format run through documented commands and CI. Leave a repository's existing hooks as they are.

## Decisions

- A decision that binds later code beyond this change goes in an ADR only when the repository already keeps ADRs, in their folder and format; the code holds at most a one-line pointer to it. Otherwise the decision and its reason go in the PR description.
