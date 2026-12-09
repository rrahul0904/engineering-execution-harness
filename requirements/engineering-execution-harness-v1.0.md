/goal Complete, integrate, test and operationalize Engineering Execution Harness V1.0 using the existing V0.2 implementation, with Agentic Architecture Studio (AAS) as the first real-world engineering assignment. Continue until all applicable acceptance gates pass.

# 1. Project Configuration

Project: Engineering Execution Harness

Controller workspace:
`/Users/rahulsingh/Documents/ChatGPT/Engineering_Execution_Harness`

Initial implementation:
Engineering Execution Harness V0.2, extracted into the controller workspace.

AAS workspace:
`/Users/rahulsingh/Documents/ChatGPT/AI-Architecture-Engineering-OS`

AAS GitHub repository:
`https://github.com/rrahul0904/ai-architecture-engineering-os`

AAS shared engineering branch:
`develop`

Last known AAS checkpoint:
`75e4322f1d385590269d7b726476d08492da11c4`

Create or reuse a separate private GitHub repository named `engineering-execution-harness`.

The controller must remain independent of AAS and eventually support FlowDesk and other engineering projects.

Fetch and reconcile the latest AAS checkpoint before beginning integration.

# 2. Primary Objective

Build a persistent, self-working engineering execution system that eliminates the need for me to repeatedly instruct GPT or Codex to continue working.

The controller must independently:

- Understand master engineering requirements.
- Decompose requirements into executable tasks.
- Maintain a persistent dependency-aware task queue.
- Launch and resume Codex engineering sessions.
- Execute engineering work.
- Independently verify implementations.
- Recover from failures.
- Synchronize source code with GitHub.
- Maintain execution continuity.
- Automatically select the next unfinished task.
- Continue until verified acceptance criteria are satisfied or a legitimate blocker or authorized resource limit is reached.

Do not manually perform AAS development as a substitute for building the execution mechanism.

# 3. Mandatory Engineering Rules

- Preserve the existing V0.2 implementation.
- Read all existing source code, tests and installation instructions.
- Do not create another disconnected prototype.
- Use the official Codex SDK.
- Use the OpenAI API for independent engineering review.
- Use SQLite for persistent execution state.
- Use no Docker.
- Execute actual engineering work locally.
- Preserve existing AAS functionality and licensed assets.
- Never expose credentials.
- Never bypass security permissions or user consent.
- Never fabricate test results or execution evidence.
- Never silently substitute simulated agents for live agents.
- Never hardcode benchmark-specific solutions.
- Never modify acceptance criteria simply to pass tests.
- Never force-push or merge to main without authorization.
- Continue independent tasks when another task is blocked.
- Enforce configurable execution, token, cost and retry budgets.
- Maintain persistent checkpoints across execution sessions.
- Commit verified engineering increments to GitHub.

# 4. Engineering Milestones

## E01 — Local Installation and Baseline

- Inspect the extracted V0.2 implementation.
- Read README.md, START_HERE.md and existing test results.
- Verify Python, Node.js, npm, Git and Codex.
- Install dependencies in isolated environments.
- Execute all existing 35 regression tests.
- Repair installation and compatibility failures.
- Pin dependencies.
- Generate appropriate lockfiles.
- Establish a reproducible installation.
- Initialize the dedicated private GitHub repository.

## E02 — Live Codex SDK Integration

Use and improve the existing `bridge.mjs` and `smoke_sdk.py`.

Verify:

- Actual Codex authentication.
- Live engineering session creation.
- Engineering instruction submission.
- Structured execution responses.
- Persistent session identifiers.
- Existing session resumption.
- Recovery after interruption.
- Execution event capture.
- Authentication failure handling.
- Usage-limit handling.
- Provider error handling.
- Cancellation and timeouts.

Demonstrate actual code generation and execution using an isolated test repository.

Do not count simulated SDK execution as live verification.

## E03 — Independent OpenAI Reviewer

Implement and verify a separate engineering review mechanism.

The reviewer must evaluate:

