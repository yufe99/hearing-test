# Platform release and online verification: homepage metadata and funnel instrumentation

**Change:** `strat-2026-12-07-fb181e70` and `strat-2026-12-07-fbf21bec`  
**Release source:** pinned commit `6b6e7b611cfd21def14579bf4b2309f54021b200`  
**Live site:** https://hearingtest.biz/

## Release path

The reviewed change is included in the pinned release source above. Its release path is the repository's existing Shipsite workflow, `.github/workflows/shipsite-check.yml`:

1. ShipSite dispatches the `ShipSite Check` workflow with the `check_id` and `version_id` for the release.
2. The check job builds and validates the sealed release source. The workflow itself explicitly does not deploy or modify the repository.
3. ShipSite's deploy agent releases the version from its commit through the existing Shipsite release path; no separate page or unrelated deployment configuration was introduced.
4. The release is then verified against the live homepage at https://hearingtest.biz/.

## Required live homepage assertions

The deployed homepage at `https://hearingtest.biz/` must expose these exact values:

- **Document title:** `Online Hearing Test — Free Pure-Tone Screening in 3 Minutes`
- **Meta description:** `Take a free online hearing test in about 3 minutes. Pure-tone screening for each ear, an audiogram for both ears and a hearing-age check. Runs in your browser, `

The description's trailing space after the final comma is intentional and must be preserved.

## Required analytics verification

Browser verification must observe the following custom-event requests from real interactions with the deployed hearing-test tool. The event request must contain the event name and properties shown here.

### Start transition

- **Event name:** `hearing_test_start`
- **Properties:**
  - `tool`: `hearing_test`
  - `stage`: `start`
  - `mode`: `quick` or `full`, matching the selected test mode
- **Expected count:** one request for the test journey being verified.

### Result transition

- **Event name:** `hearing_test_result`
- **Properties:**
  - `tool`: `hearing_test`
  - `stage`: `result`
  - `mode`: `quick` or `full`, matching the completed test
  - `result`: `available`
  - `result_status`: `completed` or `early_end`
- **Expected count:** one request when the result transition is observed.

The browser check should exercise the deployed controls rather than calling the analytics function directly. It must verify that the start interaction produces the start request and that generating the result produces the result request, with the properties above and without changing the normal hearing-test flow.

## Runtime verification record

| Verification item | Evidence owner | Status |
| --- | --- | --- |
| `ShipSite Check` workflow result | Repository/runtime CI | Pending runtime execution |
| ShipSite deployment of pinned source | Shipsite deploy agent | Pending runtime execution |
| Live title and meta description | Browser verification | Pending runtime execution |
| `hearing_test_start` request and properties | Browser network inspection | Pending runtime execution |
| `hearing_test_result` request and properties | Browser network inspection | Pending runtime execution |

This document is a verification record template for the deterministic runtime. No CI, deployment, browser inspection, or analytics-request observation was performed by the source-change agent; those results must be attached by the runtime rather than inferred from the source.
