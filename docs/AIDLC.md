# How AI-DLC was applied

This exercise used the AI-DLC `poc` scope: intent → requirements → code generation → build and test (decision P-1). This page maps each stage to its artifact and approval, lists where we deviated, and rebuilds the audit trail. Times are Pacific, 2026-12-02.

## Stages

| Stage | Artifact | Approval | Status |
|---|---|---|---|
| Intent capture | [PRD §1](PRD.md#1-intent): goals, non-goals, users | Brief from Carbon Arc; scope `poc` chosen by Jordan (P-1) | Done |
| Reverse engineering | None: new project, no existing code to scan | n/a | Skipped (correct for greenfield) |
| Requirements analysis | [PRD](PRD.md) v1 to v5: functional (§3), non-functional (§4), nice-to-have (§5), acceptance criteria (§7) | v1 and v2 approved by Jordan; v3 to v5 were Jordan's own requests during construction, each logged as a decision | Done |
| Code generation | Code in `backend/` and `frontend/`; one decision per feature in [DECISIONS](DECISIONS.md) D-1 to D-27; [ARCHITECTURE](ARCHITECTURE.md) map | Each feature started from Jordan's request or a decision card choice | Partly: no separate written code plan was approved before building |
| Build and test | Tests, CI, Docker checks (report below) | Results reported to Jordan after each feature | Done; this page is the written report |

## Where we deviated, and why

1. **The AI-DLC engine never ran.** The cloud session started outside the repository, so the project hooks that the engine requires were not loaded and it refused to start. We followed the same stages by hand (P-2). Effect: no `aidlc-state.md`, no engine audit log, no engine-enforced gates.
2. **Approvals were recorded in chat and in DECISIONS instead of the engine.** Jordan chose on decision cards in the chat; every choice is in [DECISIONS](DECISIONS.md) with options, trade-offs and who decided.
3. **Scope changed during construction (v3 to v5)** without going back through a formal requirements gate. Mitigation: each change updated the PRD (with a version note at the top of §3) and DECISIONS before or with the code, and kept every brief endpoint and `curl` call working unchanged.
4. **Skipped the full code generation plan due to the 2-hour time constraint.** The plan was captured per feature in [DECISIONS](DECISIONS.md) instead, with the PRD's build plan (§10) for sequencing; [ARCHITECTURE](ARCHITECTURE.md) maps the result. On a real project the code plan would be written and approved before construction.
5. **Late requests were time-boxed against a 12:30 feature freeze.** Richer recurrence was deferred to a next step by Jordan (D-25) rather than rushed.

How to do it properly next time: start Claude Code inside the repository so the hooks load, then run `/aidlc` with the `poc` scope; the engine then records state, gates and the audit log itself.

## Audit trail (reconstructed from DECISIONS and commits)

| Time (PT) | Event | Record |
|---|---|---|
| 08:06 | AI-DLC shell added to the repo; default scope set to `poc` | commit 99918e8, PR #1 |
| 11:03 | Exercise starts; brief received | |
| ~11:05 | Scope `poc` confirmed by Jordan | P-1 |
| ~11:06 | Engine refuses to start (hooks not loaded); stages followed by hand | P-2 |
| 11:08 | PRD v1 and decisions log written (intent + requirements) | 3b89263 |
| 11:09 | API built with validation, JSON errors and tests | 2424619 |
| 11:12 | React UI, Dockerfiles, compose, README | 5ee4b64 |
| 11:19 | PRD v2 from Jordan's review (due date, priority, description, archive, snooze, stats) | ccdec01, D-14 to D-19 |
| 11:21 | Jordan approves PRD v1 recommendations and v2 decisions | b0f5e6f |
| 11:20 to 11:23 | API v2 and UI v2 incl. Eisenhower matrix | 6c5c741, f90c103 |
| 11:25 | Recurring tasks | 404da91, D-20 |
| 11:27 to 11:29 | Frontend tests, CI, SQLite store (Jordan: "Tests + CI, then SQLite") | fd1f836, d1a19eb, D-21, D-22 |
| 11:35 | PRD v3: priority simplified to an important flag (Jordan's card choice) | 6278df6, D-23 |
| 11:40 | PRD v4: custom fields (Jordan's request) | 471b7ad, D-24 |
| 11:44 | Richer recurrence requested, then deferred by Jordan | fd08c29, D-25 |
| 11:48 | PRD v5: pagination, date range for lists and stats (Jordan's card choice) | a6ebdcb, D-26 |
| 11:50 | Sort and filter by custom field values | 949dc1a, D-27 |
| 11:52 | This page; CI smoke-test retry fix | 072eabb |
| 11:56 | Architecture map; code-plan deviation noted (Jordan) | 7ecb385 |
| 11:59 | Date range moved to the page header (Jordan) | c3822d8 |
| 12:08 | Snooze keeps recurring series on schedule (Jordan) | 5607ca2, D-28 |
| 12:12 | Search over titles and custom values; search operators deferred (Jordan) | d521585, D-29 |
| 12:15 | Code frozen early by Jordan; docs finalised | 71b680c |
| 12:17 | One CSS fix (list and matrix same width); mobile/PWA next step (Jordan) | 840f055, D-30 |
| 12:20 | Final verification: clean builds, tests, CI, 33-check click-through on cloud and laptop; phone-width table fix (Jordan) | this commit |

## Build and test report (final verification, 12:10 PT)

Code frozen; this pass made one fix (below), chosen by Jordan.

| Check | Where | Result |
|---|---|---|
| Clean build: `docker compose build --no-cache` + `up` | Cloud and Jordan's laptop | Pass: both containers healthy, UI returns 200 |
| Brief's `curl` calls (POST, GET, PUT complete, GET stats, DELETE, DELETE again) | Cloud and laptop | Pass: 201, 200, 200, 200, 204, 404 |
| Error cases: blank title, invalid JSON, unknown id, non-numeric id | Cloud (laptop: blank title) | Pass: 400, 400, 404, 404, all JSON errors |
| New params: `?q=`, stats with `date_from`/`date_to` | Cloud and laptop | Pass |
| Backend: `cd backend && pytest` | Cloud | 242 passed (every API test on both stores) |
| Frontend: `cd frontend && npm test` and `npm run build` | Cloud | 28 passed; build passes |
| CI (backend, frontend, Docker smoke test) | GitHub Actions | Green on every commit since the retry fix (072eabb) |
| Browser click-through, 33 checks (Playwright against the compose stack) | Cloud | 33 of 33 pass after the fix |

Click-through covers: add (blank title blocked), add with ★, due date, repeat, Markdown and a custom field; overdue badge and stats; edit; ★ toggle; snooze of a recurring task ("snoozed from"); complete recurring (next task keeps its scheduled day); archive and restore; delete; pagination (10 per page, next, 50 per page); search by title and by custom value; Overdue filter; sort and filter by custom field; date range narrows the stats and All time restores them; matrix view at the same width as the list; no horizontal scroll at 390 px; no console errors; backend stopped → "Can't reach the API" banner with the typed text kept.

**Found and fixed (Jordan's choice):** at 390 px the importance table in the stats was 25 px too wide, so the page scrolled sideways. Fix: tighter table padding and font under 480 px. Re-run: 33 of 33.

**Not covered by automated checks:** real phones and touch (mobile/PWA is a next step, D-30); browsers other than Chromium; load beyond demo scale.

**Verdict: ready to submit.**
