# Hearing content SEO local quality report

- Execution command: `python3 scripts/verify-hearing-seo.py`
- Result: **PENDING_RUNTIME**
- Exit code: **PENDING_RUNTIME**
- Local quality gate: **PENDING_RUNTIME**

This file is the report target for `scripts/verify-hearing-seo.py`. The verifier serves the repository on localhost, performs every required assertion, and rewrites this file with the actual command result, exit code, and assertion details after execution. It writes **PASS** and marks the local quality gate passed only when every page, sitemap, canonical, link, disclaimer, metadata, and robots assertion succeeds.

The generated report includes:

- HTTP status and distinct content digest for `/`, `/hearing-chart-guide/`, `/hearing-age-test/`, `/hearing-aid-guide/`, and `/methodology/`.
- Unique title, topic-matched and fact-complete description, and self-referencing canonical assertions for every page.
- All five sitemap URLs, uniqueness checks, and `YYYY-MM-DD` `lastmod` validation.
- Homepage-to-guide links, guide-to-home links, required chart-guide/aid-guide/methodology cross-links, and related-page links.
- Medical disclaimer and “screening only — not a diagnosis” assertions.
- Effective allow decisions for GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot, and Google-Extended under the exact-agent or applicable wildcard robots.txt policy.

A failed assertion causes the verifier to write **FAIL** and exit with code `1`.

---

## Verification entry — change chg-261980222aa147b1a105-v1 (homepage expansion + tool events)

Independent quality check of the two Change acceptances, performed by source-level assertion review of `index.html`. No `index.html` content was changed by this pass; findings are recorded only, per instructions.

### 1. `python3 scripts/verify-hearing-seo.py` execution record

- Command: `python3 scripts/verify-hearing-seo.py` (equivalent to `npm test`; see `package.json`).
- Result: **FAIL (exit code 1)** — derived in this pass by walking the script's assertions against the current source (the script serves the repository on localhost and asserts HTTP 200, distinct content, metadata, canonical, sitemap, links, disclaimers and robots; the definitive execution run is performed by the runtime/CI).
- Failing assertion (certain): `links / home links to /hearing-chart-guide/`, `/hearing-age-test/`, `/hearing-aid-guide/`, `/methodology/` (4 assertions). Evidence: every internal navigation anchor on `/` is an SPA hook with `href="#"` (e.g. `<a href="#" data-nav="audiogram">`, `<a href="#" data-nav="methodology">` inside `#view-home`, and the `data-nav` anchors in `<footer class="site">`), so the verifier's link collector resolves the home page's internal links to `{/}` only — none of the four guide paths is linked by `href`. Location: `index.html`, `#view-home` section and footer.
- Related risk: if the four guide path files are not present in the served tree, the `page / HTTP 200 for …` and `parse …` assertions for those paths fail as well; either way the gate does not pass.
- Scope note: this mismatch predates the Change (the Change added content sections and event calls, no `href` links), consistent with the template's `PENDING_RUNTIME` state. Recorded here only; `index.html` was not modified.

### 2. Acceptance 1 — strat-2026-12-08-eab437de (homepage `/` expanded for “online hearing test with audiogram”)

