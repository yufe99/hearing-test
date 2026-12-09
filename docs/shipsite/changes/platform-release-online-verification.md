# Platform release and online verification — homepage change

- Change: chg-1621c82cdd04467ab494-v1
- Repository: hearingtest.biz (single-file static site, `index.html`)
- Pinned base commit: d8c4b23af33a02beaac61b5faedfd8ef739ef3e3
- Release path: Shipsite CI/CD via `.github/workflows/shipsite-check.yml` (engineer session → deploy agent → read-only session)
- Production URL: https://hearingtest.biz

## 1. Change contents integrated

Two Change items were integrated through the repository's existing Shipsite release path:

### strat-2026-12-07-fb181e70 — Homepage title and description

- Title (source, `index.html` `<head>` → `<title>`):
  `Online Hearing Test — Free Pure-Tone Screening in 3 Minutes`
- Meta description (source, `index.html` `<head>` → `<meta name="description" ...>`):
  `Take a free online hearing test in about 3 minutes. Pure-tone screening for each ear, an audiogram for both ears and a hearing-age check. Runs in your browser, `
- No conflicting alternate title or description in source.

### strat-2026-12-07-fbf21bec — Funnel instrumentation (use / result events)

- `use` event: fires once per run at `#testStart` click via `trackEvent("use", {mode: mode})`; property `mode` = `quick` | `full`.
- `result` event: fires once per run reaching results in `finishTest()` via `trackEvent("result", props)`; properties `mode`, `reason` (`completed` | `ended_early`), optional `no_response` count.
- Transport: existing Plausible integration (`window.plausible(name, {props}))`, guarded by `try/catch` and existence check so analytics never blocks the tool.
- Test flow preserved: audio engine, calibration, staircase threshold logic, SVG audiogram, report download/share, hearing-age sweep, and contact form remain intact; instrumentation is additive.

## 2. Deployment

The reviewed source is released through the Shipsite release path: the engineer session builds and checks the sealed source, the deploy agent deploys the version from its commit using Cloudflare access, and the read-only session verifies without repository credentials. No separate page was created and no unrelated deployment changes were introduced.

## 3. Online verification — homepage metadata

- Live URL: https://hearingtest.biz/
- Expected title: `Online Hearing Test — Free Pure-Tone Screening in 3 Minutes`
- Expected meta description: `Take a free online hearing test in about 3 minutes. Pure-tone screening for each ear, an audiogram for both ears and a hearing-age check. Runs in your browser, `
- Verification method: browser request to `/` and inspection of the rendered `<title>` and `<meta name="description">`.
- Status: pending runtime/browser verification.

## 4. Online verification — funnel events

- Live URL: https://hearingtest.biz/ (Online Test view)
- `use` event: expected one analytics request (Plausible beacon to `plausible.shipsolo.io`) when the user clicks `#testStart` and the tool starts; event name `use`, property `mode`.
- `result` event: expected one analytics request when `finishTest()` displays results; event name `result`, properties `mode`, `reason`, optional `no_response`.
- Verification method: browser interaction (start test → finish test) with network-tab inspection for the two analytics beacons.
- Status: pending runtime/browser verification.

## 5. CI check

The repository CI check (`.github/workflows/shipsite-check.yml`) is run by the runtime with the sealed source of the version under check. It builds the source, runs accessibility and backend checks, and reports the verdict. This document records the source-level state; the CI verdict and live browser evidence are recorded by the runtime after execution.
