# Specification: JSON Configuration and SQLite State

- **Branch**: `refactor`
- **Status**: Approved for planning
- **Classification**: Deployment migration with a persistent forwarding history requirement

## Goal

Make a bot deployment reproducible from JSON configuration and a SQLite
database containing durable bot-owned state. An upgrade or restart must not
silently lose state needed to continue using the existing bot.

## Configuration and Deployment

- JSON replaces INI as the live configuration format. The administrator
  maintains a JSON configuration; the normal runtime must not require or
  silently fall back to INI after migration.
- Use `start.sh` as the bot's startup entry point. It runs the Python
  preparation steps in order and starts the bot only if they succeed.
  The container can migrate legacy inputs during startup without a checkout
  on the host. `MIGRATE_LEGACY` defaults to `true`. If set to `false`, skip
  the legacy inputs and perform a clean installation when the new files do
  not yet exist.
- Run the migration decision before seeding new files. When no migration
  applies and `config.json` is missing, create it from the shipped default.
  Never overwrite an existing JSON configuration or SQLite database,
  including when `MIGRATE_LEGACY=false`. That setting is not a reset command.
  A clean installation must not be merged with legacy data on a later startup.
- Carry forward supported settings and existing defaults. Report invalid
  JSON, missing required values, and invalid values with actionable errors
  rather than starting with unintended settings. Retired or unused settings
  do not need to be recreated.
- Keep credentials out of tracked examples and diagnostic output. Changing
  the configuration format does not require copying secret values into the
  JSON file.
- Support manual and Docker deployment. Configuration and the database must
  live outside the replaceable container filesystem and remain available
  after a restart or image replacement. In Docker Compose, use only bind
  mounts with explicit host and container paths, as in the current
  deployment. Do not use named or anonymous volumes. Document administrator
  setup, migration, backup, and recovery.

## Durable State

- SQLite replaces pickle files for bot-owned runtime state. Carry forward
  player aliases, locations and membership, registered game masters, and
  player-to-character assignments from the current saves.
- Persist the links between forwarded originals and their delivered
  copies, including the message and destination identifiers already used
  to edit them. A link learned before restart must remain usable afterward.
  An association already lost before migration cannot be reconstructed
  from pickle saves that never contained it.
- Running the bot after migration must not read or write pickle saves as
  part of normal operation. The startup migration leaves legacy source
  files intact and reports data that could not be migrated. A subsequent
  startup must not repeat a completed import, duplicate data, or overwrite
  newer state.
- Do not move data owned by the external data service into SQLite. The
  dormant in-memory character map used by the unregistered notes module is
  not a second source of character assignments to migrate. Console
  conversation history and runtime caches are not durable by default.

## Acceptance Criteria

1. A fresh deployment creates `config.json` from defaults when it is
   absent, then starts with valid JSON and creates or opens a SQLite
   database without requiring INI or pickle files. An invalid or missing
   required setting fails with a useful diagnostic without overwriting an
   existing configuration.
2. With the default setting, starting the new container with legacy files
   and no new state transfers configuration and retains aliases, locations
   and membership, game masters, and character assignments. The original
   files remain intact; a repeated startup does not import them again.
3. Forward a message, observe the delivered copy, restart the bot, then
   edit the original. The bot targets the same copy and recipient.
4. Replace a Docker container while retaining the explicitly bind-mounted
   host paths. The replacement reads the same configuration and durable
   state without named or anonymous volumes.
   Backup and restore instructions allow an administrator to recover that
   state without using the legacy formats.
5. With `MIGRATE_LEGACY=false` and only legacy files on the host, startup
   creates default JSON and empty SQLite state without reading or changing
   the legacy data. Later restarts preserve the new state.

## Out of Scope

Transport or event model changes, command redesign, data owned by the
external data service, and building a complete message archive. Exact JSON
keys, database schema, migration procedure, and deployment paths belong in
the implementation plan after specification approval.
