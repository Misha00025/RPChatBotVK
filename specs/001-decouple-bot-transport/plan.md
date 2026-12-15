# Implementation Plan: Transport Boundary Refactoring

**Branch**: `refactor` | **Spec**: [spec.md](spec.md)

## Architecture

```mermaid
flowchart LR
    Adapter[Platform adapter] -->|Event| Arkadia
    Arkadia --> Router --> Redirector
    Router -->|Send request| Adapter
    Redirector -->|Send or edit request| Adapter
    VkAdapter -. implementation .-> Adapter
    TuiAdapter -. implementation .-> Adapter
```

`vk.py` constructs one `VkAdapter`. `tui.py` constructs one `TuiAdapter`.
Each entry point passes its same adapter instance to the shared input loop and
delivery code. The adapter owns the platform session or local transport state;
Arkadia owns dispatch, and the router and redirector own gameplay decisions.
Do not add another composition root or a platform selector inside the core.

## Event and Delivery Contracts

| Model | Fields |
| --- | --- |
| `Event` | `type` (`MESSAGE_NEW` or `MESSAGE_EDIT`), `user_id`, `chat_id`, `message_id`, `text`, `platform`, `from_me`. |
| `MessageAddress` | Destination `chat_id` and addressed `user_id`. Shared by send and edit requests. |
| `SendRequest` | `address`, `text`, and attachments when needed. |
| `EditRequest` | `address`, the delivered copy's required `message_id`, updated `text`, and attachments when needed. |

- **Normalize at input.** `listen()` yields project events. Both private and
  group-chat messages have `chat_id`; do not use its absence to encode private
  messaging. Map VK `peer_id` to `Event.chat_id` in both cases. A reply
  copies `Event.chat_id` and `Event.user_id` into `MessageAddress` without
  a private-versus-group branch in the core. Check the actual SDK payload for each supported event
  before deciding its mapping; do not identify an author by blindly copying a
  peer ID. TUI supplies the same fields from its own session.
- **Preserve `from_me`.** Populate it from the transport observation. Both
  values enter the same dispatcher. Do not introduce an early return, an
  automatic send, or a separate dispatch route based on that flag. Existing
  handlers can still use it for their own behavior. Deliveries produced by the
  bot and observed on the input side are events in their own right; the send
  request itself is not that event.
- **Keep delivery uniform.** `send(request: SendRequest)` and
  `edit(request: EditRequest)` each take one object. Both requests use
  `MessageAddress` for private and group-chat destinations. Remove
  `Response.is_chat_response` and the mixed addressee list from the delivery
  contract rather than wrapping them in another generic type. VK request
  parameters, peer IDs as a delivery mechanism, attachment serialization, and
  local TUI delivery mechanics are adapter details. Retain the current lazy
  attachment lookup; do not fetch attachments for ordinary command replies.
- **Keep copy tracking in the redirector.** The original and each delivered
  copy are distinct messages. Retain the existing correlation behavior for
  this change, but record both destination IDs and the actual copy ID so a
  subsequent edit targets the copy. Do not infer the destination from the
  author or store the list of copies in an incoming event.

| Flow | Adapter boundary |
| --- | --- |
| New message or edit | Adapter yields `Event`; Arkadia dispatches by type. |
| Command reply | Router sends the module's result to the original `chat_id`, addressing the relevant `user_id`. |
| Forward | Redirector sends the content to each intended destination. The adapter reports outgoing events through the same input stream. |
| Edit an original | Redirector looks up each delivered copy and requests an edit using that copy's address and message ID. |

## Implementation Sequence

Start with input normalization and the reply to its source dialog. Preserve
forwarding and editing behavior during this slice without redesigning their
algorithms. Stop for agreement if an additional event field is needed.

1. Replace the old event and response contracts with the event, send and edit
   shapes above. Make the core consume them without selecting a private or
   group-chat sending method. Preserve command dispatch order and existing
   gameplay rules. Check private-only forwarding and outgoing event behavior
   explicitly; do not silently change a routing rule just because the old
   transport-shaped fields are removed.
2. Combine the VK listener and sender into `VkAdapter` and wire it in `vk.py`.
   Keep the existing VK SDK, Long Poll, credential loading, reconnect
   behavior, and application bootstrap. Normalize the SDK's private and
   group-chat data on input and resolve the delivery parameters inside the
   adapter on output.
3. Combine TUI listening and sending into `TuiAdapter` and wire it in
   `tui.py`. Keep user selection, conversation history, composer, and edit
   controls. Report outgoing messages through the TUI queue, not through a
   recursive call to Arkadia. Keep the same configured log and persistent
   stores as VK; do not restore the startup sandbox or change directories.
4. Remove the superseded sender/listener wiring and delivery fields after
   migrating both entry points. Do not change the command system, data
   formats, external data service, or documented user/administrator workflows.

## Verification

1. Compile production from the repository root with
   `.venv/bin/python -m compileall -q app config.py vk.py tui.py`.
2. Verify VK private and group-chat input mapping against the SDK and confirm
   that both destinations use the same core send contract; verify address and
   attachment translation in the adapter. Report live VK separately if it
   is not exercised.
3. In the actual TUI, run `/d20`, forward a message between two users in a
   location, and edit the original. Verify the same copy is updated and that
   an outgoing bot message reaches the normal input loop with
   `from_me = true`, without a duplicate delivery. Use the existing acceptance
   setup without a VK SDK or token.
4. Run the final production compile and `git diff --check`. No unit-test
   phase by default: this preserves gameplay behavior and changes only the
   transport contract and its adapters.
