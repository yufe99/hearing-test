# Site measurement installation discovery

## Scope and status

This report maps the pinned repository at commit `458f4117247a9a6a03483aff611c09e69507e7be` for the next measurement-installation plan. It is discovery only: analytics, the event route, the D1 migration, deployment, and live verification have **not** been implemented or completed by this task.

The supplied repository index contains seven files: `index.html`, `README.md`, `package.json`, `scripts/verify-hearing-seo.py`, `.github/workflows/shipsite-check.yml`, and two existing documents under `docs/shipsite/changes/hearing-content-seo/`. No application Worker source, D1 configuration, migration directory, event helper, analytics settings file, checkout route, payment webhook, or shared layout/component tree is present in the supplied snapshot.

## Current application and deployment shape

- `README.md` describes the repository as a “Single-file static tool site” and lists `index.html`, `sitemap.xml`, and `robots.txt` as the site shape. In the supplied snapshot, `index.html` is the only application HTML file exposed to this task.
- `package.json` has no runtime dependencies and no build or development server. Its only script is `test`, which runs `python3 scripts/verify-hearing-seo.py`.
- `.github/workflows/shipsite-check.yml` invokes the external Shipsite checker in CI. It does not define a Worker runtime, D1 binding, Wrangler configuration, migration command, or site deployment job. The workflow comments describe platform-managed build, check, deploy-agent, and live-verification activity outside this repository.
- `scripts/verify-hearing-seo.py` serves the repository with Python’s standard-library HTTP server and checks pages, metadata, sitemap, robots, links, disclaimers, and compatibility content. It has no event-route assertion and no `analyticsTags` assertion. A future QA/data check may add those checks, but this discovery task does not alter that script.
- The production host recorded by the Change is `hearingtest.biz`; deployment mode is unknown. No repository evidence identifies the current production server implementation. The Change’s live read reports that `POST /api/_site/events` returns 404, which is consistent with the static repository having no visible route implementation.

## Existing analytics entrypoints

`index.html` is the single current analytics entrypoint:

- Plausible is loaded in `<head>` with:

  ```html
  <script defer data-domain="hearingtest.biz" src="https://plausible.shipsolo.io/js/script.js"></script>
  ```

  This is the auto-pageview integration. There is no local configuration that reads `analyticsTags`.
- Microsoft Clarity is loaded in `<head>` with the literal project id `zlidozetij`:

  ```html
  <script type="text/javascript">(function(c,l,a,r,i,t,y){c[a]=c[a]||function(){(c[a].q=c[a].q||[]).push(arguments)};t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);})(window,document,"clarity","script","zlidozetij");</script>
  ```

  The loader creates the `clarity` function but the current script contains no `clarity("event", ...)` or `clarity("set", "funnel_step", ...)` call.
- The Cloudflare analytics id `1d17e76edd2a445b90e4d73b9d4451d7` from the Change is not represented in the supplied repository.
- The Plausible source and domain from the Change match the current inline script exactly: `https://plausible.shipsolo.io/js/script.js` and `hearingtest.biz`.

There is no `lib/site-config.json`, no `analyticsTags` read, and no other site-owned settings file. The next implementation must not wait for a platform-managed file; it must store the supplied IDs once in one small repository-owned settings file and load them from there.

## Current event helper and missing route evidence

`index.html` contains one local helper named `trackEvent(name, props)`. It only calls Plausible:

```js
function trackEvent(name, props){
  try{
    if(window.plausible){ window.plausible(name, {props: props || {}}); }
  }catch(e){ /* event loss is acceptable; the tool keeps working */ }
}
```

It does not:

- call `window.clarity?.("event", name)`;
- call `window.clarity?.("set", "funnel_step", name)`;
- push to `window.__shipsiteEvents`;
- POST to `/api/_site/events`;
- read analytics IDs from `analyticsTags`;
- send or receive a session id.

Repository-wide evidence from the supplied files:

- the string `/api/_site/events` does not occur in `index.html`, `README.md`, `package.json`, the verifier, the workflow, or the existing event documents;
- no Worker fetch handler or API router is present;
- no `wrangler.toml`, `wrangler.json`, `wrangler.jsonc`, Worker source, D1 binding, or migration directory is present;
- therefore the repository cannot itself provide a non-404 `POST /api/_site/events` route. The Change’s independent live read records that route as 404.

This is evidence that the route and persistence are missing, not evidence that they have been installed.

## Existing event moments and their exact source entrypoints

The current application has only two custom event moments. Both use the local `trackEvent` helper and only reach Plausible.

### `use` — current tool start

- Source entrypoint: the `#testStart` click handler in `index.html`.
- Exact action moment: `buildSeq(); setStep(2); startItem();` has begun, after which the handler calls `trackEvent("use", {mode: mode})` once per run because `useFired` is reset by `buildSeq()`.
- Meaning: the pure-tone screening sequence actually starts. Merely opening the test view is not this event.
- Existing properties: `{mode: "quick" | "full"}`.
- Not currently reported: the plan-compatible `task_start` event, `page_view`, `tool_job`, `task_complete`, or `export`.

