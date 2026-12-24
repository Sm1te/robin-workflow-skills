# Boundary Fakes and Mocks

Prefer real domain code. Replace a collaborator when it crosses a boundary that would make the test external, slow, nondeterministic, destructive, or unavailable.

Typical boundaries:

- External APIs, queues, email, or RPC
- Time, randomness, file systems, and process state
- A database when a realistic test database is not proportionate

Keep real collaborators when their composition is the behaviour under test. A fake may be better than a mock when a small in-memory implementation makes the result clearer.

## Do not test the fake interaction

Avoid asserting internal call order or a private helper's exact arguments unless that interaction is the public contract. Assert the observable result, state transition, or outbound boundary request instead.

## Keep the dependency explicit

Pass or construct boundary clients at an existing composition point so the test can substitute them. Do not add an interface, factory, or injection layer for one speculative test; follow the repository's established test pattern.

The fake must preserve the part of the contract exercised by the test, including error or timeout behaviour when that behaviour is under test. Do not simulate unrelated production complexity.
