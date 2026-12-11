# Tests

## What to test

- Tests cover the happy path plus failures with real consequences, input an entry point must reject among them, nothing more.
- Use only scenarios that do happen: seen in the logs, reproduced, or stated in the vendor's documentation. Input an entry point must reject needs no sighting, since any client can send it. Where a real case exists, its requests and responses are copied from it, and one endpoint's real error is never reused for another.
- Assert only settled behavior. When an outcome depends on external behavior nobody has confirmed, what the code does today is not the expected behavior: leave it out of the tests and list it under Known gaps in the PR description. Removing a defense does not earn a test of what the code now does.
- Behavior behind a plan or a plugin is tested with it on and off, through the path that checks it; a test whose path never checks it neither sets nor stubs it.
- Add no test framework or test runner the repository does not have yet as part of another change: that is a change of its own, made when the user asks for it. List what stays untested under Known gaps in the PR description.

## Where

- Tests are sociable: they cover the critical path end to end through real collaborators, including the project's own database and cache. Mock only true external boundaries: third-party services, the network, and the clock.
- Test at the feature's boundary: the handler, the worker, or the public interface. Go below it only for:
  - a rule whose outcome depends on many inputs: test its values where the rule lives, through its public interface, and let the boundary keep the use case's own example;
  - what boundary tests cannot provoke in a gateway, such as a variant of the external system's response.

  Code between the boundary and a rule that only passes work along gets no tests of its own.
- Each behavior is asserted at one layer, in one example per test file, and one example checks one behavior with as many assertions as it needs. When a boundary test comes to cover a lower test's case, delete the lower test.
- When an outcome depends on several inputs, each value that changes the outcome appears in at least one example, and one example may combine values of different inputs: never one example per combination.
- Stub a third-party API at the HTTP layer, so the project's own gateway for it runs in the test.

## Names and layout

- Test names describe behavior, not implementation; the example names are the spec. A test that fails when only the implementation changes is wrong.
- Read together, a test's group and example names say the action, the condition, and the result a user or caller sees, with the reason when the result is not obvious. They use the system's own terms and the names in the test's code ("order A" for `order_a`, never "that order"), in the present tense, without "should" or "will".
- Each example shows the action it tests, in its body or in a named subject that is exactly that call; setup never performs it.
- Setup that every example shares sits at the top of the file. A nested group exists only for a condition, is named for that condition rather than its effect, and overrides only what differs. A value that one group or example uses is defined there.

## Assertions

- Every assertion can fail on its own when the behavior breaks. Delete an assertion that always passes or that another assertion implies, and an example that no longer describes current behavior.
- An example about a change asserts the value before and after it; one about no change asserts that the value stayed.
- Assert several attributes of one result in one comparison, and a collection by its exact contents, in order only when the order is part of the behavior.
- Never stub the object under test or what it produces, and never rebuild production logic in a test to compute the expected value.
- A test that asserts something did not happen proves that its capture works: run it once with the real configuration and an event injected on the path that must stay silent, and see it fail. Keep a canary test in which the same capture does see an event.
- After writing an example whose expected result is empty, or "no failures", open once what its path produced and check that the data the scenario names went through it (the selected orders are in the printed document), so it cannot pass because nothing ran.
- No fixed sleeps: wait for the condition the way the framework provides, or advance an injected clock.

## Test data

- Test data is in a state the real flow can produce and matches the scenario the names state; check that a builder's defaults fit that scenario.
- Test data states its condition through the project's test-data builders, such as factories with named variants. Values no scenario turns on live in the builder or the stub helper, and fake IDs and tokens look fake, never like a production account. What makes the scenario stays in its test, and examples refer to the attributes of the objects they build.

## When code changes

- A bug fix starts with a test that fails before the fix and passes after it.
- Before changing code that no test covers at its boundary, add tests there that pin the behavior the change must keep (characterization tests), and keep them as its tests. Pin nothing that looks wrong: list it for the user.
- When a test fails, decide from the requirements or the git history which side is out of date: the test or the code. Change an assertion only when you can say in one sentence why the new expectation is right, not only why it passes.
