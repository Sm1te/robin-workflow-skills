# Test-Driven Development

Use TDD to specify one observable behaviour before implementing it. The loop is red → green → small cleanup; each cycle proves that the test can detect the intended change.

## Fit the method to the change

Use TDD when the desired result is clear and a focused test can run quickly: pure decisions, parsers, state transitions, protocol mappings, or a reproducible defect.

For exploratory work, external-service integration, UI discovery, infrastructure wiring, or an unstable online symptom, first establish the contract or diagnosis. Add the narrowest appropriate test afterward; mentioning an integration test alone does not select TDD.

## Run one vertical slice

1. State one expected behaviour from the request, existing contract, known-good sample, or minimized reproduction.
2. Select the closest existing test seam and framework. Follow repository conventions; use a public interface when it represents the real caller path.
3. Write the smallest test that fails for the expected missing or wrong behaviour. Run it and inspect why it is red.
4. Make the smallest production change that turns that same test green. Run the focused test, then the relevant project-required checks.
5. Clean up only duplication or names exposed by the completed slice; keep every check green.

Ask Robin only when the required behaviour or externally visible contract is genuinely ambiguous. Do not turn ordinary test placement into a blocking question.

## Keep the test honest

- Test observable behaviour, with an independently known expectation.
- Mock only a boundary that would otherwise be external, slow, nondeterministic, or unsafe; avoid mocks that merely assert internal call order.
- Keep one behaviour per test and write it in the repository's language and style.
- Do not add speculative cases or abstractions while making a slice green.

Read [tests.md](tests.md) for test-quality examples and [mocking.md](mocking.md) before introducing a fake or mock.

Report the red command, green command, covered behaviour, and any boundary the test cannot prove.
