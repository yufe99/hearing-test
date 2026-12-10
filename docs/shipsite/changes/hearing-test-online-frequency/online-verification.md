# Online verification — /guides/hearing-test-online-frequency/

- Change: 增长 · 新增听力测试频率说明页 /guides/hearing-test-online-frequency/ (task_7b205e267eca441ba77d)
- Production URL: https://hearingtest.biz/guides/hearing-test-online-frequency/
- Base commit: 9294074ca1294b62a8310060073eef14f5bb81f4
- Execution time: NOT YET RECORDED — the deployment/verification step that performs the live HTTPS checks must fill this in. This patch does not execute live requests.

## 1. Publication method (the repository's existing process)

The repository's existing publication process is the GitHub Actions workflow `.github/workflows/seo-quality.yml`:

1. On push to `main`, the `seo-quality` job runs `python3 scripts/verify-hearing-seo.py` (the `npm test` script).
2. `build-and-deploy` prepares a static `_site` artifact and deploys it to GitHub Pages with `actions/deploy-pages@v4` (CNAME: hearingtest.biz).
3. `verify-production` re-checks the live pages at https://hearingtest.biz and writes its own report to `docs/shipsite/changes/hearing-content-seo/online-verification.md`.

Publication of this change goes through that workflow after merge to `main`. This document is the change-level verification record for the new page.

## 2. Publication blocker found in the existing process

**BLOCKER — the existing GitHub Pages deployment does not include the new page.**

The `build-and-deploy` 'Prepare static site' step copies only:

- `index.html`, `robots.txt`, `sitemap.xml`
- directories: `hearing-chart-guide`, `hearing-age-test`, `hearing-aid-guide`, `methodology`, `assets`

The new page lives at `guides/hearing-test-online-frequency/index.html`, and the `guides` directory is **not** in that copy list, so the deployed site would return 404 at `/guides/hearing-test-online-frequency/`.

A second gap: the `verify-production` job's `PATHS` list does not include `/guides/hearing-test-online-frequency/`, so the workflow's own post-deploy check would not detect the missing page.

Scope has been requested for `.github/workflows/seo-quality.yml` (add `guides` to the copy list and the new URL to `PATHS`). Until that is in place, the live checks in section 4 cannot pass, and no live result is claimed in this document.

## 3. Source-level verification (from the repository snapshot)

These checks were verified directly from the repository files at the pinned base commit. They confirm the source is correct, but they are **not** a substitute for the live HTTPS checks in section 4.

| Check | Status | Evidence |
| --- | --- | --- |
| Page file exists at `guides/hearing-test-online-frequency/index.html` | PASS (source) | present in snapshot |
| Own `<title>` | PASS (source) | Hearing Test Online Frequency: What Each Pitch Means \| Hearing Test |
| Meta description contains hearing test online frequency | PASS (source) | Understand hearing test online frequency: what low and high pitches mean, ... |
| Canonical is self-referencing | PASS (source) | canonical href = https://hearingtest.biz/guides/hearing-test-online-frequency/ |
| Real FAQ entries | PASS (source) | 5 details items under FAQ: hearing test online frequency questions |
| Link back to the homepage hearing test tool | PASS (source) | link to / (Take the free online hearing test) |
| Link to the hearing chart guide | PASS (source) | link to /hearing-chart-guide/ |
| Link to the hearing aid guide | PASS (source) | link to /hearing-aid-guide/ |
| Medical disclaimer present | PASS (source) | disclaimer role=note block |
| Screening only — not a diagnosis present | PASS (source) | stated in lede, notice, FAQ answer and footer |
| sitemap.xml lists the new URL | PASS (source) | loc = https://hearingtest.biz/guides/hearing-test-online-frequency/ |
| sitemap.xml lastmod valid | PASS (source; date to confirm) | lastmod = 2026-11-29 — confirm it matches the actual content modification date |
| robots.txt allows the five AI crawlers | PASS (source) | GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot, Google-Extended each have Allow: / |
| Homepage links to the new page | PASS (source) | two in-text links in index.html |
| /audiogram-guide/ links to the new page | PASS (source) | in-text link + related-links nav |
| /hearing-aid-guide/ links to the new page | PASS (source) | in-text link + related-links nav |
| /methodology/ links to the new page | PASS (source) | in-text link + related-links nav |
| /hearing-chart-guide/ links to the new page | PASS (source) | in-text link + related-links nav |

## 4. Live HTTPS verification (not executed by this patch)

Run `npm test` first, then perform real HTTPS requests against https://hearingtest.biz and XML/robots content checks. This patch does not perform them; the deployment/verification step must run them and record actual results below. No item is claimed as passed until its response is actually received.

| # | Check | Expected | Recorded result |
| --- | --- | --- | --- |
| 1 | GET /guides/hearing-test-online-frequency/ | HTTP 200; page's own HTML (digest differs from homepage) | pending |
| 2 | Live title | Hearing Test Online Frequency: What Each Pitch Means \| Hearing Test | pending |
| 3 | Live meta description | contains hearing test online frequency | pending |
| 4 | Live canonical | self-referencing https://hearingtest.biz/guides/hearing-test-online-frequency/ | pending |
| 5 | Live page contains FAQ section | present | pending |
| 6 | Live page links to homepage tool (/) | present | pending |
| 7 | Live page links to at least one sibling guide (/hearing-chart-guide/ or /hearing-aid-guide/) | present | pending |
| 8 | Live page contains medical disclaimer and screening-only-not-diagnosis notice | present | pending |
| 9 | GET /sitemap.xml | HTTP 200; valid XML; contains the new URL with valid lastmod | pending |
| 10 | GET /robots.txt | Allow: / for GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot, Google-Extended | pending |
| 11 | GET / | HTTP 200; body links to /guides/hearing-test-online-frequency/ | pending |
| 12 | GET /audiogram-guide/ | HTTP 200; body links to new page | pending |
| 13 | GET /hearing-aid-guide/ | HTTP 200; body links to new page | pending |
| 14 | GET /methodology/ | HTTP 200; body links to new page | pending |
| 15 | GET /hearing-chart-guide/ | HTTP 200 (sibling page reachable) | pending |

## 5. Conclusion

- Source level: all content, canonical, sitemap, robots and internal-link requirements are present in the repository snapshot (section 3).
- Publication: **blocked** by the deployment gap in section 2 — the existing GitHub Pages workflow does not copy the `guides` directory, so the new page would not be served. Scope requested for `.github/workflows/seo-quality.yml`.
- Live verification: **not executed** by this patch; no live check is claimed as passed. Results must be recorded in section 4 after a deployment that includes `guides/`.

---

This document was written from the repository snapshot; live results are intentionally left as pending rather than fabricated.
