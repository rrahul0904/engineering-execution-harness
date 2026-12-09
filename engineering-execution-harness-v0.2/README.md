# Engineering Execution Harness — V0.1

Local-first engineering worker for AAS and, later, FlowDesk. This is actual controller code, not an implementation of the AAS intelligence engine. It uses a trusted JSON task manifest, SQLite, the official Codex TypeScript SDK, separate OpenAI Responses API patch review, actual command exit codes, and Git checkpoints. No Docker.

## Verified here

18 integration/unit tests pass in Linux with Python 3.13 and Node 22.16. Tests use real temporary Git repositories, real subprocesses, SQLite, and a local bare Git remote; Codex and reviewer are test doubles. See `TEST_RESULTS.txt`. The JavaScript bridge passes `node --check`. The npm registry was inaccessible in this environment; live SDK and reviewer calls, macOS launchd, and the actual AAS workspace have NOT been tested. No GitHub commit, deployment, or scheduler installation was performed. Do not interpret fixture results as live agent or AAS acceptance.

## Run on your Mac

Keep this controller in a separate directory from AAS. Use Python 3.10+ and Node 22+; macOS/Linux only in this version (POSIX file locks/process groups). Use an isolated engineering checkout, not a workspace being edited concurrently by GPT, Codex or you. The AAS example assumes your clean `develop` branch and required local licensed assets. Review its source paths against your checkout: the remote root package provides the named npm scripts, but local layout may differ.

```bash
cd engineering-execution-harness
npm install --save-exact @openai/codex-sdk openai
python3 -m unittest discover -s tests -v
cp examples/aas-pilot.json aas.local.json
# Edit aas.local.json: workspace, review_model, state_dir, scopes, and approved gates.
python3 controller.py --config aas.local.json run
```

The last command is a dry run: it initializes only the controller's SQLite state and shows eligible tasks. It does not run the agent. Finish config edits BEFORE first dry run; a changed config is rejected against an existing state database so acceptance criteria cannot silently change. Use a new state directory for a new manifest revision; migration between manifests is not implemented.

For actual execution, first confirm Git branch and clean working tree, run the AAS dependency setup (`npm ci` in the target repo) and verify private assets (`npm run assets:verify`). Make sure Codex has local authentication and the reviewer process has `OPENAI_API_KEY` set securely. Select a reviewer model available in your API project. Do not put keys in the manifest, Git, command history or logs.

```bash
python3 controller.py --config aas.local.json run --execute
python3 controller.py --config aas.local.json status
python3 controller.py --config aas.local.json events
open ~/.engineering-controller/aas-pilot-v1/dashboard.html
```

`--execute` authorizes bounded workspace changes, running the operator-selected commands, Codex use, transmission of the scoped code diff/task data/receipt metadata to the configured OpenAI reviewer, and local Git commits on accepted tasks. It does NOT authorize bypassing AAS's own per-run consent. Review whether your code and project data may be sent to OpenAI. SDK/model usage may incur charges or consume plan limits. The controller does not grant Codex unrestricted shell/network access or automated approval escalation. The review bridge uses `store:false`, which is not a blanket zero-retention guarantee.

The example disables remote push. To enable after live pilot validation, set `push: true` and `remote_url` to the exact existing `origin` URL (without credentials), before initializing the manifest. The worker checks local and remote tips match before execution and uses ordinary Git push, never force push. Use a dedicated engineering branch when sharing a repository with other agents. It never merges into main or deploys.

## How continuation works

Each task requires acceptance criteria, explicit path scope and operator-owned command gates. The controller schedules only tasks whose dependencies have been accepted. It saves the SDK thread ID when `thread.started` arrives; on recoverable failures it reuses that thread, retaining only an unchanged, fingerprinted workspace. A task can span multiple controller invocations. It retries up to `max_attempts`; `max_tasks_per_run` limits attempts per invocation, and command/turn timeouts bound each subprocess. This is not a hard dollar/token cap. No new task inherits a failed dirty workspace. On an unexpected interruption, dirty workspace, conflicting change, failed preflight, or out-of-scope edit, it stops rather than deleting user work. Clean independent tasks can proceed where dependencies permit.

Acceptance requires a completed SDK turn receipt, actual scoped changes, passing configured gate commands, independent patch-review approval, and a verified Git commit tree. Optional remote push must also succeed. It is NOT a proof that the underlying tests are comprehensive. Protect test commands and trusted test files from agent edits; keep hold-out or live verifiers outside the target repo. Gates run locally with your account privileges: only use trusted repositories and test commands. The controller's lock prevents concurrent cooperating controllers, not arbitrary external edits. Secret-pattern checks are limited, not a comprehensive secret scanner. Do not use this prototype as a security sandbox for untrusted code. No raw model messages or command stdout are persisted; gate receipts contain exit code and hashes of captured output excerpts. If a gate fails, the agent is told which gate failed and can inspect it locally. For detailed failure diagnostics rerun that command locally.

`retry TASK` requeues a failed/blocked task only after you manually reconcile the worktree and only if attempts remain and no controller commit exists. The controller never automatically resets or stashes changes. If interrupted during a commit or push, inspect HEAD, remote, and ledger manually. This version requires operator reconciliation, not exactly-once crash recovery.

## AAS pilot

The manifest seeds three dependent implementation tasks. AAS-001 and AAS-002 integrate the structured semantic path and repair/validation mechanism. Native regression commands are based on the checked `develop` root `package.json`. AAS-003 is the live M10 gate: it intentionally requires a separately authored, operator-owned `~/.engineering-controller/verify-aas-live.py` Playwright verifier with a real approved live provider, semantic assertions, edit and reload tests. This verifier is NOT included because the actual native AAS browser and consent flow were unavailable. The task fails closed before any model call if that file is missing. AAS-003 must not be accepted from a demo or fixture. A task with no required code changes cannot be auto-accepted; such evidence-only acceptance requires a future explicit manual workflow.

## Scheduling (only after live verification)

```bash
python3 controller.py --config aas.local.json launchd-template /tmp/local.engineering-controller.plist
```

The command generates a plist, does not load it. It contains a 15-minute interval and bounded `run --execute` invocation, no credentials. Inspect it first. Do not enable until SDK calls, auth, scope, tests and the isolated checkout are verified. If the local launchd environment has no securely provisioned reviewer key, execution fails closed. macOS scheduling and credential provisioning are unverified. The static dashboard updates after each executed CLI run; no hosted dashboard or web server is necessary.

## Remaining work

- Install/pin SDKs and run a real authenticated Codex/reviewer smoke test.
- Validate AAS local gates and implement the external live Playwright verifier with actual selectors and approval handling.
- Add a manifest import/decomposition workflow from master requirements; V0.1 uses manually authored task manifests.
- Add safe reconciliation of interrupted commits, approved manifest revisions, richer diagnostics, budget accounting and verified macOS scheduling.
- Review source and run the live pilot before enabling unattended execution or remote push.

Official SDK reference: https://github.com/openai/codex/tree/main/sdk/typescript
