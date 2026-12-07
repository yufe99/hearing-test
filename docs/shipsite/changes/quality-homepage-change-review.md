# Quality review: homepage metadata and funnel instrumentation

**Review target:** `index.html` at base commit `cbbcf8396aac63d37ef78a927480c5c02712941a`  
**Review scope:** `strat-2026-12-07-fb181e70` and `strat-2026-12-07-fbf21bec`

## Review result

**Pass — no source-level acceptance findings.** The metadata is exact, the two funnel events use the site's Plausible convention, their guards provide one event per test journey/result transition, and the instrumentation does not alter the hearing-test control flow.

## Metadata verification

- **Title — exact match:** `Online Hearing Test — Free Pure-Tone Screening in 3 Minutes`
- **Meta description — exact match:** `Take a free online hearing test in about 3 minutes. Pure-tone screening for each ear, an audiogram for both ears and a hearing-age check. Runs in your browser, `
  - The required trailing space after the final comma is present in the HTML attribute.
- The canonical URL remains `https://hearingtest.biz/`, and the Plausible script remains configured for `data-domain="hearingtest.biz"`.

## Funnel instrumentation verification

The existing analytics convention is `window.plausible(name, { props: props })`, wrapped by `trackEvent(name, props)`. The implementation follows that convention.

### Start transition

- Event name: `hearing_test_start`
- Required properties: `tool="hearing_test"`, `stage="start"`, and `mode` (`"quick"` or `"full"`).
- `homeStart` and `heroStart` call `trackTestStart()` when the user enters the test from the homepage; `testStart` also calls it when a test is started directly.
- `startEventSent` prevents duplicate start events during the same journey. A retake resets the guard so the next test journey has its own start event.

### Result transition

- Event name: `hearing_test_result`
- Required properties: `tool="hearing_test"`, `stage="result"`, `mode`, `result="available"`, and `result_status` (`"completed"` or `"early_end"`).
- `finishTest()` requests the event when the results view is produced.
- `resultEventSent` prevents duplicate result events for one run. It is reset when a new test starts and when the user selects a retake.
- Ending before enough tones have been collected does not emit a result event because no result is produced; an early end that does produce results is reported with `result_status="early_end"`.

## Hearing-test flow preservation

- The analytics calls are additive and do not replace, return from, or otherwise alter the existing route, calibration, tone-playback, threshold-search, result-rendering, download, share, or retake handlers.
- `trackEvent()` delegates to Plausible only when the analytics function is available.
- The start event remains idempotent across the homepage CTA and the subsequent setup-stage start control, while the result event remains tied to actual result generation.

## Runtime verification contract

The repository CI and deterministic browser review must independently confirm the source-level conclusions above. The browser check should observe one `hearing_test_start` request for a test journey, one `hearing_test_result` request when results are generated, the recorded properties, and no duplicate request for the same transition. These runtime checks were not executed by the review agent and are therefore not self-reported here.
