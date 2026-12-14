# Feature Specification: Local Event Verification

- **Feature Branch**: `refactor`
- **Created**: 2026-12-14
- **Status**: Approved for planning
- **Input**: Make existing bot behavior verifiable locally through project-owned message events without changing the live VK integration.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Verify a Command Locally (Priority: P1)

As a maintainer, I want to supply a message event locally and inspect the bot's reply without connecting to VK.

**Why this priority**: It demonstrates that local input exercises the real command path rather than a separate implementation.

**Independent Test**: Run a local scenario with no VK token file and no network access. Supply a private message containing `/d20` from a fixture user and inspect the recorded output.

**Acceptance Scenarios**:

1. **Given** an isolated local run with a fixture user, **When** I supply that user's `/d20` message, **Then** the bot records a reply addressed to that user containing the result of a twenty-sided die roll.

### User Story 2 - Verify a Forwarded Message Edit Locally (Priority: P2)

As a maintainer, I want to replay a private message and its edit so I can verify that the bot updates the correct forwarded copy.

**Why this priority**: A command reply alone does not exercise the link between the original message and its forwarded copy.

**Independent Test**: Set up two fixture players in the same location and supply the original message, the outgoing event for its forwarded copy, and an edit to the original.

**Acceptance Scenarios**:

1. **Given** two fixture players in the same location, **When** the first player sends an ordinary private message, **Then** the run records a forwarded message to the other player and does not forward it back to the sender.
2. **Given** the run has received the outgoing event identifying that forwarded copy, **When** I supply an edit to the original message, **Then** the run records an edit targeting that copy and recipient, with the updated text.

### User Story 3 - Preserve Live Behavior (Compatibility)

As a maintainer, I want the existing VK mode to keep working after the change.

**Acceptance Scenarios**:

1. **Given** a supported new VK message, **When** it is dispatched, **Then** the bot checks administrative commands first, handles the command reply second, and routes the message third. An edit enters only the edit path.
2. **Given** the same community contacts and private or chat input as before, **When** a command produces a reply, **Then** the user has the same command privileges and the reply goes to the same private recipient or chat. An incoming message cannot grant master status through `admin on`.

### Edge Cases

- Events other than new messages and message edits do not enter the shared message handler.
- An edit to an original with no known forwarded copy does not produce an edit targeting another message.
- A local run must not fall back to VK when a scenario has no attachment data.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Live VK input and local input MUST use the same project-owned message event contract and the same handler for new messages and edits. The contract MUST preserve message identity, normalized text, the user or conversation identity needed for addressing, and outgoing-message information used by existing rules.
- **FR-002**: The local run MUST accept fixture events and show the recipients, content and edit targets of recorded outgoing operations without sending anything to VK.
- **FR-003**: The local run MUST work without a VK token file or network access for the scenarios in scope. Community context, administrator information and attachment data MUST be available from local fixtures when needed. The run MUST NOT modify live bot saves.
- **FR-004**: The live VK mode MUST retain its current connection and polling behavior and preserve existing handler order, command behavior, permissions, reply addressing, forwarding and edits to forwarded copies.
- **FR-005**: Project documentation MUST explain how to start a local run and supply a custom scenario.

### Key Entities

- **Message event**: A new message or message edit, with text, message identity, addressing and outgoing-message information.
- **Recorded operation**: A would-be send or edit, including recipient, content and, for an edit, the message being updated.
- **Local scenario**: An ordered set of message events and isolated fixture data.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With no VK token file and no network access, the `/d20` scenario records one die-roll reply to the fixture sender.
- **SC-002**: With the same restrictions, the two-player scenario records a forward to the second player and, after receiving its outgoing event, an edit to that exact copy with the updated text.
- **SC-003**: Neither local scenario writes to live bot saves. A maintainer can reproduce both from the documented instructions.
- **SC-004**: A compatibility review verifies the live input mapping, dispatch order, administrator sources, and outgoing addresses against the existing behavior.

## Assumptions

- This is maintenance: local verification is for maintainers, not a new player-facing mode. Changes to live behavior require separate approval.
- These scenarios do not require the external data service. Redesigning or substituting that service is out of scope for this change.
- Replacing or upgrading the VK client, changing the polling protocol or runtime, and introducing asynchronous processing are out of scope.

## Specification Review

The acceptance criteria cover local command replies, edits to forwarded
copies, fixture isolation, and live dispatch order, permissions, and
addressing. No open scope questions remain. Implementation and runtime
verification are still pending.