The navigation buttons that only reveal the test view do not fire `use`: `#homeStart` and `#heroStart` call `show("test"); setStep(1)` and are view-navigation moments only. `#btnRetake` returns to setup and does not start a run; a later `#testStart` starts a fresh run.

### `result` — current result display

- Source entrypoint: `finishTest()` in `index.html`.
- Exact action moment: `finishTest()` calls `setStep(3)` and then reports `trackEvent("result", props)` once for the run because `resultFired` is reset by `buildSeq()`.
- Meaning: the screening result is being displayed. It is reached either after the sequence completes or when `#btnQuit` ends a run after at least four tones; the latter sets `finishReason` to `ended_early` before calling `finishTest()`.
- Existing properties: `{mode, reason: "completed" | "ended_early"}` plus optional `no_response`.
- Not currently reported: the plan-compatible `task_complete` event, `page_view`, `tool_job`, or `export`.

### Page-load / visit moment

- No explicit page-load or visit event exists in the repository.
- Plausible’s external script may perform its automatic pageview, but the repository contains no application-controlled `page_view` event and no `entrance` properties.
- The single-page hash router can switch among the home, test, age, guide, legal, and contact views without a document navigation. The current `show(id, push)` function changes view classes, scrolls to the top, and optionally pushes a hash; it contains no event call.
- The next plan must ensure `page_view` is reported through the one Shipsite event path at the page-view moment, with the required entrance properties, rather than treating every hash-view render as a page load without evidence.

### Download / export moments

- Screening report download: the `#btnDownload` click handler creates a text report Blob and clicks a download link. It calls `toast(...)` but no event helper.
- Hearing-age card download: the `#ageDownload` click handler creates a PNG and clicks a download link. It calls `toast(...)` but no event helper.
- These are the repository’s two concrete export moments. They do not currently report `export` or a plan-compatible `task_complete`.

### Checkout, purchase, and upgrade moments

No checkout or paid-funnel code exists in the supplied repository:

- no checkout button, pricing control, upgrade prompt, paywall, checkout API route, provider SDK, order state, or payment webhook is present;
- no `cta_click`, `paywall_shown`, `checkout_started`, `checkout_completed`, `purchase`, `refund`, `checkout_error`, `first_paid_use`, or `task_error` event is emitted;
- no `data-shipsite-checkout`, `data-shipsite-cta`, `data-shipsite-moment`, `data-shipsite-offer`, `data-shipsite-paywall`, or `data-shipsite-export` marker is present;
- the privacy and content sections describe the site as free, with no account or paywall.

Accordingly, there is no repository-native checkout event moment to patch. The next plan must not invent one. If a selling surface or provider exists outside this supplied repository, its owner-owned source must be identified before adding checkout events; only Worker code may write server-side checkout/payment events, and browser POSTs for those names must be rejected.

### Other tool and age-test moments

- The hearing-age test starts at `#ageStart`, presents each tone in `agePresent()`, records responses in `ageAnswer()`, and finishes in `ageFinish()`. It currently emits no events.
- The existing event notes scope the prior `use`/`result` specification to the pure-tone screening tool and explicitly exclude the hearing-age test from those two events. The Change’s plan, however, requires the plan’s key events and `page_view` through one helper at the moment each happens. The next implementation plan must decide and document whether the plan treats the age test as a separate core action; it must not silently label the screening’s `use` result as the age tool’s completion.
- `btnReplay` replays a tone without creating a new screening run; `btnQuit` before four tones resets to setup without producing a result. Neither currently emits an event.
- `btnRetake` returns to setup but does not itself execute the tool; the next `#testStart` does.

## Worker, D1, migration, and settings findings

### Worker

No Worker application source or configuration is present in the supplied repository. There is therefore no discoverable existing Worker binding, routing convention, request parser, runtime module, or deployment target to patch. The next plan must not add an invented parallel deployment infrastructure merely to satisfy the route. It should add the route to the owner’s actual Worker source, whose location must be established from the owner-controlled production/import configuration or a subsequent readable path.

### D1

No D1 binding is visible in the repository, and there is no `wrangler` configuration. The Change says to use the D1 database already bound to the site’s Worker under whatever binding name it has, and only bind a new D1 as `DB` when that Worker binds none. Because the Worker source/config is absent, the binding name and migration directory/convention cannot be identified from this snapshot. No new D1 or binding can be selected safely from repository evidence alone.

### Migration

No `migrations/` directory or SQL migration convention is present. The next implementation must place the `shipsite_events` schema migration beside the Worker’s existing migrations. If the actual Worker has no migration convention, it should follow that Worker repository’s conventions rather than inventing a second migration system. The required add-only schema is:

