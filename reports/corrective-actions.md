# Milestone II: SEO Audit Findings and Corrective Actions

Both audits were produced by `tools/audit.py` on 24-11-2026, crawling the static build of the site (same content, URLs and
markup as the WordPress version):

- **Before:** the site as it stood after Milestone I (`reports/audit-before-m2.md`, `audit-before-m2.json`)
- **After:** the site after the Milestone II fixes (`reports/audit-report.md`, `audit-results.json`)

Re-run them with:

```bash
python tools/build.py && python tools/audit.py                     # after (current site)
python tools/audit.py --live https://YOUR-DOMAIN --name audit-live  # the deployed site, once it is live
```

These are local, pre-launch audits. Once the site is live, add a Screaming Frog crawl (free, up to 500 URLs), an
Ahrefs Webmaster Tools Site Audit and a `--live` run of this tool, and add any new issues to the report.

## Summary

| | Errors | Warnings | Info |
|---|---|---|---|
| Before | 0 | 29 | 17 |
| After | 0 | 1 | 12 |

The remaining warning is "no GA4 tag found". The tag code is in place, but it needs the team's GA4 Measurement ID (`G-…`):
build with `--ga4-id`, or paste the ID into Tools → EcoDesk in WordPress. With a test ID the audit reports 0 warnings.
The 12 info items are intentional: products have no `review`/`aggregateRating` markup because the prototype does not invent ratings.

## Issues found (before), highest severity first

| # | Issue | Category | Severity | Pages affected | Example URL |
|---|---|---|---|---|---|
| 1 | Focus keyword never appears in the body text | Content | Medium | 11 | `/products/bamboo-multi-tier-organizer/` |
| 2 | Focus keyword missing from H1 (and title on one page) | On-page | Medium | 6 | `/categories/eco-stationery/` |
| 3 | Thin content (163 words) on the guides hub | Content | Medium | 1 | `/guides/` |
| 4 | Guides too short for "in-depth" articles (480 and 318 words) | Content | Medium | 2 | `/guides/bamboo-vs-cork-desk-materials/` |
| 5 | Heading hierarchy skips a level (H1 → H3 product cards) | On-page | Low | 3 | `/categories/desk-organization/` |
| 6 | Missing `og:image` (no social preview image) | Social | Low | 2 | `/guides/`, `/sustainability/` |
| 7 | No GA4 tag on any page | Analytics | Medium | all | `/` |
| 8 | About page did not target its keyword ("sustainable desk accessories brands") in title, H1 or body | On-page | Medium | 1 | `/sustainability/` |
| 9 | Focus keyword missing from meta description (info) | On-page | Low | 5 | `/` |

## Corrective actions and impact

| Issue # | Fix applied | Before | After | Worked? |
|---|---|---|---|---|
| 1 | Rewrote product summaries and guide intros so the exact focus phrase is used once, naturally (e.g. "A three-drawer bamboo desk organizer that…") | 11 pages with 0 uses | 0 pages; density 0.5–2.5% on every page | Y |
| 2 | Retitled H1s to contain the keyword (e.g. "Eco-Friendly Stationery Sets & Zero-Waste Supplies", "Large Dual-Sided Natural Cork Desk Pad") | 7 warnings on 6 pages | 0 | Y |
| 3 | Added three H2 sections to the guides hub (what the guides cover, where to start, editorial policy) | 163 words | 374 words | Y |
| 4 | Rewrote the bamboo vs cork guide as an in-depth blog article (13 H2, 10 H3, table, FAQ, sources); expanded the notebook guide | 480 / 318 words | 2,088 / 701 words | Y |
| 5 | Added a visually hidden H2 ("Products in …") before each category's product grid | H1 → H3 | H1 → H2 → H3 | Y |
| 6 | Guides hub and About page now pass a share image | 2 pages missing og:image | 0 | Y |
| 7 | GA4 tag and six custom events built in (static build `--ga4-id`; WordPress Tools → EcoDesk) | No tag | Tag ready; needs the Measurement ID | Partly |
| 8 | Moved the About page to `/about/` with a keyword-led title and H1; `/sustainability/` now 301-redirects there | Keyword in 0 of 3 places | In title, H1 and body (2 uses) | Y |
| 9 | Rewrote 3 meta descriptions (home, desk organizers, stationery); the new About and blog descriptions also include their keyword | 5 info items | 0 | Y |

## Fix that did not work as expected

The first fix for the desk mats category's 4.89% "keyword density" warning was to rename the product cards. It cut the
count, but the warning stayed at 3.43%. Investigation showed the tool itself was over-counting: it joined a card's
material tag ("Natural cork") and the category label ("Desk Mats & Pads") into one phrase. The counter now counts per
text node, and the baseline was re-run with the corrected tool. The real density was 2.79% before and is 1.37% after.

## Additional checks now in the audit

- Required outbound links: the blog article has a do-follow link to seonalabs.com and an authority link
  (Wikipedia) inside body paragraphs, with 4-word descriptive anchors (PASS). All 7 outbound links return HTTP 200
  (`--check-external`).
- Redirects: `/sustainability/` → `/about/` is a single 301 hop; `--live` also tests HTTP→HTTPS and www→apex.
- Mobile: every page has a responsive viewport tag; every image has width and height (no layout shift).
- Structured data: Article now includes `wordCount`, `inLanguage`, `keywords`, `citation` and `isPartOf`; the guides
  hub is a `CollectionPage` and the About page has `AboutPage` + `Organization` with team members.

## Performance and mobile audit (Lighthouse 12.8.2, 26-11-2026)

Homepage, mobile form factor, simulated slow 4G, 3 runs each; the run with the median score is saved in
`reports/lighthouse/` (HTML + JSON). Measured on a local static preview, because the site is not yet public.

| Issue | Category | Severity | Fix applied | Before | After | Worked? |
|---|---|---|---|---|---|---|
| Render-blocking requests (Google Fonts CSS + style.css) delay first paint | Performance | High | Google Fonts stylesheet loaded with `rel=preload` + `onload` (with `<noscript>` fallback); same change in the WordPress theme via `style_loader_tag` | Est. savings 1,870 ms; FCP 2.6 s; LCP 2.6 s | Est. savings 160 ms; FCP 0.9 s; LCP 1.5 s | Y |
| Footer tagline text fails colour contrast (3.3:1) | Mobile / accessibility | Medium | Tagline colour changed to #a9b8b0 | 3.3:1; Accessibility 96 | 8.14:1; Accessibility 100 | Y |
| Unminified CSS | Performance | Low | Conservative CSS minifier in `tools/build.py` (deployed copy only) | 28.6 KB (audit failed) | 25.3 KB (audit passes) | Y |

Result: Performance 93 → 100, Accessibility 96 → 100, Best Practices 100, SEO 100; TBT 0 → 20 ms (well under the
200 ms threshold), CLS 0 → 0, page weight 150.2 → 147.3 KB. The "text compression" and "cache lifetime" warnings come
from Python's local test server; Vercel, Cloudflare and Nginx compress and set cache headers in production.
