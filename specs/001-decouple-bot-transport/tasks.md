# Tasks: Transport Boundary Refactoring

**Inputs**: [specification](spec.md) and [implementation plan](plan.md)

- [ ] T001 Define the event, source, and sender contracts. Move routing and
  redirect rules into the core and make Arkadia consume an injected source
  through the common loop. Preserve existing command and forwarding semantics.
- [ ] T002 Compose the live runtime in `vk.py`, remove `main.py` and the VK
  keyboard, and update the container, executable packaging, and documented
  administrator start command. Keep live polling, retries, and attachment handling.
- [ ] T003 Compose and implement the acceptance TUI in `tui.py`, with user
  switching, conversation history, a composer, and editing. Feed outgoing
  copy events through the transport queue.
- [ ] T004 Pass the Python 3.11 production compilation gate before modifying
  any test-side files.
- [ ] T005 Remove `test_main.py` and the dedicated legacy harness files:
  `Taisia`, `TestListener`, `TestSender`, `ProxyLongpoll`, and `TEvent`.
- [ ] T006 Run both acceptance journeys through the real TUI in an isolated
  environment. Inspect live wiring for compatibility and check the new
  deployment entry point.
- [ ] T007 Run the final production compile and diff check; record actual
  results and any live VK behavior not exercised.
