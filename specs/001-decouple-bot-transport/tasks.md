# Tasks: Transport Boundary Refactoring

**Inputs**: [specification](spec.md) and [implementation plan](plan.md)

- [x] T001 Define the event, source, and sender contracts. Move routing and
  redirect rules into the core and make Arkadia consume an injected source
  through the common loop. Preserve existing command and forwarding semantics.
- [x] T002 Compose the live runtime in `vk.py`, remove `main.py` and the VK
  keyboard, and update the container and documented administrator start
  command. Keep live polling, retries, and attachment handling.
- [x] T002A Remove the legacy Windows executable build setup, dedicated icon,
  and build-specific ignore entries.
- [x] T003 Compose and implement the acceptance TUI in `tui.py`, with user
  switching, conversation history, a composer, and editing. Feed outgoing
  copy events through the transport queue.
- [x] T004 Pass the Python 3.11 production compilation gate before modifying
  any test-side files.
- [x] T005 Remove `test_main.py` and the dedicated legacy harness files:
  `Taisia`, `TestListener`, `TestSender`, `ProxyLongpoll`, and `TEvent`.
- [x] T006 Run both acceptance journeys through the real TUI in an isolated
  environment. Inspect live wiring for compatibility and check the new
  deployment entry point.
- [x] T007 Run the final production compile and diff check; record actual
   results and any live VK behavior not exercised.

## Verification Results

- Production compilation passed on Python 3.11.18 before removing the
  obsolete test harness. Final production compilation and `git diff --check`
  passed from the repository root.
- The real TUI ran in a terminal session without the VK SDK or a token.
  `/d20` replied to user 101 with a valid roll. Editing an original updated
  the same forwarded copy for user 102 without duplicating it. F10 exited
  successfully. Python socket operations were blocked for acceptance; this
  was not OS-level network isolation. No live saves were written.
- The live deployment target and transport wiring were checked by
  inspection. Live VK and a Docker image build were not exercised. No
  unit-test phase was needed for this refactoring.

## TUI Startup Correction

- [x] T008 Remove the TUI startup sandbox and use the standard configuration,
  logs, and persistent stores without changing the working directory.
- [x] T009 Compile the production entry points and verify in the real TUI
  that both acceptance scenarios still pass, standard saves are used,
  and startup preserves existing log entries.

Both production compilations and the final diff check passed. The real TUI
repeated both acceptance scenarios without the VK SDK or a token. A second
launch read the saved location from the normal store. The configured log
retained the existing entry and gained new entries. The verifier used a
disposable working directory; the application did not substitute one.

## Input Normalization

- [x] T010 Give private and group-chat input the same `Event` contract with
  a populated dialog address, platform, and `from_me`.
- [x] T011 Route replies to the event's address without a delivery mode
  branch in the core. Preserve the existing forwarding and edit behavior.
- [x] T012 Compile production, verify input mapping and replies for both
  VK conversation types, and check the existing acceptance flows.

Production compilation and the final diff check passed on Python 3.11.18.
Offline verification used real VK SDK parsing for private and group updates
and recorded replies to the originating peer in both cases. An outgoing
event with `from_me = true` also reached normal dispatch. Forwarding and
editing the same copy passed with fresh verification state; the earlier
reused fixture exposed an existing repeated-location-assignment issue that
was not changed here. No live VK calls or unit-test phase were performed.
