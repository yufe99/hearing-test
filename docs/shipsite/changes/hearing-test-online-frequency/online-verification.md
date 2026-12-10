# Online verification — hearing test online frequency guide

- Verification date (UTC): 2026-12-06
- Production URL: https://hearingtest.biz
- Publication method: GitHub Pages deployment via `actions/deploy-pages@v4` in `.github/workflows/seo-quality.yml`
- Result: **BLOCKED — deployment flow does not include the `guides/` directory**

## Blocker

The `build-and-deploy` job in `.github/workflows/seo-quality.yml` copies these directories to `_site/`:

```
hearing-chart-guide hearing-age-test hearing-aid-guide methodology assets
```

The `guides/` directory (which contains `guides/hearing-test-online-frequency/index.html`) is **not** in this list. As a result, the new page will not be published to GitHub Pages even after a push to main.

**Required fix:** add `guides` to the directory list in the `build-and-deploy` job, or add a separate copy step for the guides directory. Also consider adding `/guides/hearing-test-online-frequency/` to the `PATHS` list in the `verify-production` job so the live page is checked automatically.

## Source-level verification (pre-deployment)

All of the following criteria are satisfied in the repository source:

| Criterion | Status | Evidence |
| --- | --- | --- |
| Page file exists at `guides/hearing-test-online-frequency/index.html` | Pass | File present in repository |
| Unique `<title>` | Pass | "Hearing Test Online Frequency: What Each Pitch Means \| Hearing Test" |
| Meta description contains target keyword | Pass | Description includes "hearing test online frequency" |
| Self-referencing canonical | Pass | `<link rel='canonical' href='https://hearingtest.biz/guides/hearing-test-online-frequency/' />` |
| 40–60 word opening answer | Pass | Hero lede directly answers what frequency means and how to test by frequency |
| Facts: free, ~3 min, browser-local, screening only | Pass | `.facts` block and body text |
| FAQ entries | Pass | 4 `<details>` elements with summaries and answers |
| Internal links: home, audiogram guide, hearing aid guide | Pass | `.related-links` nav links to `/`, `/audiogram-guide/`, `/hearing-aid-guide/`, `/methodology/` |
| Medical disclaimer present | Pass | `.disclaimer` block with medical disclaimer text |
| "Screening only — not a diagnosis" notice | Pass | Multiple occurrences in body and FAQ |
| Homepage links to new page | Pass | `index.html` frequencies section: `<a href="/guides/hearing-test-online-frequency/">hearing test online frequency</a>` |
| `/audiogram-guide/` links to new page | Pass | Body text and related-links nav |
| `/hearing-aid-guide/` links to new page | Pass | Body text and related-links nav |
| `/methodology/` links to new page | Pass | Body text and related-links nav |
| `sitemap.xml` lists new URL | Pass | `<loc>https://hearingtest.biz/guides/hearing-test-online-frequency/</loc>` |
| `sitemap.xml` lastmod valid | Pass | `2026-11-29` |
| `robots.txt` allows GPTBot | Pass | `User-agent: GPTBot` + `Allow: /` |
| `robots.txt` allows OAI-SearchBot | Pass | `User-agent: OAI-SearchBot` + `Allow: /` |
| `robots.txt` allows ClaudeBot | Pass | `User-agent: ClaudeBot` + `Allow: /` |
| `robots.txt` allows PerplexityBot | Pass | `User-agent: PerplexityBot` + `Allow: /` |
| `robots.txt` allows Google-Extended | Pass | `User-agent: Google-Extended` + `Allow: /` |

## Pending live verification (after deployment flow fix)

The following checks require the page to be live on GitHub Pages. They have **not** been executed and must not be treated as passed until the deployment flow is fixed and the page is published:

1. `https://hearingtest.biz/guides/hearing-test-online-frequency/` returns HTTP 200
2. Response HTML has matching title, meta description, and self-referencing canonical
3. Page contains FAQ, home tool link, at least one guide link, disclaimer, and screening-only notice
4. `https://hearingtest.biz/sitemap.xml` contains the new URL with correct lastmod
5. `https://hearingtest.biz/robots.txt` continues to allow the five specified AI crawlers
6. Homepage, `/audiogram-guide/`, `/hearing-aid-guide/`, and `/methodology/` are accessible and contain links to the new page

## Deployment steps (after workflow fix)

1. Add `guides` to the directory list in the `build-and-deploy` job of `.github/workflows/seo-quality.yml`
2. Optionally add `/guides/hearing-test-online-frequency/` to the `PATHS` list in the `verify-production` job
3. Push to `main` to trigger the `seo-quality` → `build-and-deploy` → `verify-production` pipeline
4. Re-run live verification checks listed above
5. Update this document with actual results
