# Tasks: Local Event Verification

**Inputs**: [specification](spec.md) and [plan](plan.md)

## Production Code

- [ ] T001 Implement the shared event and live event mapping, and route both new and edit events through `Arkadia.handle_event`. Update production consumers as one cohesive change. Preserve SDK normalization, direction semantics, filters, and dispatch order.
- [ ] T002 Remove live connector lookups from the router and redirector. Wire existing live I/O through runtime dependencies and defer VK token reads to live composition. Preserve current attachment conversion and sender operations. Depends on T001.
- [ ] T003 Add the isolated local scenario entry point using the shared handler and the [scenario contract](plan.md#event-and-scenario-contract). Depends on T002.

## Verification and Documentation

- [ ] T004 Run the production compile gate from the repository root: `python3.11 -m compileall -q app config.py main.py local_run.py`. Fix production failures and repeat the gate before acceptance.
- [ ] T005 Document the command and runnable fixture inputs for both scenarios, and run those acceptance checks with network access blocked. Check live wiring and sandbox isolation. Do not add a unit-test phase.
- [ ] T006 Run the final production compile and record what was verified, including any live check not performed.
