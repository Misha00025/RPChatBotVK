# Project Instructions

Write `AGENTS.md` files and all other agent-facing materials in English.

## README Scope

Edit `README.md` only when end-user or administrator workflows change. Do not
use it for developer or tester workflows, local verification instructions, or
task-specific notes. Keep those in the relevant specification documents when
needed.

## Task Routing

Before planning or implementation, determine whether the expected behavior changes and choose the process:

| Task type | How to identify it | Process |
| --- | --- | --- |
| Bug fix | The implementation does not match the current specification or other previously agreed behavior. | Fix the implementation without changing expected behavior. No full specification cycle is needed. |
| Maintenance | The code structure, development process, deployment, or another technical aspect changes without changing expected behavior. | Handle it directly, without the full specification cycle. |
| Enhancement | An existing capability changes or expands without adding a fundamentally new capability. | Prepare and approve the specification first, then prepare and approve the plan and tasks before implementation. |
| New functionality | A fundamentally new capability is added. | Follow the same specification, plan, and task approval process as for enhancements. |

If analysis reveals that a bug fix requires changing expected behavior, reclassify it as an enhancement and follow that process.

If the evidence conflicts or does not establish expected behavior, and the distinction affects task routing or acceptance criteria, present the evidence and plausible interpretations to the user. Get agreement on the expected behavior before finalizing the classification or proceeding to planning or implementation. Do not treat current behavior alone as evidence that it was agreed upon.

## Specification Artifacts

For each task that follows the specification workflow, write only three documents: `spec.md`, `plan.md`, and `tasks.md`. Keep requirements and acceptance criteria in `spec.md`; put any necessary research, data model, contracts, and verification instructions in `plan.md`; track implementation and verification steps in `tasks.md`. Do not create separate checklist, research, data model, contract, or quickstart files. This limit does not change the approval sequence.