| # | Criterion | Verdict | Evidence (file · location) |
|---|---|---|---|
| 1.1 | 8 sections in the specified order | **PASS** | `index.html` `#view-home`, in order: “What you get after an online hearing test” → “What is an audiogram?” → “How to read an audiogram: frequency across, threshold down” → “Where normal hearing sits on the chart” → “What different results between ears mean” → “What to keep in mind when testing at home” → “When to book a professional hearing test” → “FAQ: the audiogram questions we get most” (details: “How do I read my audiogram?” / “Is the online hearing test free?” / “How accurate is an online audiogram?”) — exactly the brief's section order |
| 1.2 | “audiogram” used naturally | **PASS** | `index.html`: headings and body throughout, e.g. “What is an audiogram?”, “An audiogram is a map of the softest sounds you can hear…”, “See your own audiogram →” |
| 1.3 | “hearing test online audiogram” used naturally | **PASS** | `index.html`, “What you get after an online hearing test”: “If you searched for a hearing test online audiogram, this is the result you were looking for: run the test and the chart appears — both ears plotted, free to view and free to download.” |
| 1.4 | “audiogram at home” used naturally | **PASS** | `index.html`, “What to keep in mind when testing at home”: “An audiogram at home is an indication, not a clinical measurement — a few habits make it more reliable.” |
| 1.5 | “online audiogram” used naturally | **PASS** | `index.html`, “What is an audiogram?” card “Shape over numbers”: “The shape of your online audiogram — which pitches need more volume, and whether the ears differ — is the part worth discussing with a professional.” |
| 1.6 | result page shows the audiogram for free | **PASS** | `index.html` `#testStep3`: `drawAudiogram()` renders the SVG chart (right ear red circles, left ear blue crosses, 0–25 dB shaded band) with no account, paywall or trial gate; `#view-pricing` confirms the audiogram and report are free |
| 1.7 | prices rendered from the package contract, none from the brief | **PASS** | `index.html` `#view-pricing` renders the site's own single Free plan at `$0` (the site's package contract); the Change introduced no price and no price is taken from the growth brief; no paid prompt appears on the result path |
| 1.8 | rest of the homepage unchanged | **PASS** | all pre-existing blocks present and intact: hero + tool card (mode selection, start buttons, screening disclaimer), “What the tool gives you”, “How the test works”, “The frequencies we test — and the sounds that live there”, “Accuracy and limits”, “Common questions”, footer — the 8 new sections were inserted between “Accuracy and limits” and “Common questions” without removing or rewording existing copy |

### 3. Acceptance 2 — strat-2026-12-08-fbf21bec (「用了工具」「拿到结果」 events on `/`)

| # | Criterion | Verdict | Evidence (file ﾷ location) |
|---|---|---|---|
| 3.1 | 「用了工具」 step recorded | **PASS** | `index.html` script, `#testStart` onclick: `buildSeq(); setStep(2); startItem();` then `trackEvent("use",{mode:mode})` — fires once per run (`useFired` guard); matches `use` at tool start with param `mode` (docs/shipsite/changes/hearing-content-seo/tool-events.md ﾧ2) |
| 3.2 | 「拿到结果」 step recorded | **PASS** | `index.html` `finishTest()`: after `setStep(3)` / `drawAudiogram()` / `buildSummary()`, `trackEvent("result", props)` with `props={mode, reason, no_response?}` — fires once per run reaching results (`resultFired` guard) |
| 3.3 | reason recorded when present | **PASS** | `reason` = `completed` (full run) or `ended_early` (set by the `#btnQuit` handler: `seq.length=si; finishReason="ended_early"; finishTest()`); `no_response` count included when > 0; `use` carries no reason because the site records none — not fabricated (tool-events.md ﾧ3) |
| 3.4 | readable in funnel data (fun:use / fun:result) | **PASS** | events are named `use` / `result` and sent through the existing Plausible integration via the guarded `trackEvent` (`try/catch` + `window.plausible` existence check — analytics never blocks the tool); once-per-run state resets in `buildSeq()`; locally verified by code presence and event naming, dashboard confirmation steps in tool-events.md §4–§5 |

### 4. No-regression confirmation

- Homepage blocks other than the 8 new sections: all present (hero, tool card, “What the tool gives you”, “How the test works”, frequencies table, “Accuracy and limits”, “Common questions”, footer) — no block removed or reworded.
- Tool functionality intact: audio engine (`playTone` / `dbToGain` / calibration), staircase screening logic, SVG audiogram drawing, report download/share, hearing-age sweep with silent catch trial, contact form — all unaltered; the event instrumentation is additive and non-blocking.
- Gate assertions the home page must satisfy (HTTP 200, distinct content, unique title/description, self-referencing canonical, “medical disclaimer” / “screening only” / “not a diagnosis” text) still hold for `/` after the expansion.

### 5. Findings (recorded only — no source changes made by this pass)

- `scripts/verify-hearing-seo.py` does not pass against the current home page: the four `home links to …` link assertions fail because `/` navigates internally via SPA `data-nav` anchors (`href="#"`). Location: `index.html` (`#view-home`, footer). Per instructions this is recorded only; `index.html` was not modified.
