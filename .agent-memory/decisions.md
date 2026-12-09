# Decisions

## 2026-12-09 — Prove the execution loop before broadening scope

Keep work focused on persistent selection, live Codex execution, deterministic gates, separate OpenAI review, commits, automatic next-task selection, and process recovery until proven. Do not expand dashboard, scheduling, or multi-project features ahead of this gate. The gate is now met; use the controller for remaining milestones.

## 2026-12-09 — Preserve credentials and approvals

OPENAI_API_KEY is loaded from ignored, owner-only root .env.local after Git exclusion and permission checks. The file is mode 0600 and untracked. The Codex bridge receives an allowlisted environment without API credentials; permission escalation remains on-request and reviewer policy remains user. Never print, copy, or commit the key.

## 2026-12-09 — Manifests are immutable per ledger

The controller rejects a changed configuration against an existing SQLite state directory. Preserve each ledger and use a fresh state directory for a revised manifest. The recovery probe followed this rule.

## 2026-12-09 — AAS checkpoint and local edits

The actual AAS Git checkout is AI-Architecture-Engineering-OS/app, not its parent. origin/develop was fetched and points to requested checkpoint 75e4322f1d385590269d7b726476d08492da11c4. Local develop is e7f7d35645c10b9a44f33782f477e6587bb76715 and has user edits in 17 tracked files. Preserve that checkout. Before AAS integration, audit and reconcile those edits in an isolated worktree based on the fetched checkpoint; never reset, stash, or overwrite the user's working copy.

## 2026-12-09 — No unattended scheduling without approval

Do not load or enable launchd. The V1.0 requirements keep unattended execution disabled until safety and integration gates pass and the user explicitly authorizes activation. Preserve interactive provider approvals.
