# Tasks: TDN Integration

**Status:** Revised implementation verified locally; user acceptance pending

- [x] Implement local settings and the separate character file across
  configuration loading, startup preparation, legacy INI conversion,
  credential example, and Compose. Seed a missing enabled character file
  with `{}` without overwriting existing files. Keep SQLite data and schema intact.
- [x] Replace the legacy TDN client with the computed-sheet read and
  connect it to dice field resolution. Remove the startup probe and
  retire the old TDN command and runtime character paths.
- [x] Document administrator setup and upgrade in the README.
- [x] Pass the production compile gate before writing the selected test.
- [x] Add and run the single computed-value roll test defined in the plan.
- [x] Run the final image build and report the actual checks and results.

## Platform-scoped character bindings

- [x] Load platform-grouped bindings and resolve the character using the
  platform carried by the incoming event.
- [x] Repeat the production compile gate before editing tests.
- [x] Adapt the single computed-value roll test and run the selected check.
- [x] Run the final image build and report the results.
