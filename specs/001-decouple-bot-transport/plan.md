# Implementation Plan: Transport Boundary Refactoring

**Branch**: `refactor` | **Spec**: [spec.md](spec.md)

## Architecture

```mermaid
flowchart LR
    Source[EventSource] --> Arkadia --> Router --> Redirector
    Router --> Sender[MessageSender]
    Redirector --> Sender
    VkSender -. implements .-> Sender
    TuiSender -. implements .-> Sender
```

Only the VK bootstrap and adapters know the SDK. Arkadia owns sequential
dispatch, not transport selection, reconnection, or credential loading.
The acceptance TUI supplies the same dependencies to the same loop;
it does not subclass VK adapters or reproduce Arkadia's dispatch.

## Contracts and Compatibility

- **Input:** One project-owned `Event` for `MESSAGE_NEW` and `MESSAGE_EDIT`,
  carrying normalized text, message ID, the existing user or interlocutor ID,
  optional chat ID, and the outgoing flag. The source contract is
  `listen() -> Iterable[Event]`. The VK listener translates only supported SDK
  events. Preserve the SDK's outgoing flag and interlocutor semantics; do not
  infer that an outgoing message's user ID is its author.
- **Output:** A small sender protocol with the existing
  `send_response(Response)` and `edit_message(Response)` operations.
  `vk.py` constructs `VkSender` for live VK delivery; `tui.py` constructs
  `TuiSender` for delivery to the local conversation history. Each entry
  point injects its sender into `Router`, which passes that same instance
  to `Redirector`. Use the existing
  `Response` envelope for logical user or chat destinations.
  Edit targets contain both the copy's message ID and its recipient. The core
  must not construct VK request parameters or peer IDs.
- **Context:** Supply group ID and administrator IDs to the router explicitly.
  Community-administrator permission and the existing game-master registry
  remain separate. Inject attachment lookup by original message ID. The
  redirector forwards the returned payload unchanged; only the transport
  knows its representation or serializes it. Keep lookup lazy so ordinary
  replies and rejected forwards do not acquire a new VK call.

### Outgoing Message Flow

| Action | Core responsibility | Sender call |
| --- | --- | --- |
| Reply to a command | `Router` builds the reply and chooses the logical user or chat destination. | `send_response(response)` |
| Forward to a location or game masters | `Redirector` chooses recipients, adds the forwarding marker and any attachments, and remembers the original before sending. | `send_response(response)` |
| Edit forwarded copies | `Redirector` resolves the original to known copy IDs and recipients and builds the updated response. | `edit_message(response)` |

Arkadia only dispatches input events. It does not send responses a second
time, and neither core component calls the event source. The sender performs
the delivery or edit. When the transport reports an outgoing copy through
its event source, the shared loop dispatches that event so the redirector
can remember the actual copy ID. In VK this comes from Long Poll; in the TUI
it comes from the transport queue.

## Implementation Sequence

1. **Establish the core boundary.** Add the event and protocols under
   `app/core/base_interface/`. Move the routing and redirect rules out of
   `app/core/vk_used/` into `app/core/` as `Router` and `Redirector`. Convert
   their callers, including the message assembler, to the project event.
   Keep the existing prefixes, recipient selection, and copy correlation
   rules. Keep copy tracking for the lifetime of the running router so a
   Long Poll reconnect does not lose it.
2. **Make Arkadia transport-independent.** Give it the source, core router,
   command prefix, and logger at construction. `start()` consumes the source
   until exhaustion. New events run admin command handling, reply handling,
   then forwarding, in that order; edit events enter only the edit path.
   Configure the same prefix for admin commands and the assembler at composition,
   not through a process-wide prefix or a transport-specific subclass.