- Original requirement satisfaction.
- Actual source-code changes.
- Functional test results.
- Acceptance criteria.
- Architectural correctness.
- Security violations.
- Regressions.
- Hardcoded functionality.
- Incomplete implementation.
- False completion claims.

The implementing agent must not be the sole authority deciding whether its work is complete.

Require deterministic verification alongside independent AI review.

## E04 — Automatic Task Decomposition

Implement a master engineering prompt ingestion engine.

Convert requirements into a persistent dependency-aware engineering task graph.

Every task must contain:

- Unique task ID.
- Requirement references.
- Engineering objective.
- Dependencies.
- Implementation scope.
- Acceptance criteria.
- Verification commands.
- Required deliverables.
- Priority.
- Retry budget.
- Execution status.
- Session identifier.
- Git checkpoint.
- Evidence references.

Implement requirement coverage validation, circular dependency detection and missing acceptance criteria detection.

Do not allow the decomposition engine to silently reduce the original engineering scope.

## E05 — Persistent Execution Controller

Implement or strengthen:

- SQLite-backed task persistence.
- Dependency-aware task scheduling.
- Atomic task claiming.
- Session checkpointing.
- Automatic continuation.
- Bounded retries.
- Failure classification.
- Process termination recovery.
- Duplicate execution prevention.
- Concurrent process protection.
- Blocker management.
- Resource budgets.
- Pause and resume.
- Safe shutdown.
- Emergency stop.

The controller must automatically select the next eligible task without requiring another user prompt.

## E06 — Independent Verification Gates

Implement reusable verification mechanisms for:

- Unit tests.
- Integration tests.
- Production builds.
- Browser tests.
- Playwright execution.
- Functional acceptance.
- Regression testing.
- Security checks.
- Independent AI review.
- Git revision-specific evidence.

A task may be marked COMPLETE only when all mandatory acceptance gates pass.

Reject stale receipts, fabricated evidence, skipped mandatory tests and unsupported completion claims.

Acceptance definitions and verification tools must remain protected from unauthorized modification by the implementing agent.

## E07 — GitHub Synchronization

Create or reuse the private controller repository:

`engineering-execution-harness`

Implement:

- Remote branch synchronization.
- Clean workspace verification.
- Conflict detection.
- Preservation of existing user changes.
- Safe commits.
- Controlled pushes.
- Commit-specific acceptance evidence.
- Recovery checkpoints.
- Branch protection.
- GPT–Codex engineering continuity.

Keep the controller repository separate from the AAS repository.

Use AAS `develop` as the shared AAS engineering branch.

## E08 — Functional Progress Dashboard

Complete the existing lightweight dashboard.

Display:

- Active project.
- Active engineering task.
- Agent execution status.
- Overall verified completion.
- Completed tasks.
- Partial tasks.
- Pending tasks.
- Failed tasks.
- Blocked tasks.
- Acceptance gate results.
- Current Git commit.
- Execution history.
- Retry attempts.
- Token and cost usage where available.
- Remaining requirements.
- Next eligible task.

Implement functional pause, resume, retry and stop controls.

The dashboard must read actual persistent execution state rather than simulated progress.

## E09 — Native AAS Integration

Use and improve the existing V0.2 AAS verification components:

- `aas_oracle.py`
- `verify_aas_live.py`
- `check_aas_receipt.py`
- `examples/aas-m10-verify.json`

Inspect the current AAS repository and reconcile the verifier against its latest implementation.

Verify:

- Existing local licensed assets.
- Native dependency installation.
- Production build.
- Native CI.
- Running application.
- Live OpenAI configuration.
- Existing AI Copilot.
- Existing Studio functionality.

Do not weaken licensed-asset checks.

Do not run the older V0.1 pilot configuration unchanged.

## E10 — AAS M10 Live Acceptance

Execute the original regression prompt through the actual AAS Copilot:

"Can you create a Teradata to Snowflake migration architecture diagram? Snowflake is AWS US East 1. Teradata is on-premises. SQL Server and Oracle are loading the data to Teradata now and post migration it will be Snowflake."

Independently verify:

