# Tests That Survive Change

## Test behaviour through a real seam

Name the behaviour a caller observes and assert a result that comes from a specification, known-good example, or existing contract.

```text
good: valid order input returns confirmed status
bad:  checkout invokes payment_client.charge exactly once
```

Characteristics:

- Tests behavior users or callers care about
- Uses the closest real interface practical for the behaviour
- Survives internal refactors
- Describes what happens, not how it is implemented
- Has one central behaviour

## Avoid implementation-coupled tests

Warning signs:

- Mocking internal collaborators
- Testing private methods
- Asserting on call counts or order
- Test breaks when refactoring without behavior change
- Test name describes implementation rather than outcome

## Use an independent expected value

A test that repeats the production algorithm in its assertion cannot expose the same mistake. Use a known literal, a worked business example, a contract fixture, or a previously verified result.

Keep setup proportional to the behaviour. If the smallest realistic test is slow or requires a live environment, use a lower-level deterministic seam for TDD and leave environment proof to integration or acceptance validation.
