# Specification: Transport Boundary Refactoring

- **Branch**: `refactor`
- **Status**: Approved
- **Classification**: Maintenance

## Goal

Separate the existing bot from the VK transport so that replacing the transport
does not require changing gameplay behavior. Provide a full-screen terminal UI
for acceptance against a non-VK transport, not a new player-facing mode.

## Requirements

- Arkadia, its compositions that do not use VK, and its gameplay dependencies
  must not import or construct VK adapters, SDK types, or VK credentials.
- Arkadia must run the same event loop with any compatible event source and
  sender. New messages and edits must use project-owned event types. Only a
  transport adapter may translate between project events and provider events.
- Replace `main.py` with two composition roots. `vk.py` itself constructs
  the VK connector, event source, and sender, supplies the VK context and
  attachment lookup to the shared router, and constructs and starts Arkadia.
  `tui.py` itself wires the corresponding TUI dependencies into the same
  router and Arkadia. Neither entry point delegates composition to
  `app.start()` or initializes the other transport. Shared helpers may
  prepare configuration or logging, but must not choose or wire a transport.
- One transport-independent router and redirector must handle replies,
  forwarding, and edits. The core decides logical recipients; the transport
  decides how to deliver to them. Attachment lookup and provider-specific
  attachment conversion must stay outside the gameplay code.
- The default VK runtime must retain synchronous polling, input normalization,
  handler order, permissions, private and chat addressing, forwarding, and
  edits to previously forwarded messages. Preserve support for attachments.
- The acceptance TUI must start without a scenario file, token, or external
  server. Provide a persistent chat screen with a user selector, a scrollable
  conversation history, and a message composer. A maintainer must be able
  to switch users, send messages, and select and edit the active user's own
  messages using the keyboard. Show recipient and message IDs for verification.
  A sequence of prompts or a line-command shell does not satisfy this
  requirement. The TUI transport must
  report outgoing copies to Arkadia automatically; the maintainer must not
  enter synthetic delivery events. The TUI uses the same configured logs
  and persistent bot state as the VK runtime. Starting it must not truncate
  the log or substitute a different working directory or configuration.
- Remove the dormant keyboard and the superseded `Taisia` harness, its
  dedicated doubles, and `test_main.py`.
- Remove the legacy Windows executable build setup and its dedicated assets.
  Keep the Docker deployment.

## Acceptance Criteria

1. Start the full-screen TUI without a VK SDK, token, external service,
   or scenario file. Switch active users without restarting the shared
   Arkadia loop or creating a separate dispatch path.
2. Send `/d20` in the composer and observe the reply in the active user's
   history. Put
   two users in the same location, send a private message as one, and observe
   delivery to the other. Edit the original and observe that the same copy
   is updated in the recipient's history without changing its ID or creating
   a second copy, and without manually entering an outgoing event.
3. Review the live composition for parity with the current VK runtime,
   including outgoing-event semantics, permissions, attachment forwarding,
   and private versus chat destinations. Report separately whether live VK
   was actually exercised.
4. The VK deployment starts through `vk.py`; acceptance starts through
   `tui.py`. No deprecated launcher, `Taisia` harness, or VK keyboard remains.

## Out of Scope

A scenario-file runner, a graphical or networked client, replacement of the
VK library or protocol, asynchronous processing, and changes to the external
data service are out of scope.
