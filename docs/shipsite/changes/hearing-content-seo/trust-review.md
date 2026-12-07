# Robot Policy and Medical Claim Review

## Scope and method

This report reviews the source snapshot at the task's pinned base commit. It records repository evidence only; it does not claim that any route has been deployed or checked on the live production URL.

Reviewed source paths:

- `robots.txt`
- `index.html` (home page)
- `hearing-chart-guide/index.html`
- `hearing-age-test/index.html`
- `hearing-aid-guide/index.html`
- `methodology/index.html`

## Robot policy conclusion

`robots.txt` contains explicit allow groups for all five required robots:

- `GPTBot`
- `OAI-SearchBot`
- `ClaudeBot`
- `PerplexityBot`
- `Google-Extended`

Each group has `Allow: /` and no `Disallow` rule. The existing `User-agent: *` group also allows the whole site. The sitemap declaration remains:

```text
Sitemap: https://hearingtest.biz/sitemap.xml
```

Source evidence: `robots.txt`.

## Page-by-page medical and functional claim review

### Home page — `index.html`

Conclusion: The home-page title, description, visible hero copy, screening controls, legal disclaimer view, and footer are consistent with the site's actual functionality. No diagnosis or treatment-effect promise was found.

Evidence:

- The title is `Free Online Hearing Test | Check Your Hearing in About 3 Minutes`.
- The meta description states that the online hearing test is free, takes about 3 minutes, runs locally in the browser, and is screening only, not a diagnosis.
- The hero identifies a `Free online hearing screening`, says the test runs entirely in the browser, and describes an audiogram-style result.
- The quick screening is identified as approximately 3 minutes; the separate full threshold mode is accurately identified as approximately 8–10 minutes.
- The feature list states `100% free`, no account or paywall, and local operation with no audio or results leaving the device.
- The visible screening disclaimer says `Screening only — not a diagnosis`, states that the test gives an indication only, cannot replace a professional evaluation, and directs readers with concerns to a hearing-care professional or doctor.
- The `Medical disclaimer` view states that the site provides screening and general information only, is not a medical service, medical advice, or a diagnosis, cannot diagnose or rule out conditions, and does not recommend prescription hearing aids or treatment.
- The footer reiterates that the screening runs entirely in the browser and is not a substitute for professional hearing care.

### Hearing chart guide — `hearing-chart-guide/index.html`

Conclusion: The guide contains a medical disclaimer and explicit screening-only limitation. Its free, approximately 3-minute, local-browser statements refer to the site's quick screening and are consistent with the home-page implementation.

Evidence:

- The meta description says the online hearing test is free, takes about 3 minutes, runs locally in the browser, and is screening only, not a diagnosis.
- The facts panel states `Free`, `About 3 minutes`, and `Local in your browser`.
- The body says the online hearing test is free, takes about 3 minutes in quick mode, runs locally in the browser, and provides screening information only, not a diagnosis.
- The screening-range section explicitly says `Screening only — not a diagnosis` and says the bands do not identify a cause, assess speech understanding, or diagnose hearing loss.
- The medical disclaimer states that the site provides screening and general information only, is not a medical service, medical advice, or a diagnosis, and directs readers with warning symptoms to seek prompt care.

### Hearing age test — `hearing-age-test/index.html`

Conclusion: The page clearly labels hearing age as a rough educational estimate and includes both a medical disclaimer and explicit screening-only wording. Its functional claims match the home page.

Evidence:

- The meta description states that the hearing age test is free, takes about 3 minutes, runs locally in the browser, and is screening only, not a diagnosis.
- The facts panel states `Free`, `About 3 minutes`, and `Local in your browser`.
- The body repeats that the test is free, takes about 3 minutes, runs locally in the browser, and is screening only, not a diagnosis.
- The results section states that the age estimate does not reveal whether the person has hearing loss and is not a test of overall hearing health.
- The medical disclaimer states that hearing age is a population-level estimate rather than a medical measure, that the site provides screening only, and that it cannot diagnose hearing loss or another condition.

### Hearing aid guide — `hearing-aid-guide/index.html`

Conclusion: The OTC-versus-prescription guide is general educational information, does not recommend a device or treatment for an individual, and includes a medical disclaimer and explicit screening-only wording. Its references to the screening tool match the home page.

Evidence:

- The meta description says the site's free screening takes about 3 minutes, runs locally in the browser, and is screening only, not a diagnosis.
- The facts panel states `Free`, `About 3 minutes`, and `Local in your browser`.
- The body says the screening is free, takes about 3 minutes, runs locally in the browser, is screening only, not a diagnosis, and cannot determine OTC or prescription eligibility.
- The guide says it explains route differences without recommending a device and notes that neither route is suitable for everyone.
- The medical disclaimer states that the guide is not medical advice, does not recommend a hearing aid or treatment, and that the website provides screening only, not a diagnosis.

### Methodology — `methodology/index.html`

Conclusion: The methodology page accurately describes the browser-based screening and its limitations, includes a medical disclaimer and explicit screening-only wording, and does not promise diagnosis or treatment effectiveness.

Evidence:

- The meta description says the online hearing screening is free, takes about 3 minutes, runs locally in the browser, and is screening only, not a diagnosis.
- The facts panel states `Free`, `About 3 minutes`, and `Local in your browser`.
- The body says the quick online hearing test is free, takes about 3 minutes, runs locally in the browser, keeps tones and answers on the device unless the user downloads or shares them, and is screening only, not a diagnosis.
- The accuracy-limits section says a browser test cannot identify causes, assess speech understanding, detect most ear conditions, or guarantee healthy hearing.
- The medical disclaimer states that the site provides a screening tool and general information only, is not a medical service, medical advice, or a diagnosis, and says `Screening only — not a diagnosis`.

## Cross-page consistency conclusion

All five reviewed pages distinguish the approximately 3-minute quick screening from the longer full threshold mode. They describe the screening as free, locally run in the browser, and not a diagnosis. The reviewed pages avoid claims that the tool diagnoses hearing loss, identifies a cause, guarantees healthy hearing, recommends treatment, or guarantees a hearing-aid outcome.

The guide pages contain topic-specific cautions in addition to the shared screening limitations: the chart guide warns that consumer-equipment dB values are approximate; the hearing-age page describes its estimate as population-based and non-clinical; the hearing-aid guide avoids individual device recommendations; and the methodology page documents calibration and environmental limits.

## Deployment boundary

This source review does not establish production status, response status, canonical behavior, sitemap inclusion, or live rendering. Those deployment and production checks remain for the responsible release or CI workflow; no completed online verification is claimed in this report.
