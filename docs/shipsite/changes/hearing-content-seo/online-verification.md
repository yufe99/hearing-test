# Online production verification

- Verification status: **Pending the first successful production run of the CI workflow**
- Production URL: https://hearingtest.biz
- Planned publication method: GitHub Pages deployment via `actions/deploy-pages@v4`, gated by the `seo-quality` job.

This file is the source template for the production verification report. After a deployment, the `verify-production` job requests the homepage, the four independent guide paths, and `sitemap.xml` directly from the live site. It replaces this template with a report containing the actual UTC request date, HTTP status, title, description, canonical, independent-HTML comparison, sitemap presence, and sitemap `lastmod` value.

The generated report is uploaded as the `online-verification-report` workflow artifact and is committed to the repository when the branch permits the GitHub Actions bot to push it. The verification job fails if any live path does not return HTTP 200, any guide canonical is not self-referential, guide titles or descriptions are not unique, a guide response is byte-for-byte the homepage, or the production sitemap omits a required URL or contains an invalid `lastmod` value.

Required live paths:

- https://hearingtest.biz/
- https://hearingtest.biz/hearing-chart-guide/
- https://hearingtest.biz/hearing-age-test/
- https://hearingtest.biz/hearing-aid-guide/
- https://hearingtest.biz/methodology/
- https://hearingtest.biz/sitemap.xml
