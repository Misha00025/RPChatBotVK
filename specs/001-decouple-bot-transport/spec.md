# Specification: Transport Boundary Refactoring

- **Branch**: `refactor`
- **Status**: Approved for input normalization
- **Classification**: Maintenance

## Goal

Separate the existing bot from the VK transport so that replacing the transport
does not require changing gameplay behavior. Provide a full-screen terminal UI
for acceptance against a non-VK transport, not a new player-facing mode.

## Requirements

- Arkadia, its compositions that do not use VK, and its gameplay dependencies
  must not import or construct VK adapters, SDK types, or VK credentials.
- Each platform provides one adapter for listening, sending, and editing.
  Arkadia must run the same event loop regardless of adapter. Only the adapter
  translates between project models and provider data.
- An incoming `Event` carries `type` (new message or edit), `user_id`,
  `chat_id`, `message_id`, `text`, `platform`, and `from_me`. Private
  conversations and group chats use the same event shape. `from_me` means
  the platform reports the message as coming from the bot's side; it does
  not say whether a human or the bot initiated it. It is not an instruction
  to skip the event, treat it as a particular command, or send it again.
  The adapter and Arkadia dispatch these events through the same path as
  other events.
- For VK input, `chat_id` carries the dialog address (`peer_id`) for both
  private messages and group chats. The core must not reconstruct it
  from the SDK's group-chat-only `chat_id` field. A command reply reuses
  the event's `chat_id` and `user_id` in its outgoing address.
- Sending and editing are requests, not events. Both requests contain the
  same address object, which holds `chat_id` and the `user_id` being
  addressed or answered. Each adapter operation receives one request
  object, not separate ID arguments. The edit request also identifies the
  exact message to update. The adapter decides how to deliver or edit;
  the core does not select private or group-chat delivery.
- Replace `main.py` with two composition roots. `vk.py` itself constructs
  VK adapter, supplies it and the required context to the shared router,
  and constructs and starts Arkadia.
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
5. VK private messages and group-chat messages normalize to the same event
   shape. Core delivery requests use the same fields for both; there is no
   private-versus-chat delivery switch in the outgoing contract.
6. Outgoing bot messages are observed as events with `from_me = true` and
   reach normal dispatch. Verify that the flag does not by itself cause
   a drop, a duplicate send, or special command handling.

The first implementation slice normalizes incoming messages and verifies
replies to the source dialog. It must not redesign multi-recipient forwarding
or edit correlation. If preserving an existing flow requires another event
fact, stop and agree on that fact before extending `Event`.

## Out of Scope

A scenario-file runner, a graphical or networked client, replacement of the
VK library or protocol, asynchronous processing, and changes to the external
data service are out of scope.