- Actual live OpenAI invocation.
- Structured requirement extraction.
- Technology resolution.
- Canonical semantic architecture model.
- Correct component roles.
- Correct directional relationships.
- Current and target architecture states.
- Correct deployment boundaries.
- Architecture validation.
- Autonomous correction where required.
- Professional rendering.
- Editable components and relationships.
- Persistence.
- Browser reload.

Obtain explicit user approval wherever required.

Never automatically approve provider requests or architecture changes on the user's behalf.

If the benchmark fails, create engineering tasks to repair the underlying intelligence mechanisms.

Do not manually correct the generated diagram.

## E11 — Autonomous AAS Engineering Pilot

Import the existing AAS Intelligence Engine V2 master engineering requirements, M00–M15, into the controller.

Prioritize M10, the verified end-to-end vertical slice.

The controller must automatically:

1. Identify the next incomplete acceptance gate.
2. Start or resume a Codex session.
3. Execute the required engineering implementation.
4. Independently verify the results.
5. Reject failed implementations.
6. Retry within approved limits.
7. Commit verified changes.
8. Update persistent execution state.
9. Select the next eligible task.
10. Continue execution.

Demonstrate at least three consecutive engineering task cycles without requiring another manual continuation prompt.

Interrupt the controller and verify that restarting it resumes from the correct checkpoint.

Do not manually execute these tasks as a substitute for controller execution.

## E12 — macOS Continuous Execution

Implement local scheduling using macOS launchd.

Support:

- Automatic startup.
- Scheduled execution.
- Process restart recovery.
- Persistent logs.
- Configurable execution budgets.
- Graceful shutdown.
- Pause and resume.
- Manual emergency stop.
- Duplicate process prevention.

Keep unattended execution disabled until all mandatory safety and integration checks pass and I explicitly authorize activation.

Preserve interactive security approvals.

## E13 — FlowDesk and Multi-Project Readiness

Make the controller project-independent.

Separate generic execution infrastructure from:

- Project-specific requirements.
- Repository configuration.
- Acceptance criteria.
- Application-specific context.
- Verification adapters.
- Engineering dependencies.

Prepare FlowDesk integration after the AAS pilot is verified.

Do not hardcode the controller around AAS.

# 5. Definition of Done

Engineering Execution Harness V1.0 is complete only when:

- All existing regression tests pass.
- All new mandatory tests pass.
- Live Codex SDK integration works.
- Live session resumption works.
- Independent OpenAI review works.
- Automatic task decomposition works.
- Persistent task scheduling works.
- Automatic continuation works.
- Failure recovery works.
- GitHub synchronization works.
- Independent verification gates work.
- Stale and fabricated evidence is rejected.
- Dashboard controls work.
- Multiple consecutive engineering cycles execute automatically.
- Process restart preserves continuity.
- AAS native integration is verified.
- AAS M10 is exercised through the controller.
- Security and resource limits remain enforced.
- Source code is committed to the dedicated GitHub repository.

# 6. Persistent Engineering Ledger

Maintain a machine-readable execution ledger containing:

- E01–E13 milestone status.
- Original requirement coverage.
- Individual engineering tasks.
- Acceptance gates.
- Dependencies.
- Execution sessions.
- Test results.
- Git commit references.
- Evidence receipts.
- Exact blockers.
- Remaining work.
- Next executable task.

Use VERIFIED, PARTIAL, PENDING, FAILED and BLOCKED classifications.

Calculate progress using verified acceptance gates.

Never count partially implemented milestones as complete.

# 7. Execution Instructions

Begin immediately with E01.

Inspect, install, implement, execute, test, diagnose, repair, verify and commit.

Prioritize establishing a minimal working execution loop before expanding horizontally across all milestones.

Once live SDK execution, persistent scheduling and verification work together, use the controller itself to drive subsequent development.

Do not return another roadmap or stop after producing documentation.

When execution limits are reached, persist the exact continuation state and use supported continuation mechanisms. If automatic continuation is unavailable, explicitly record the blocker.

Continue all independent engineering tasks within authorized budgets.

Do not declare V1.0 complete until its applicable acceptance gates are independently verified.

The objective is to build the machine that continuously performs and verifies engineering work, rather than repeatedly performing isolated engineering tasks manually.