```sql
CREATE TABLE IF NOT EXISTS shipsite_events (
  id TEXT PRIMARY KEY,
  name TEXT,
  path TEXT,
  props TEXT,
  occurred_at TEXT,
  sid TEXT
);
CREATE INDEX IF NOT EXISTS idx_shipsite_events_occurred_at ON shipsite_events(occurred_at);
```

If `shipsite_events` already exists without `sid`, the next plan must use a separate explicit `ALTER TABLE shipsite_events ADD COLUMN sid TEXT` migration. It must not add an automatic deletion trigger; 90-day cleanup is separate and requires explicit owner consent.

### Analytics settings

No site-owned analytics settings source exists. The next plan should create one small settings file (for example `lib/site-config.json`) containing:

```json
{
  "analyticsTags": {
    "clarity": "zlidozetij",
    "cloudflare": "1d17e76edd2a445b90e4d73b9d4451d7",
    "plausible": {
      "src": "https://plausible.shipsolo.io/js/script.js",
      "domain": "hearingtest.biz"
    }
  }
}
```

The actual path and JSON-loading convention must match the next implementation’s repository-native static-page build. Because the current snapshot has no build step, the next plan must first establish how the owner’s static import/build emits `lib/site-config.json` and how `index.html` reads it. The requirement is that code visibly reads `analyticsTags`; hard-coded duplicate IDs are not acceptable.

## Smallest repository-native implementation design for the next plan

The implementation must reuse the existing `index.html` tool entrypoints and replace the Plausible-only `trackEvent` path with one repository-owned helper that:

1. validates the event name and short props;
2. pushes `{name, path, at}` to `window.__shipsiteEvents`;
3. calls the loaded analytics platforms, including the literal Clarity calls:

   ```js
   window.clarity?.("event", name);
   window.clarity?.("set", "funnel_step", name);
   ```

4. POSTs `{name, path, props, sid}` to `/api/_site/events` using `sendBeacon` or a keepalive `fetch` where appropriate.

The helper must not report task events on page load. It should be called at the actual action/result/export moments only, while `page_view` has its own page-view call through the same helper/path.

The next plan’s concrete targets are:

1. **Analytics settings and loader:** create the one small settings file at the established site settings path, with the exact supplied IDs; patch the static-page build/HTML entrypoint so analytics tags and the Clarity project id are loaded from `analyticsTags` rather than duplicated inline.
2. **One event helper:** patch the current helper block in `index.html` (or extract it to the repository-native `lib/shipsite-events.ts` only if the actual static import pipeline supports that form). Remove the duplicate Plausible-only path and preserve the current `use`/`result` timing while emitting the plan-compatible event names through the single helper.
3. **Plan event calls:** patch the exact moments listed above in `index.html`: page view after the document/page view is established; screening task start at `#testStart`; screening completion in `finishTest()`; export at `#btnDownload`; and age-card export at `#ageDownload`. Add task error only at a real failure boundary with a short reason code; there is currently no observable error boundary, so none should be fabricated.
4. **Worker route:** patch the owner’s existing Worker router to handle `POST /api/_site/events`; validate `{name, path, props, sid}`, reject the four server-owned event names (`purchase`, `refund`, `checkout_started`, `checkout_completed`) with 400, generate `evt_` plus 16 lowercase hex characters, use the Worker’s server ISO time, store short JSON props, and rate-limit the QA visit header. The endpoint must never return 404.
5. **D1 migration:** add the migration beside the actual Worker’s migrations, using the already-bound D1 database and its real binding name. Do not invent or rebind a database while an existing binding is available.
6. **Preview/production application:** use the owner’s existing Worker deployment path and migration mechanism to apply the migration and route to preview and production. The repository itself contains no evidence of those commands, so the next plan must name the discovered owner-owned convention rather than fabricate it.
7. **QA/data checks:** extend the existing QA/data-check implementation to assert that `POST /api/_site/events` is non-404 and that the site code reads `analyticsTags`. Preserve `python3 scripts/verify-hearing-seo.py` as the existing repository gate unless the owner’s QA harness is the actual location of those data checks.

## Implementation blockers requiring owner-repository context

The next implementation cannot safely name the Worker route file, D1 binding, migration directory, settings loader/build path, or preview/production migration command from the supplied snapshot because those files are absent. Before implementation, the next plan needs either:

- readable paths from the owner-controlled Worker/build repository or import configuration; or
- an expanded readable scope that exposes the actual Worker source, D1 configuration, migration conventions, and static build pipeline.

No deployment access is needed in the repository task. The blocked facts are repository-native paths and conventions, not analytics IDs or authorization. If the production site is backed by a Worker outside this repository, the next plan must preserve that existing target and patch its owner-owned source rather than inventing a new Worker or substituting a handoff document for the implementation.
