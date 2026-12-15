# Tasks: JSON Configuration and SQLite State

**Inputs**: [specification](spec.md) and [implementation plan](plan.md)

- [x] T001 Implement the shared JSON loader, startup validation, and
  non-destructive creation from the shipped default. Switch existing
  configuration consumers without changing their effective settings.
- [x] T002 Implement the SQLite schema and preparation command with a
  migration guard. Replace pickle-backed aliases, locations, game masters,
  and character assignments with SQLite reads and writes.
- [x] T003 Persist confirmed VK forwarding-copy links and resolve them
  after restart. Keep the existing event and delivery interfaces.
- [x] T004 Implement the explicit legacy migration with prevalidation,
  transactional data import, and no overwrite of existing targets.
- [x] T005 Wire `start.sh`, Docker, and the explicit bind mounts. Document
  administrator setup, migration, backup, and rollback.
- [x] T006 Pass the Python 3.11 production compile gate and check the shell
  launcher and deployment configuration.
- [x] T007 After the production gate, add and run the selected restart
  test for editing a delivered copy.
- [x] T008 Verify fresh startup, legacy migration, and Docker replacement
  with retained data. Run the final production build and report checks.

## Verification Results

- Production compilation passed on Python 3.11.18. Shell syntax, Compose
  configuration, and the final whitespace check also passed.
- The selected restart test passed: a fresh router against the same SQLite
  database edited the previously delivered copy, using its original
  destination and message ID.
- Local acceptance verified default JSON creation, rejection of invalid JSON
  without overwriting it, migration from representative legacy data, and
  refusal to overwrite migrated outputs. Legacy inputs were unchanged.
- The Docker image built successfully. Two distinct offline containers used
  the same explicit host paths; the second read the same JSON and SQLite
  fixture. Startup was checked with a stand-in for the live bot. No live VK
  session or migration against real deployment data was performed.

## Container Startup Migration

- [x] T009 Invoke the shipped migrator from startup before seeding new
  files, defaulting `MIGRATE_LEGACY` to `true`.
- [x] T010 Implement `MIGRATE_LEGACY=false` as clean initialization without
  reading legacy data, and prevent later automatic imports into that state.
- [x] T011 Verify both choices and repeat startup in a container with
  explicit bind mounts; update the administrator instructions.

The final image build and container acceptance verified the default import,
clean initialization on `false`, and replacement startup in both modes.
An empty value was rejected before creating either output file. Legacy
sources were unchanged. Final production compilation, shell syntax, and
diff checks passed. The verifier used disposable bind mounts and did not
start live VK.
