# Implementation Plan: JSON Configuration and SQLite State

## Deployment and Configuration

- Keep the existing deployment directories: `configs/`, `logs/`, and
  `saves/`. Use `configs/config.json` and `saves/bot.sqlite3`. Mount those
  directories in Docker Compose with explicit host and container paths.
  Do not add named or anonymous volumes.
- Ship `default_config.json` in the project root, outside the mounted
  configuration directory. The JSON uses `log_file`, `silence_prefix`,
  `vk.token_file`, and optional `api` settings (`protocol`, `host`, `port`,
  `verify`, and `service_token_file`). Keep existing defaults and effective
  behavior; do not carry forward unused listener, sender, or keyboard keys.
  Resolve token-file references under `configs/`, as today. The template
  contains filenames, not credentials.
- Keep `config.py` as the runtime settings entry point for current consumers.
  Put JSON parsing and validation in a reusable loader that the startup
  check can call without importing the bot. Report the offending setting
  without dumping configuration or credentials. Only the live VK startup
  validates the VK token file. An omitted or `null` API section disables the
  optional service; preserve its configured HTTP and TLS behavior.
- `start.sh` is a thin launcher, run from the deployment directory.
  In order it runs the Python migration-decision step, configuration
  preparation, database preparation, then `exec python vk.py`. A failed step
  stops startup. The configuration step creates default JSON only if absent
  after migration handling. Database preparation must not replace an invalid
  database with an empty one. Docker Compose passes `MIGRATE_LEGACY` from
  the deployment environment, defaulting to `true`.
- Docker and manual VK launches use the same script. The acceptance console
  continues to use the same configuration and stores without starting VK or
  requiring its token. Keep JSON and SQLite in the existing mounted paths.

## SQLite State

Use the standard-library `sqlite3` module and one schema with an explicit
version. Preserve the current module APIs where possible. Replace pickle
reads and writes in these modules with direct SQLite operations; do not
keep a second runtime copy of durable state.

| State | Representation |
| --- | --- |
| Aliases, game masters, character assignments | Separate tables keyed by the existing user identifier. Keep existing fallback behavior for absent rows. |
| Locations | A location table and membership table with one location per user. Update a move in one transaction. Keep existing empty locations and observable membership order. |
| Forwarded copies | A link per observed original/copy pair. Store original platform, dialog ID, and message ID; store the destination dialog, recipient, and copy message ID. Repeated observations of the same copy must not create duplicate links. |

Keep the existing VK observation and matching path for outgoing copies.
When it identifies a copy, commit the link. On an edit, resolve the original
against persisted links, including after restart, then use the existing
adapter edit operation. Do not persist pending matches, message text, or
console conversation history. The console keeps its existing session-local
copy tracking because its message IDs and history are session-local. Do not
add fields to `Event` or change the transport interface.

## One-Time Migration

- With the old bot stopped, start the new image with the same bind mounts.
  Its startup checks `MIGRATE_LEGACY` (`true` by default, `false` to skip;
  other values are rejected). When enabled and legacy inputs exist without
  a completed new installation, invoke the in-image migrator before creating
  default JSON or a new database. Read
  `configs/config.ini` and the existing `alias.pkl`, `locations.pkl`,
  `masters.pkl`, and `characters.pkl` saves. Decode only trusted local
  legacy files, only in the migration step.
- Validate the converted settings and records first, including both sides
  of location membership. Report corrupt or inconsistent inputs rather
  than silently treating them as empty. Do not alter the legacy files.
- Stage both converted outputs before publishing them. Import SQLite data
  in one transaction, mark it as migrated, and publish the database last.
  Refuse to overwrite existing targets, including a default JSON previously
  created by startup; the administrator can explicitly archive that file
  before migration. A failed or interrupted migration must not authorize
  startup with a partial conversion or overwrite newer SQLite data on retry.
- With `MIGRATE_LEGACY=false`, never parse legacy inputs. Seed the default
  configuration and create an empty database only when those files do not
  already exist. Record the deliberate skip when creating the database so
  a later startup with the default flag does not import old data into it.
  Reuse valid existing JSON and SQLite in either mode and never merge
  legacy data into an existing database. Keep an actionable error for
  ambiguous partial conversions rather than choosing an input silently.
- Document backup and rollback before cutover. Restore the old version and
  its original files for rollback; writes already made to SQLite will not
  be visible to the old version. Back up or restore SQLite while the bot is
  stopped; do not rebuild active state from the legacy files.

## Implementation and Verification

1. Implement JSON loading, validation and default creation. Implement the
   SQLite schema and migration guard; switch the current state modules to
   SQLite. Make the live redirector persist confirmed copy links.
2. Implement the legacy migration command and have `start.sh` run it
   conditionally before preparation. Wire Docker and the administrator
   instructions to the same startup. After the one-time decision, keep
   obsolete formats out of normal runtime.
3. Pass the Python 3.11 production compile gate before writing or changing
   any tests. Check shell syntax and Compose configuration as part of
   deployment verification.
4. Add one unit test for the new gameplay outcome: persist a confirmed
   forward, recreate the router and redirector against the same SQLite file,
   edit the original, and verify that the adapter receives the same copy ID
   and recipient. Existing acceptance runs do not cover a process restart.
   Do not add a unit-test matrix for the migration tooling.
5. Verify fresh startup and default creation, controlled failure on invalid
   configuration, default startup migration from representative legacy data,
   clean startup with `MIGRATE_LEGACY=false`, and restart continuity.
   Verify Docker container replacement with the same
   bind-mounted paths, then run the final production build and report actual
   results. Do not conflate source inspection with a Docker or live VK run.
