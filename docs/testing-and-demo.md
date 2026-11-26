# Testing Checklist, Evidence & Demo Script

## Automated (run on every build)

```
python tools/build.py
python tools/audit.py          # writes reports/audit-report.md + audit-results.json
python tools/audit.py --live https://ecodesk.online    # after deployment
```

The audit exits with code 1 if it finds any error, so the GitHub Actions workflow refuses to deploy a broken build. It has been tested by injecting faults into a copy of `dist/`: a missing notice, a missing alt attribute, a price mismatch, a duplicate H1 and a broken link were all reported.

## Manual evidence to collect (save screenshots in `reports/evidence/`)

| Check | Tool | Pages | What to record |
|---|---|---|---|
| Structured data | Google Rich Results Test, validator.schema.org | all 12 products, 3 categories, 2 guides | Detected items, errors and warnings (expect "no review/aggregateRating" warnings: intentional) |
| Mobile performance | PageSpeed Insights / Lighthouse (mobile) | home, 3 categories, 12 products | Performance, SEO, Accessibility, Best Practices, LCP, CLS, INP/TBT, as baseline and after fixes |
| Mobile usability | Chrome DevTools device mode (360, 390, 768 px) | all page types | No horizontal scroll, tappable filter chips and variants |
| Crawl | Screaming Frog (free) in default mode vs "respect robots.txt + canonical" | whole site | Compare with `reports/audit-report.md` section 1 |
| Indexing | Google Search Console (Domain property, DNS TXT) | sitemap | Report real numbers only; never estimate them |
| Analytics | GA4 Realtime + DebugView | blog article, a category, a product | Active user and the custom events firing |
| Outbound links | View source + `tools/audit.py --live` | blog article | Both links present, do-follow, PASS |
| HTTPS / headers | `curl -I https://ecodesk.online/` | home | HTTP status, HSTS, server header |

**Do not fabricate scores.** Report only numbers you have actually measured, with the date and the tool used.

## Ethical / scope compliance checklist

- [x] "Transactions are disabled" notice on every page (audit-enforced) and a disabled checkout button on product pages
- [x] No ratings, reviews or review schema
- [x] Prices labelled "indicative prototype price"; shipping labelled "prototype assumption"
- [x] No certification claims (FSC etc.) that cannot be backed by a certificate
- [x] Material limitations stated (PLA binder, rPET felt, plastic ink refill, adhesive in laminated bamboo)
- [x] Original illustrations (SVG, created for this project) and original copy
- [x] Analytics limited to Google Analytics 4 (no advertising features), disclosed on the About Us page

## 5–7 minute demo script

0. **Project overview (60 s):** open `/project/`, the opening page for the brief, and walk through the brief, personas, query map and architecture.
1. **Homepage (30 s):** collections, the notice banner, and one H1 targeting "sustainable desk accessories".
2. **Category page (90 s):** click "Bamboo" and then "Price ↑". The URL gains `?filter_material=bamboo&sort=price_asc`. Open view-source to show the canonical is still the clean category URL. Then open `/robots.txt` and show the `Disallow: /*?*filter_` and `/*?*sort=` rules.
3. **Product page (90 s):** switch the cork mat size. The price changes and the URL becomes `?size=medium`, but the canonical stays on the base URL. Show the breadcrumb, the specification table, the lifecycle section and the related-product reasons.
4. **Out-of-stock page (30 s):** seed pens return HTTP 200 with `OutOfStock` in the JSON-LD and links to alternatives.
5. **Structured data (60 s):** run the Rich Results Test on a product URL.
6. **Crawl comparison (60 s):** walk through `reports/audit-report.md`: 36 fetched, 36 indexable and 3 duplicate groups before, versus 20 indexable, 14 blocked and 0 duplicate groups after.
7. **Sitemap (30 s):** show `/sitemap.xml` listing exactly the 20 canonical URLs.

## Milestone II viva script (5–7 minutes)

1. **Live site and hosting (45 s):** open the homepage over HTTPS, then show Cloudflare (proxied, Full strict) and say where it is hosted (VPS or static host).
2. **On-page and schema (60 s):** open the blog article. Show the Rank Math meta box (title, description, focus keyword), then the Rich Results Test (Article + BreadcrumbList, 0 errors). Explain why there is one JSON-LD graph: Rank Math's own schema is switched off to avoid duplicates.
3. **Content (60 s):** walk through the article's structure: a short answer for the featured snippet, comparison table, H2/H3 sections, FAQ for People Also Ask, and cited sources. Show the 15 contextual internal links.
4. **Outbound links (30 s):** view source, Ctrl+F "seonalabs" and "Cork_(material)". Both sit in body paragraphs, have 4-word descriptive anchors and no `rel`.
5. **Analytics (60 s):** GA4 Realtime in one tab. Open a FAQ and click the Wikipedia link in another, then show `faq_open` and `outbound_link_click` arriving. Show the GSC sitemap status and the Performance report with its date range.
6. **Performance (45 s):** PageSpeed before and after (mobile), and what changed: page cache, image compression, Cloudflare cache rule.
7. **Audit and fixes (60 s):** `reports/corrective-actions.md`: 29 warnings → 1, with the fixes and the one that did not work as expected (the density counter artefact).
8. **Backup and reflection (30 s):** open the UpdraftPlus Drive link in a private window. Biggest lesson: one keyword per page plus honest, specific copy beat adding more pages.

**Likely viva questions:** why robots.txt plus canonical for filters (and not noindex alone)? Why do variants share one URL? Why is FAQ schema not used for rich results? (Google limits FAQ rich results to authoritative government and health sites.) Why did the About page move, and how is equity kept? (Single-hop 301.) Why no review markup? (No real reviews exist.)
