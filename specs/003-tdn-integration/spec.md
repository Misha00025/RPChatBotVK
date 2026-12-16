# Specification: TDN Integration

- **Status**: Revised; user acceptance pending
- **Classification**: Enhancement; replacement of the existing TDN integration

## Goal

Replace the old TheDungeonNotebook (TDN) integration rather than
maintaining compatibility with its endpoints and commands. The first
iteration uses TDN to read character statistics for dice rolls. Writing
to TDN is outside this iteration's scope, not a permanent constraint on
the integration.

## Requirements

- A deployment may run without TDN. When enabled, it uses one explicitly
  configured campaign and an HTTPS Gateway with certificate verification.
  The operator supplies a campaign-scoped personal access token with
  `characters.read` separately from the JSON configuration. The bot does
  not log the token or request authorization header.
- A separate character JSON file, not the main bot configuration, is the
  only source of character bindings. The top-level keys are platform IDs;
  each platform maps its user IDs to TDN character UUIDs. The bot uses
  the platform and user ID from the same incoming event. Identical user
  IDs on different platforms are independent; multiple accounts may
  explicitly be assigned the same character. A missing entry does not
  fall back to another platform. Changes apply on restart. When TDN is
  enabled, startup creates a missing file as an empty mapping (`{}`) and
  preserves existing files. The bot offers no chat command to change
  bindings and does not consult VK administrator status for them.
- Report a nonempty flat character JSON map as an invalid format when
  TDN is enabled. The operator groups the entries by platform.
- Existing numeric character assignments are not used or automatically
  converted. The operator enters the new UUIDs. The upgrade does not
  delete existing persisted data or change unrelated bot state.
- The bot does not expose TDN character assignment, inventory, wallet,
  or notes commands. It does not write to TDN. Other bot commands and
  permissions are unchanged.
- Keep the dice formula syntax `:key:` and `:!key:`. Resolve the key
  against the bound character's computed sheet. Accept numeric effective
  base values and successfully computed numeric virtual-field values.
  Keep the existing modifier formula for `:!key:`. Treat ambiguous keys
  as unavailable rather than selecting a field.
- Ordinary dice rolls do not call TDN. TDN availability is not a startup
  requirement for the bot. Invalid local settings are reported at startup.
  If a formula requests a character value but TDN is disabled, the user
  has no binding, the field cannot be resolved, or TDN cannot supply the
  sheet, substitute zero for the whole reference and perform the roll as
  usual. Apply the modifier only to successfully read values: an
  unavailable `:!key:` contributes `0`, and a successfully read field
  whose value is `0` contributes `-5` with `:!key:`. Log the reason without
  credentials or response payloads. The chat response uses the normal
  roll format without a diagnostic. A genuine numeric zero does not
  count as a failure.

## Acceptance Criteria

1. With TDN disabled or unreachable, the bot can start and process
   ordinary dice rolls without contacting TDN for those rolls.
2. With TDN enabled and no character file, startup creates the empty
   mapping. With a valid campaign and PAT, and the same user ID bound to
   two characters on `vk` and `tui`, a roll reads the computed value from
   the character for its event's platform. After a binding change and
   restart, the roll uses the newly configured character. A platform
   without a binding makes no TDN request for that roll.
3. Missing bindings, failed reads, and unavailable or ambiguous values
   produce the usual roll reply with the zero fallback for either syntax.
   The reason is recorded in the bot log.
4. No chat command can change a binding or manage TDN items, money, or
   notes. No TDN write request is sent. The old SQLite assignments do not
   affect character lookup; unrelated persisted bot data remains usable.

## Out of Scope

Changes to TDN or its deployment, support for multiple campaigns per bot
deployment, live configuration reload, automatic migration of numeric
character IDs, cross-platform account linking, and changes to unrelated
modules or VK permissions.
