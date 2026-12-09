# Execution queue

## Now

1. Bootstrap the standalone harness repository. Acceptance: clean local develop baseline contains V0.2 source, original requirements, and continuity records; credentials, local runtime state, the live test target, and source ZIPs are ignored and untracked.
2. E04-001 — Requirement ingestion and task-graph validation, executed by the controller. Add protected acceptance tests first. Implement an importer that preserves requirement coverage, requires objective/scope/acceptance/gates, resolves dependencies, detects cycles and missing criteria, and creates persistent tasks. Acceptance: protected tests and all existing tests pass; live independent review passes; controller commits and selects the next task.

## Next

3. E05/E06 — Harden persistent scheduling and evidence gates through controller tasks. Verify atomic claims, concurrent-controller exclusion, restart recovery, pause/resume, cancellation, retry/runtime/resource limits, revision-bound receipts, and rejection of missing/stale/fabricated evidence. Add protected tests first. Acceptance: deterministic evidence and reviewed commits; no secrets in agent/gate environments or ledger.
4. E07 — Private GitHub synchronization. Create/reuse the explicitly requested private engineering-execution-harness repository; inspect branch protection and remote state, then push reviewed develop commits with ordinary non-force push. Acceptance: private visibility and matching remote/local reviewed tip.
5. E09 — AAS native integration. Reconcile the fetched checkpoint in an isolated AAS worktree after auditing the dirty checkout. Verify assets, setup, build, CI, live app and consent interfaces without changing the user's current checkout.
6. E10/E11 — AAS M10 acceptance and controller pilot. Use the original regression prompt and trusted external verifier. Stop at required provider or proposal approval and obtain explicit consent. If acceptance fails, enqueue fixes for controller implementation, verification, commit, and continuation.

## Later

7. E08 — Dashboard backed by live SQLite state with functional controls; expand after core scheduling/evidence and AAS pilot.
8. E12 — Implement and inspect a disabled launchd template only after safety gates. Do not load or enable it without explicit user authorization.
9. E13 — Separate generic infrastructure from project adapters after AAS; FlowDesk follows the verified AAS pilot.

## Blocked

- AAS integration awaits audit/reconciliation of 17 local app/ edits against fetched origin/develop 75e4322f1d385590269d7b726476d08492da11c4. Preserve that checkout; continue independent harness work.
- Unattended execution awaits all mandatory safety/integration gates and explicit user authorization.

## Done

- Three consecutive live engineering cycles with independent review, deterministic verification, Git commits, and automatic next-task selection.
- Recovery after actual controller process termination using persistent SQLite state, the same Codex session, and the isolated worktree.
