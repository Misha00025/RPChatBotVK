# RPChatBotVK Constitution

## Core Principles

### I. Gameplay Rules Are Independent of Transport

Gameplay commands, permissions, and message-routing rules must not depend on
the VK event format or SDK types. Translate transport-specific data at the
boundary so that gameplay logic can run without the VK adapter. This does not
require supporting additional messaging platforms.

### II. Gameplay Is Verifiable Offline

Every gameplay scenario must be verifiable locally without network access.
Local verification must exercise the same gameplay logic as production, with
external dependencies replaced at their boundaries. Verify observable results,
such as who receives a response, what is forwarded, or which message is edited.

### III. Preserve Agreed Behavior When Changing the Implementation

Changes to the stack or architecture must preserve agreed behavior unless a
behavior change is explicitly approved. The current implementation is evidence,
not approval, of a product rule. Preserve agreed outcomes, permissions, and
addressing, not the internal mechanisms that produce them.

### IV. Feature Areas and Commands Can Be Disabled

Organize functionality into modules with clear responsibilities and explicit
dependencies. A feature area or an individual command must be disableable
without editing source code or disrupting unrelated features. A disabled command
must not execute, even when invoked directly; disabling a feature area disables
all of its commands.

## Adoption

Apply these principles to new and changed behavior. Bring existing code into
alignment incrementally rather than redesigning untouched integrations.
The first local verification milestone covers operation without VK. It does not
include redesigning the existing external data service integration or choosing
how to substitute it; that integration still falls under the offline
verification principle.

## Governance

Use this constitution to evaluate specifications, plans, and changes. Follow
the task routing and approval rules in `AGENTS.md`. Changes to these principles
require explicit project owner approval.

**Version**: 1.0.0 | **Ratified**: 2026-12-14 | **Last Amended**: 2026-12-14