3. **Compose the live mode in `vk.py`.** Replace `main.py` and the transport
   selection in `app.start()` with a root `vk.py` that explicitly constructs
   the connector, source, sender, router and Arkadia. Put this wiring in
   `vk.py` itself, not behind a delegated application launcher. Keep the
   existing VK polling/retry, shutdown, and logging behavior outside the
   shared loop. Any alternate composition uses the core directly. Defer
   reading the VK section and token until live composition; using the core
   must not require either. Keep existing application settings, storage, and
   optional external-data-service startup behavior. Update the container
   command to `vk.py`. Remove the obsolete Windows executable build
   configuration, dedicated icon, and build-specific ignore entries. In
   `README.md`, update only the administrator's live startup command; do
   not document the acceptance TUI there. Delete `VkKeyboard` and
   stop reading the unused keyboard setting; an existing setting remains
   harmless.
4. **Compose the full-screen acceptance TUI in `tui.py`.** Compose Arkadia with a TUI
   source and sender, sharing a small in-memory message store, ID counter,
   and queue for outgoing events. Use the existing `/location` bot command
   to put users in a location; do not reimplement gameplay setup or rules.
   The TUI runs from the project directory and uses the same settings, log,
   and persistent stores as VK. Its message history remains in memory.
   Initialize logging explicitly; the TUI appends to the normal log
   without truncating it. It does not initialize VK or perform the VK
   startup connection check for the optional external data service.
5. **Remove the obsolete harness.** After the production compile gate,
   delete `test_main.py` and the dedicated `Taisia`, `TestListener`,
   `TestSender`, `ProxyLongpoll`, and `TEvent` files. The TUI replaces their
   manual verification role. Do not add a compatibility wrapper, a separate
   scenario-file runner, or a unit-test suite.

## TUI Contract

- Start with `python3.11 tui.py`, with no input file. Use Python's
  standard-library `curses` on the existing Linux target. Keep a user
  selector, a scrollable history for the selected user, a composer, and a
  key-help/status line on one screen. Start with two selectable users;
  switching users keeps their separate histories. Redraw on resize and
  restore the terminal on exit. Do not mix application logs into the screen.
- Use `Tab` to move focus, arrows to select a user or browse history, and
  `Enter` in the composer to send text or a bot command. `F2` on an original
  owned by the active user loads its text into the composer; submitting
  emits an edit for that message. `Esc` cancels editing and `F10` exits.
  Show user and message IDs; update an edited copy in place. Do not let the
  UI edit another user's original or a bot-generated copy.
- A send allocates and records an outgoing message, then queues its
  `MESSAGE_NEW` event with the recipient's identity, exact delivered text,
  and outgoing flag. The source drains queued events before waiting for
  another terminal action. Do not call Arkadia recursively from the sender or require
  the maintainer to simulate delivery.

## Verification

1. From the repository root, run the production compile gate with
   `python3.11 -m compileall -q app config.py vk.py tui.py`. If it fails, fix the
   production implementation and repeat before touching test-side files.
2. Start the actual TUI in a terminal or PTY with no VK SDK or token and
   network operations blocked. Select user `101` and run `/d20`; verify its reply
   goes to `101`. Put users `101` and `102` in the same location using
   `/location tavern`, switch to `101`, and send `Hello`. Note the original
   ID, switch to `102` and note the copy ID in that user's history. Switch
   back, select the original in history, and edit it to `Hello again`.
   Switch to `102` again and verify the same copy now shows the updated
   text, without a duplicate. In a disposable checkout or working directory
   prepared by the verifier, confirm normal saves are read and written in
   the working directory and the existing log is preserved.
3. Check live wiring by inspection: new/edit dispatch order, administrator
   context, private/chat address conversion, attachments, and retention of
   copy tracking after reconnect. Check that the core and alternate
   composition have no imports from the VK adapter package or SDK. Report
   any live VK behavior not exercised.
4. Run the final production compile and `git diff --check`. Record actual
   commands and results. The unit-test decision stops at question 2:
   this refactoring adds no gameplay or API-client behavior.
