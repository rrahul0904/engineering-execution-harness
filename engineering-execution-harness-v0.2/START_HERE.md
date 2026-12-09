# Engineering Execution Harness V0.2 — AAS pilot

This release continues V0.1. It is a local controller, not an AAS implementation patch. **Verify the existing AAS checkpoint before authorizing any more implementation.** At the inspected GitHub commit `75e4322f1d385590269d7b726476d08492da11c4`, the Studio exposes semantic node/edge metadata, provider status, explicit consent and atomic proposal approval. The external verifier uses those interfaces; it has not been run against the actual native Studio here.

## 1. Install and smoke test (Mac)

Extract this folder as `~/engineering-execution-harness-v0.2` (or edit the paths in the example manifest). Do not place the harness inside the AAS repository. Use a dedicated clean AAS checkout with the approved licensed assets and existing configured provider. No Docker. Do not discard uncommitted changes.

```bash
cd ~/engineering-execution-harness-v0.2
python3 -m unittest discover -s tests -v
npm install --save-exact @openai/codex-sdk openai
python3 -m pip install playwright
python3 -m playwright install chromium
```

With local Codex authentication and the reviewer key already configured securely, choose an available reviewer model. The following opt-in smoke test sends three synthetic requests: start, resume, and a negative independent review. It does not edit AAS.

```bash
python3 smoke_sdk.py --review-model YOUR_AVAILABLE_MODEL --execute
```

## 2. Verify the existing AAS revision

In the clean AAS checkout, reconcile `develop` with the remote without discarding user changes or local licensed assets. Run `npm ci`, `npm run assets:verify` and `npm run build`. The example verifier expects `npm run dev` serving native AAS at `http://127.0.0.1:4173` and an already authorized OpenAI provider configuration. Stop conflicting servers before launching this checkout; verify the served app corresponds to the recorded SHA. Never copy API keys into commands, the config, or this harness.

From a separate terminal, run:

```bash
cd ~/engineering-execution-harness-v0.2
python3 verify_aas_live.py \
  --workspace ~/Documents/ChatGPT/AI-Architecture-Engineering-OS \
  --evidence ~/.engineering-controller/m10-live
```

The evidence directory must not already exist; use a new directory for every run. This opens a fresh browser profile and blank synthetic project, sends the exact master-prompt regression through the real Copilot **only after you explicitly approve the provider request**, then applies proposed changes only after a second explicit approval. It checks semantic identities, roles, directed edges, deployment boundaries, unknowns, native rendering, export, editability and reload. No storage stubs, manual graph construction or simulated provider. An actual live failure produces a FAILED receipt. A generated screenshot is evidence for human visual review, not proof of professional layout. The server's identity is operator-attested, not cryptographically proven. The receipt does not establish M10 or generalization acceptance. Browser selectors are based on inspected source, not a successful live run.

## 3. Load evidence into the persistent controller

```bash
cp examples/aas-m10-verify.json aas.verify.local.json
# Review and adjust all workspace, state, receipt and script paths before first run.
python3 controller.py --config aas.verify.local.json run
python3 controller.py --config aas.verify.local.json run --execute
python3 controller.py --config aas.verify.local.json status
```

This verification-only manifest runs native CI and checks an external live receipt against the exact current HEAD. It does not use an agent, send a patch, create a commit or push. Both verification tasks must refer to the same revision. A new revision requires a fresh state directory and fresh receipts. If the receipt is absent or failed, the controller will not accept the task. After resolving a failed/blocked gate, use `retry TASK` if attempts remain, or initialize a new state for a new revision.

The older `examples/aas-pilot.json` is the original V0.1 implementation example, not a current task ledger. Do not run it unchanged: it predates the latest AAS checkpoint, and its live-verifier entry must be replaced with a trusted external receipt gate. For the next engineering iteration, author bounded implementation tasks from actual failing gates with operator-owned acceptance tests, then run the existing implementation mode. Automatic decomposition and unattended live browser consent are not implemented. `launchd` remains opt-in and unverified; never schedule interactive consent tests.

## Verified in this environment

35 controller/oracle/receipt tests passed, including the V0.1 suite, rejection of wrong graph directions, invented services, stale receipts, and verification without unnecessary changes. The live verifier is syntax-checked only. SDK calls, native AAS, installed Mac scheduler, asset access and production acceptance remain unverified. No GitHub changes or deployment performed. See `TEST_RESULTS.txt` and legacy `README.md` for controller implementation rules and limitations.
