# CSET489 Handbook Compliance Matrix

Every handbook requirement (Milestones I and II, 2 marks each) is mapped to where it is met in this repository, and to
the live-site evidence the team still has to collect. Status as of 24-11-2026.

- **Done:** implemented and verified locally (build + audit)
- **Ready:** code and instructions in place; needs the live server or a Google account to run
- **Team:** only the team can do it (registration, accounts, screenshots, viva)

## Milestone I (20 marks)

| # | Requirement | Where it is met | Status | Evidence still to collect |
|---|---|---|---|---|
| 1 | Niche, personas, intent, SEO problem, 100–150 words with data | `docs/milestone-1-research.md` §1 (Bain 2025, TechSci 2025); personas on `/project/` | Done | none |
| 2 | 10–15 keywords with volume, KD and intent; 5–10 long-tail/LSI with competition and relevance | `docs/milestone-1-research.md` §2, `docs/keyword-matrix.csv` | Ready | Volume, KD and competition from Ubersuggest or Keyword Planner (India) |
| 3 | SERP analysis (top URLs, snippets, PAA, length, structure) | `docs/milestone-1-research.md` §3 (worksheet + implemented response) | Ready | Fill in the SERP table from an incognito India search |
| 4 | Two competitors: keywords, backlinks, content gaps | `docs/milestone-1-research.md` §4 (Brown Living, Bombay Greens) | Ready | DA/DR, referring domains and top keywords from free tools |
| 5 | Site hierarchy, URL taxonomy, keyword-to-page map without cannibalisation | `docs/keyword-and-linking-map.md`, `docs/url-parameter-policy.md`, `/project/` | Done | none |
| 6 | Prioritised SEO roadmap | `docs/milestone-1-research.md` §6 | Done | none |
| 7 | Domain, Cloudflare DNS, CDN, Full (strict) SSL, caching rules, propagation | `docs/milestone-2-runbook.md` §0–1 and §3 | Team | **Register the domain** (`ecodesk.online` was unregistered on 24-11-2026); DNS and SSL screenshots |
| 8 | VPS, LEMP, MariaDB, PHP, Let's Encrypt/Certbot, WordPress, SSH logs | `deploy/install-wordpress.sh` (Certbot by default), `deploy/nginx-wordpress.conf` | Ready | `install-log.txt` from the droplet |
| 9 | Organised documentation and evidence | `README.md`, `docs/`, `reports/` | Done | Screenshots in `reports/evidence/` |
| 10 | Demo and timely submission | `docs/testing-and-demo.md` (demo script) | Team | none |

## Milestone II (20 marks)

| # | Requirement | Where it is met | Status | Evidence still to collect |
|---|---|---|---|---|
| 1 | Rank Math/Yoast; titles, metas, OG, H1–H3, breadcrumbs, permalinks, sitemap; Organization, Article, WebSite JSON-LD | Importer writes Rank Math fields; EcoDesk Core outputs one JSON-LD graph (Rank Math's own is switched off to avoid duplicates); theme breadcrumbs; `/%postname%/`; audit checks all of it | Done / Ready | Rich Results Test screenshot; Rank Math settings (runbook §2) |
| 2 | Caching plugin, image compression/WebP, PSI + GTmetrix before/after | WP Super Cache + Smush installed by the script; Nginx FastCGI cache; WebP images; runbook §3 gives the before/after protocol | Ready | PSI and GTmetrix numbers and screenshots |
| 3 | Homepage, About Us, in-depth blog article; keyword density, internal links, citations, readability | `/`, `/about/` (new), `/guides/bamboo-vs-cork-desk-materials/` (2,088 words, 15 internal links in content, 5 outbound citations, Flesch about 57) | Done | Live screenshot |
| 4 | Contextual do-follow backlink on the designated domain; verified live URL | Template version: outbound links in the blog article to seonalabs.com + Wikipedia, in body paragraphs, 4-word anchors, no `rel`; audit verifies PASS | Done | Page-source screenshot on the live URL |
| 5 | GSC (DNS/HTML) + sitemap; GA4 with real-time and custom events | GA4 tag + 6 custom events (`main.js`); Tools → EcoDesk → Analytics; `--ga4-id`; GSC meta option; runbook §4–5 | Ready | GSC verification, sitemap status, GA4 Realtime |
| 6 | GSC/GA4 data: index status, queries, impressions, clicks, CTR, positions | Runbook §4 step 5 | Team | Real GSC numbers with the date range |
| 7 | Audit: crawl errors, broken links, redirect chains, alt text, thin content | `tools/audit.py` (categorised, 10 categories); `reports/audit-before-m2.md` | Done (local) | Screaming Frog / Ahrefs on the live site |
| 8 | Fixes with measured impact | `reports/corrective-actions.md` (29 → 1 warning, 0 errors) | Done (local) | Re-run on the live site |
| 9 | Final report + UpdraftPlus .zip on Google Drive (public) | Report: `reports/CSET489_M2_Report.docx`; runbook §8 | Ready | Backup link |
| 10 | 5–7 minute viva | `docs/testing-and-demo.md` (Milestone II script) | Team | none |

## Template-specific rules (Milestone II report template)

| Rule | How it is met |
|---|---|
| Keep every heading and number | The report generator uses the template headings verbatim |
| Outbound link 1 to https://seonalabs.com where the sentence refers to SEO/search | "…to rank higher in search results. That is normal **search engine optimisation practice**, but…" |
| Outbound link 2 to an authority source supporting a fact | "**cork as a material**" → Wikipedia, supports harvest age (25–30 years) and the nine-year interval |
| 2–6 word anchors; no nofollow/sponsored/ugc | 4 words each; no `rel` attribute; audit check PASS |
| Site live until 31-12-2026 (static hosting allowed) | `python tools/build.py --ga4-id …` → `dist/` with `_redirects` and `_headers` for Cloudflare Pages (runbook §9) |
| No invented numbers | Measured cells are left blank and highlighted for the team to fill |
