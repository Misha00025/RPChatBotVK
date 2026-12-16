# Plan: TDN Integration

**Status:** Updated to restore the existing roll contract; user acceptance pending

## Configuration and upgrade

- Keep the optional `api` section of `configs/config.json`. Omission or
  `null` disables TDN. An enabled section uses `protocol: "https"`, `host`,
  optional `port`, positive integer `campaign_id`, and optional `verify`
  (`true` by default, or a CA bundle path). Reject disabled verification
  and hosts containing a scheme, credentials, path, query, or fragment.
- Read the campaign-scoped PAT from `TDN_PAT` using the existing
  environment/`.env` precedence. Update `.env.example` and the Compose
  variable, reusing the existing `configs/` directory mount.
- When enabled, use `configs/characters.json`, a UTF-8 object grouped by
  platform. Platform keys are nonempty identifiers without whitespace
  and match `Event.platform` exactly. Each nested object maps canonical
  positive decimal user IDs to non-nil UUID strings. For example:

  ```json
  {
    "vk": {"101": "550e8400-e29b-41d4-a716-446655440000"},
    "tui": {"101": "6ba7b810-9dad-41d1-80b4-00c04fd430c8"}
  }
  ```

  `{}` is valid. Reject malformed files, duplicate keys at either level,
  and invalid entries with a local configuration diagnostic. For a
  nonempty flat map, name the required format in the diagnostic. The
  startup preparation step creates a missing file containing `{}` using
  exclusive creation; validate existing files without modifying them.
  When disabled, do not create or load the file.
- Use the same local validation for startup preparation and runtime
  configuration. Existing JSON is not rewritten: explain that an old
  non-null `api` must be reconfigured or set to `null`. When converting a
  legacy INI, leave the retired API settings in the source file and
  generate `api: null`. Keep legacy SQLite schema and imports intact for
  upgrade compatibility; the runtime never uses those character rows.

## Runtime

- Replace `app/tdn` with one client that takes validated settings and
  implements one request: `GET /api/campaigns/{campaignId}/characters/{characterId}/computed-sheet`.
  Send the PAT as Bearer, verify TLS, set a finite timeout, and do not
  follow redirects or perform startup probes. Surface transport, HTTP,
  and malformed-response failures as a sanitized integration error.
  Leave VK connection handling unrelated to TDN unchanged.
- Pass `Event.platform` to `User` in `MessageAssembler`. Add a
  keyword-only platform argument and getter to `User`, with `None` for
  callers without a platform. Preserve `get_user_id()` and the role flag.
  In the dice module resolve the nested binding by platform and
  `str(user.get_user_id())`; a missing platform or entry takes the zero
  fallback without a request. Fetch the configured character's sheet
  once per formula that references a field, after checking the binding. Resolve
  exact, case-sensitive keys across `baseFields` and `virtualFields`.
  Use `effectiveValue` for base fields and `value` for virtual fields
  with no diagnostic. Treat duplicate matches, missing fields, nulls,
  booleans, and non-numeric or non-finite values as unavailable. Insert parenthesized
  numeric literals, retaining signed and fractional values; apply the
  existing modifier before substitution when requested for a resolved
  field. A failed read
  makes all referenced values unavailable; an individual field failure
  affects only that field. Use zero for unavailable values and record a
  sanitized reason in the bot log. Formulas without references
  continue through the existing dice evaluator without network I/O.
- Disconnect and retire the old assignment, notes, inventory and wallet
  paths, the old TDN request helpers and the legacy runtime character
  lookup. Preserve the unrelated VK role plumbing and SQLite tables.
- Update the administrator-facing README with the PAT, campaign and
  separate character-file setup, example JSON, restart and upgrade steps,
  and the change in available commands.

## Verification

- Production compile gate, from the repository root:
  `python -m compileall -q app config.py vk.py tui.py`. Run no tests in
  this gate.
- Independent character bindings across platforms are a nonvisual
  capability that the existing computed-roll test does not cover. After
  the gate, adapt that one `unittest` to send a `tui` message through
  `MessageAssembler` with both `tui` and `vk` bindings for the same ID.
  Assert the numeric computed result and that the only read targets the
  configured campaign and the TUI character. Compile and run only that
  test.
- For the platform-binding revision, the test file compiled in the
  project virtual environment, which lacked `python-dotenv` at runtime.
  The selected test passed using the local image's dependencies with
  the current working tree mounted read-only and networking disabled.
- Final relevant build: the project's `make build` from the repository
  root. Report environment restrictions if the build cannot run. A
  deployed Gateway is not required for local verification; live
  acceptance requires an operator-configured campaign and PAT.
- Restoring the existing zero fallback adds no new functionality.
  For this correction, repeat production compilation and the final
  image build, without a separate unit-test phase.
