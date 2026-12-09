# Execution queue

## Now

1. E07-001 — Establish private remote synchronization. Create the authorized private repository, push the clean reviewed local develop baseline with an ordinary push, then use the controller to add a bounded CI workflow and push the accepted increment. Acceptance: repository visibility is private, local/remote develop tips match, no force push, and remote CI passes.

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

- E04-001 failed at attempts 2/2 after reviewer rejection; no commit. Its protected tests remain in acceptance-tests/e04. A new bounded task budget requires explicit authorization; do not reset its ledger or reuse the unreviewed patch.
- E06-001 failed at attempts 2/2 because its full gate found the pending E04 acceptance test. Its protected test remains in acceptance-tests/e06; no review or commit. A new bounded task budget requires explicit authorization.
- AAS integration awaits audit/reconciliation of 17 local app/ edits against fetched origin/develop 75e4322f1d385590269d7b726476d08492da11c4. Preserve that checkout; continue independent harness work.
- Unattended execution awaits all mandatory safety/integration gates and explicit user authorization.

## Done

- Bootstrap the standalone local develop baseline with V0.2 source, original requirements, and continuity records; credentials and local artifacts are ignored.
- Three consecutive live engineering cycles with independent review, deterministic verification, Git commits, and automatic next-task selection.
- Recovery after actual controller process termination using persistent SQLite state, the same Codex session, and the isolated worktree.
