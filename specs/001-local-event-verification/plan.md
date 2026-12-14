# Implementation Plan: Local Event Verification

**Branch**: `refactor` | **Date**: 2026-12-14 | **Spec**: [spec.md](spec.md)

## Summary

Keep the synchronous live runtime and move VK translation and I/O to its composition boundary. Feed a project-owned event to one handler from both the VK listener and a local scenario runner. Exercise the existing routing, command modules, and persistence code against isolated fixture state.

## Technical Context

- Python 3.11 production target; keep `vk-api`, User Long Poll, `requests`, and the current data-service integration.
- Reuse `Response` and the existing pickle format. Do not migrate storage or add dependencies.
- Keep processing sequential. Do not change message correlation, prefix rules, or module registration.
- This is a development capability, not a new gameplay or API-client capability. Unit-test decision: stop at question 2; no unit tests added or run by default. The two documented scenario runs are acceptance checks, not a unit-test phase.

## Constitution Check

- No VK SDK types in the event or gameplay handlers.
- Both runtimes invoke the same handler. Local I/O and fixture storage replace production I/O at the boundary, not the gameplay logic.
- Retain permissions, event order, addressing, and copy-edit behavior. This slice does not redesign the data service or introduce feature toggles.
- Review these constraints again before accepting the implementation.

## Project Structure and Design

1. **Event and dispatch.** Put `Event` and `EventType` in `app/core/base_interface/Event.py`. In `VkListener`, filter and translate supported updates before dispatch. In `Arkadia`, add `handle_event(event, router)` and call it from both inputs. Use only `event.text`; use `chat_id is not None` in place of `from_chat`. Keep the old dispatch order and the SDK's `from_me` semantics for each event type. Update all production consumers, including the currently unregistered keyboard handler's annotation.
2. **Composition and I/O.** Keep the current router and redirector files, but remove their direct connector dependency. Inject the sender, group ID, admin IDs, and a message-ID-to-attachment callback at construction. The live composition obtains group metadata from the existing connector and retains the current `messages.getById` attachment mapping. Load the VK token only when constructing the live connector; do not instantiate keyboard or transport objects in the local path. Leave the live entry point, optional data-service startup, and polling/retry loop intact.
3. **Local runtime.** Add a root `local_run.py` using only the standard library until bootstrap completes. Resolve the scenario path first. Create a temporary working directory with a minimal `configs/config.ini` (no external service section), a `version` file, and `logs/`; leave the VK token file absent. Enter that directory before any `app` import so configuration, logging and import-time pickle loads cannot read live files. Seed fixture locations through the existing location API. Build the same handler and router with fixture context, an attachment lookup with no network fallback, and a recorder that snapshots each send and edit. Process scenario events in order. Restore the original directory before removing the temporary directory.

The boundary conversion avoids inheriting from the VK SDK. Explicit runtime
dependencies are enough for this slice; a transport framework or a storage
rewrite would add scope. Keep copy correlation driven by explicit outgoing
events rather than simulating delivery automatically.

## Event and Scenario Contract

`Event` holds a type (`MESSAGE_NEW` or `MESSAGE_EDIT`), normalized `text`,
integer `message_id`, optional integer `user_id` and `chat_id`, and boolean
`from_me`. For private outgoing events, `user_id` identifies the interlocutor,
not necessarily the author. A local private event requires a user ID.

The proposed entry point, `python3.11 local_run.py SCENARIO.json`, reads one
UTF-8 JSON object:

- `group_id`: integer; `admin_ids`: array of integer user IDs (default empty).
  Community administrators are distinct from the existing game-master registry.
- `locations`: names mapped to arrays of integer user IDs (default empty).
  Each fixture user may be assigned to at most one location.
- `attachments`: string message IDs mapped to attachment reference strings
  (default empty). Missing entries return no attachment.
- `events`: ordered objects with `type`, `text`, `message_id`, `user_id`, and
  optional `chat_id` and `from_me` (default absent and `false`). Text is already
  normalized.

Output one JSON line per send destination or edit target on stdout, with
`kind`, `recipient_id` or `chat_id`, `text`, optional `attachments`, and
`message_id` for edits. Route diagnostics to stderr. Malformed input exits
nonzero without falling back to live configuration.

## Verification Gates

1. After production changes, compile from the repository root with `python3.11 -m compileall -q app config.py main.py local_run.py`. Do not substitute a scenario run for compilation or include unrelated legacy test files.
2. Once compilation passes, run the two acceptance scenarios with network access blocked; compare recorded operations and verify that no live saves were written. Inspect live wiring for dispatch, permissions, and addressing parity. A live VK smoke run is not implied by the offline checks.
3. Repeat the production compilation as the final relevant build for this source-only change. Record the actual commands and results; do not claim a live check passed unless it ran.

### Acceptance Scenarios

- **Command reply:** For community `1` with no administrators or locations,
  submit private new message `10` from user `101` with text `/d20`. Expect one
  reply to `101` with a valid twenty-sided die result.
- **Forwarded-copy edit:** Assign users `101` and `102` to the same location.
  Submit private message `20` from `101`; then submit outgoing message `21`
  (`user_id: 102`, `from_me: true`) with the exact forwarded text. Edit
  original `20`. Expect a forward to `102`, no forward back to `101`, and an
  edit targeting copy `21` for `102` with the revised text.
- **Isolation and compatibility:** Confirm both runs work with no VK token
  file and no network and do not write to live saves. Review live event
  mapping, dispatch order, permissions, and private/chat addressing.
