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
