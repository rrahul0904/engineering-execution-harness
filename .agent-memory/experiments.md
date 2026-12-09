# Experiments and verification receipts

## 2026-12-09 — Live vertical execution loop

- Live target: local vertical-loop-project/, branch develop, baseline 9cc6153c74d3b920296fc50e82d44156df4ce5fb.
- Codex SDK and separate OpenAI reviewer were real network-backed runs; the implementation agent was not simulated.
- V001, V002, and V003 were accepted consecutively and committed as 183c79c2d11993f611591db6765ec3c23964e9b0, 868ab6552948ed88861595c535b19376843601fc, and efe220cb700a145f6d0b66519663db53e1babe69. One queue run selected the next task automatically. V004 was also accepted as da1ec6fe8a19399093e92146821eacaa2f51a74a.
- Recovery probe V005 used a fresh manifest and ledger because the prior manifest is immutable. After real Codex edits in its isolated worktree, the controller process was killed with SIGKILL. Restart recorded recovered, retained the same Codex thread/worktree, resumed, passed five deterministic gates and independent review, and committed adf3208abffb0577ce8fed157a326217d5c50acd. Final state accepted, attempts 2.
- This proves local process restart recovery, not machine reboot recovery or unattended operation.

## 2026-12-09 — Harness regression and runtime checks

- python3 -m unittest discover -s tests -v in engineering-execution-harness-v0.2/: 46 tests passed in 24.024s.
- node --check bridge.mjs, node --check agent_environment.mjs, python3 -m py_compile controller.py, pinned npm dependency inspection, and npm audit (0 vulnerabilities) passed at the same checkpoint.
- python3 controller.py check-openai returned HTTP 200. The key came from ignored, owner-only .env.local; its value was never displayed. A separate source check confirmed a nonempty assignment, no process-environment key, and a successful controller loader.
- Root .env.local and .env.local.save are ignored and mode 0600; codex_key and .loop-state runtime artifacts are ignored. None are tracked.

## 2026-12-09 — AAS checkpoint fetch

- git fetch --no-tags origin develop in AI-Architecture-Engineering-OS/app advanced origin/develop from e7f7d35 to 75e4322.
- The existing working copy was behind and dirty. No checkout, merge, reset, or AAS source edit was performed. Reconciliation remains pending and must preserve 17 local edits.

## 2026-12-09 — Controller-owned E04-001 attempt

- The controller selected E04-001 from root develop commit bdc2fb2 and ran live Codex in an isolated worktree.
- The first agent turn hit its 180-second cap after writing requirement_graph.py. The controller saved the session and worktree as retryable. The second and final configured attempt resumed the same session.
- Both protected deterministic gates exited 0. The independent reviewer rejected the patch; no commit was created. The task reached FAILED at attempts 2/2.
- The ledger retained only a generic rejection and discarded the reviewer reason. This is an E06 diagnostics gap. The failed patch remains isolated and uncommitted; do not count it as accepted or reset its budget.

## 2026-12-09 — Controller-owned E06-001 attempt

- E06-001 ran live Codex twice in its isolated worktree; both attempts resumed the same saved thread.
- The full regression gate failed because it discovered the still-pending E04 acceptance test, whose implementation remained isolated after E04-001 review rejection. Independent review did not run and no commit was created.
- A manual diagnostic rerun found one ImportError for the unaccepted requirement_graph module. It was diagnostic only.
- E04 and E06 acceptance tests now live in acceptance-tests/e04 and acceptance-tests/e06. Their assertions remain tracked and must be explicit gates in future task manifests. The canonical regression suite then passed all 46 tests in 26.277s.
- E06-001 remains FAILED at attempts 2/2. Its patch is uncommitted and isolated.

## Historical fixture evidence

Bundled TEST_RESULTS.txt records 35 V0.2 regression tests. It is historical; the later 46-test run above includes expanded controller, credential, and receipt tests. Fixture-based tests do not substitute for the live cycles above.

## 2026-12-09 — Self-host bootstrap

- Root harness repository baseline: b8c7a25 on develop, containing the preserved V0.2 source, original V1.0 requirements, and continuity ledger.
- Protected E04 graph-validation acceptance tests were committed at af008695. They define the contract before controller implementation.
- Controller runtime is an attached linked worktree outside the target repository at /Users/rahulsingh/.codex/worktrees/codex/engineering-execution-harness, branch codex/ehh-runtime. Its SDK packages were installed with npm ci from the pinned lockfile; 0 vulnerabilities were reported.
