# Tool events specification — `use` / `result`

Scope: the main pure-tone screening tool reached from `/` (home tool card → Online Test view). The hearing-age test is a separate tool and is out of scope for these two events.

## 1. What the site already records (evidence from the repository)

- Analytics stack in `index.html`:
  - Plausible: `<script defer data-domain="hearingtest.biz" src="https://plausible.shipsolo.io/js/script.js"></script>` — auto pageviews only. No custom `plausible(...)` calls exist anywhere in the current script.
  - Microsoft Clarity: loaded (`clarity` object created) but no custom events are invoked.
- The repository currently records **no** custom tool events. `use` and `result` are new definitions, aligned with the funnel names `fun:use` / `fun:result` in the growth brief. They are not existing site metrics.
- `scripts/verify-hearing-seo.py` asserts pages, sitemap, canonical, links, disclaimers and robots — it does not assert events, so defining these events does not conflict with the existing gate.
- No existing event schema exists under `docs/shipsite/changes/hearing-content-seo/**`; this document is the first event specification.

## 2. Event definitions

### `use` — 工具启动 (tool start)

- Trigger point: the screening tool actually starts, i.e. `#testStart` click → `buildSeq(); setStep(2); startItem();` in `index.html`.
  - Note: `#homeStart` and `#heroStart` only switch to the test view (`show("test"); setStep(1)`); they do not start the tool. `use` fires when the user begins the test, not when the view is shown. Tool completion is covered by the `result` event, so `use` has no separate completion trigger.
- Fires once per run, at tool start.
- Params:
  - `mode` — `quick` | `full` (the selected test mode).
- Reason field: the site does not record why a visitor starts the tool (entry source, intent, etc.). Leave `reason` empty / not recorded — do not fabricate.

### `result` — 结果可展示 (result displayable)

- Trigger point: `finishTest()` runs and the results view becomes visible — `setStep(3)`, `drawAudiogram()` and `buildSummary()` execute in `index.html`.
  - Two code paths reach `finishTest()`:
    1. Full completion: `startItem()` → `si>=seq.length` → `finishTest()`.
    2. Early end: `#btnQuit` handler → `seq.length=si; finishTest()` (only when at least 4 tones were answered; otherwise the test resets and no result is shown).
- Fires once per run that reaches results.
- Params:
  - `mode` — `quick` | `full`.
  - `reason` — `completed` | `ended_early` (see ﾧ3).
  - `no_response` — count of frequencies recorded as `null` (`results[ear][f]===null`, set by `record(null)`). Optional; omit when zero.

## 3. Reason field — legal values and sources

| Event | Field | Legal values | Source in the repository |
|---|---|---|---|
| `use` | `mode` | `quick`, `full` | `setMode()` state in `index.html`; reflected by the selected `.mode-btn` (`#homeModeQuick` / `#homeModeFull`, `#testModeQuick` / `#testModeFull`) |
| `use` | `reason` | *(not recorded)* | The site records no reason for a visitor starting the tool; leave empty |
| `result` | `reason` | `completed`, `ended_early` | `completed` = `finishTest()` reached via `startItem()` when `si>=seq.length`; `ended_early` = `finishTest()` reached via `#btnQuit` (`seq.length=si; finishTest()`) |
| `result` | `no_response` | integer ≥ 0 | `results[ear][f]===null` entries, recorded by `record(null)` in `index.html` |

Not recorded (leave empty, do not fabricate):
- Reasons for visitors who never started the tool (drop-off before `use`).
- Reasons for the hearing-age tool (separate tool, out of scope).
- Any session, identity or per-frequency threshold values beyond the `no_response` count — the site records none of these (see the privacy policy in `index.html`).

## 4. Implementation notes (for frontend)

- Fire events through the existing Plausible integration: `plausible('use', {props:{mode}})`, `plausible('result', {props:{mode, reason, no_response}})`.
- Event props must not carry personal data (no names, emails, or raw thresholds) — consistent with the site's privacy policy; only the counts and mode above are sent.
- The events are client-side and do not change the page content, the existing Plausible pageview tracking, or `scripts/verify-hearing-seo.py` assertions.

## 5. Verification — how to read `use` / `result` in funnel data

1. Implement the two `plausible(...)` calls at the trigger points above.
2. In the Plausible dashboard (host `plausible.shipsolo.io`, site `hearingtest.biz`), open **Events** and confirm `use` and `result` appear with non-zero counts after real runs.
3. Build a funnel with steps: pageview(`/`) → `use` → `result`. The funnel should show counts for the `use` and `result` steps (the `fun:use` / `fun:result` steps in the growth brief).
4. Browser check: open the test, start it, and finish it; in the browser's network tab confirm an analytics beacon fires on tool start and again on result display.
5. No repository assertion needs to change: `scripts/verify-hearing-seo.py` remains independent of these events.
