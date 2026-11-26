# Milestone II Runbook: From Live Site to Report Evidence

This is the step-by-step order for finishing Milestone II on the live server and collecting every screenshot and number
the report needs. Each step lists the **evidence** to save and the report section it feeds. Save screenshots in
`reports/evidence/` named `fig-NN-description.png`, so the figure numbers in the report match the files.

> **Rule for numbers:** report only what a tool showed you, with the date. If a report has little data yet (GSC often
> needs 3 to 7 days), report what you have and say so. Never estimate.

## 0. Before you start: the domain

On 24-11-2026, `ecodesk.online` did **not resolve** (public DNS returned NXDOMAIN): the domain is not registered.
Either register it, or use the domain you actually own and set it once in `data/catalogue.json` → `site.site_url`.
Every canonical, sitemap and schema URL is generated from that value. Then run `python tools/package_wordpress.py`.

## 1. Deploy (Milestone I evidence, if not already done)

1. Cloudflare → DNS: `A @ <droplet IP>` and `A www <droplet IP>`, both **DNS only** (grey cloud) for now.
2. On your computer: `python tools/package_wordpress.py`, then `scp -r deploy wordpress/dist root@IP:/root/ecodesk/`.
3. On the VPS:
   `cd /root/ecodesk && DOMAIN=yourdomain ADMIN_EMAIL=you@example.com bash deploy/install-wordpress.sh 2>&1 | tee install-log.txt`
   This installs LEMP, the Let's Encrypt certificate (Certbot), WordPress, WooCommerce, the EcoDesk theme and plugin,
   Rank Math, UpdraftPlus, WP Super Cache and Smush, and imports all content. The admin password is in
   `/root/ecodesk-admin.txt`, not in the log.
4. Cloudflare: set both records to **Proxied**, then SSL/TLS → Overview → **Full (strict)**. Also turn on
   Edge Certificates → **Always Use HTTPS**.

**Evidence:** `install-log.txt` (its last 20 lines print the versions, plugin list and certificate), plus screenshots of Cloudflare DNS
and the SSL mode, and `https://whatsmydns.net` showing propagation.

## 2. Rank Math (Report §1)

Run the setup wizard in **Advanced** mode, then check these settings:

| Where | Setting |
|---|---|
| General Settings → Links | **Nofollow External Links: OFF** (the blog's outbound links must stay do-follow). Open External Links in New Tab: OFF. |
| General Settings → Breadcrumbs | OFF. The EcoDesk theme already prints visible breadcrumbs that match its BreadcrumbList schema. |
| Titles & Meta → Global → Social | Default OG image: upload `home-workspace.webp`. |
| Titles & Meta → Local SEO | Person or Company: Company, name EcoDesk, logo `favicon.svg`/WebP. |
| Titles & Meta → Products / Pages | Schema type: None. EcoDesk Core outputs one validated graph and switches Rank Math's JSON-LD off, so there are no duplicate entities. |
| Sitemap Settings | Include Pages, Products, Product Categories. Exclude Posts (none exist), Attachments, Product Tags, Authors. Sitemap: `/sitemap_index.xml`. |

The importer already wrote each page's SEO title, meta description and focus keyword into Rank Math's fields, so the
keyword-to-page map is preserved.

**Evidence:** a Rank Math meta box on the blog article, `/sitemap_index.xml` in the browser, and Google's Rich Results
Test on the blog article URL. Record the detected types (Article, BreadcrumbList, Organization) and any warnings.

## 3. Performance before/after (Report §2)

Use the **same page (homepage), the same tool and mobile settings** both times. Run PageSpeed Insights 3 times and
report the median.

**BEFORE (no caching, no image optimisation):**
```bash
# disable the Nginx page cache for the baseline
sed -i 's/set \$skip_cache 0;/set $skip_cache 1;/' /etc/nginx/sites-available/ecodesk && nginx -t && systemctl reload nginx
wp --path=/var/www/ecodesk --allow-root plugin deactivate wp-super-cache wp-smushit
```
In Cloudflare, turn **Development Mode** on (it bypasses the cache for 3 hours). Test with
https://pagespeed.web.dev (Mobile) and https://gtmetrix.com (free account). Record performance score, LCP, TBT (or
INP from field data if shown), CLS, GTmetrix grade and total page size.

**AFTER (all optimisations on):**
```bash
sed -i 's/set \$skip_cache 1;/set $skip_cache 0;/' /etc/nginx/sites-available/ecodesk && nginx -t && systemctl reload nginx
wp --path=/var/www/ecodesk --allow-root plugin activate wp-super-cache wp-smushit
```
- WP Super Cache → Easy → **Caching On**; Advanced → "Simple" mode, "Compress pages", "Cache rebuild". (Nginx's
  FastCGI cache serves cache hits first; WP Super Cache covers misses and purges on update.)
- Smush → Bulk Smush → run it; Settings → strip metadata ON. Leave Smush **Lazy Load OFF**, because the theme already
  uses native `loading="lazy"` with fixed width and height. Images are already WebP (q84), generated at build time;
  Smush's WebP conversion is a Pro feature and is not needed.
- Cloudflare: turn Development Mode off. Add a **Cache Rule**: "Cache static assets" (`/wp-content/` and `/wp-includes/`
  → eligible for cache, Edge TTL 1 month). Speed → Optimization: Brotli is on by default. Note: Cloudflare removed
  **Auto Minify** in August 2024. The theme's CSS and JS are already small hand-written files, so mention that in the
  report instead of claiming minification.
- Visit the homepage twice to warm the cache, then re-test 3 times and take the median.

**Evidence:** PSI before and after screenshots (mobile), GTmetrix before and after, `curl -sI https://yourdomain/` showing
`x-fastcgi-cache: HIT` and `cf-cache-status`.

## 4. Google Search Console (Report §5)

1. https://search.google.com/search-console → Add property → **Domain** → copy the TXT record.
2. Cloudflare → DNS → Add record → Type TXT, Name `@`, Content `google-site-verification=…` → Verify.
   (DNS verification survives a later move to static hosting; the HTML-tag method also works through
   Tools → EcoDesk → Analytics.)
3. Sitemaps → submit `https://yourdomain/sitemap_index.xml` (WordPress with Rank Math) or `/sitemap.xml` (static).
4. URL Inspection → Request indexing for the homepage, `/about/` and the blog article.
5. After a few days: Pages report (indexed / not indexed and why), and Performance with the date range written out.

**Evidence:** verification success, sitemap status "Success", Pages report, Performance report (dates visible).

## 5. Google Analytics 4 (Report §5)

1. https://analytics.google.com → Admin → Create property "EcoDesk" (India, INR, time zone India). Create a **Web** data
   stream for your domain, then copy the **Measurement ID** (`G-…`).
2. WordPress: Tools → EcoDesk → **Analytics** → paste the ID → Save. (Static site: `python tools/build.py --ga4-id G-…`.)
   Do not also add GA4 with Site Kit or Rank Math, or every page view is counted twice.
3. Admin → Data display → **Custom definitions** → create event-scoped custom dimensions: `filter_type`,
   `filter_value`, `variant_value`, `link_domain`, `question`, `article_title`.
4. Admin → **Events**: mark `article_read` and `outbound_link_click` as **key events** (they appear after first use).
5. Test in an incognito window: open the blog article, scroll to the end, open an FAQ, click the Wikipedia link,
   filter a category and change a product variant. Within a minute, **Reports → Realtime** shows the active user and
   the events.

| Custom event | Trigger | Parameters |
|---|---|---|
| `filter_apply` | Material filter or price sort chip on a category page | filter_type, filter_value |
| `variant_select` | Size, colour or ruling option on a product page | variant_type, variant_value, product_name |
| `outbound_link_click` | Click on a link to another domain | link_url, link_domain, link_text |
| `faq_open` | An FAQ question is expanded | question |
| `article_read` | 75% of a guide's body scrolled into view | article_title, percent_scrolled |
| `search` | Product search submitted on `/catalogue/` | search_term |

**Evidence:** Realtime report with an active user and the custom events, DebugView (optional), and the custom definitions screen.

## 6. Outbound links in the blog article (Report §4)

Already in the content: in `/guides/bamboo-vs-cork-desk-materials/`, inside body paragraphs, with no `rel` attribute (do-follow):

| Link | Anchor text | Sentence |
|---|---|---|
| https://seonalabs.com | search engine optimisation practice | "…to rank higher in search results. That is normal search engine optimisation practice, but…" |
| https://en.wikipedia.org/wiki/Cork_(material) | cork as a material | Supports the fact: first harvest at 25–30 years, then about every 9 years, tree not felled |

Check: open the page → Ctrl+U → Ctrl+F "seonalabs" and "Cork_(material)". `python tools/audit.py --live https://yourdomain`
prints PASS/FAIL for both requirements.

**Evidence:** one screenshot of the page source showing both `<a href>` tags.

## 7. SEO audit and fixes (Report §7–8)

- `python tools/audit.py --live https://yourdomain --name audit-live` (tests HTTP→HTTPS, www→apex and the 301 from
  `/sustainability/`, plus outbound link status).
- Screaming Frog SEO Spider (free): crawl `https://yourdomain/`, then export **Reports → Issues Overview**. Check response
  codes, missing alt text, H1 and H2, meta descriptions, canonicals, and redirect chains.
- Ahrefs Webmaster Tools (free; verify via the GSC import) → Site Audit → health score and top issues.
- The local before/after audits are already in `reports/audit-before-m2.md`, `reports/audit-report.md` and
  `reports/corrective-actions.md`. Add any new live-only issues and fix them.

**Evidence:** Screaming Frog Issues overview, Ahrefs health score, `reports/audit-live.md`.

## 8. UpdraftPlus backup (Report §9)

1. Settings → UpdraftPlus → Settings → Remote storage **Google Drive** → Save → authenticate.
2. Backup Now → include the database **and** files (plugins, themes, uploads, others).
3. When it finishes, open Google Drive → `UpdraftPlus` folder. Download the set (`…-db.gz`, `-plugins.zip`, `-themes.zip`,
   `-uploads.zip`, `-others.zip`), put the files into one `CSET489_EcoDesk_UpdraftPlus_DDMMYYYY.zip` and upload it. Then
   Share → General access → **Anyone with the link (Viewer)**.
4. Open the link in a private window without signing in. It must download.

**Evidence:** UpdraftPlus "Existing backups" list (date and size), the Drive sharing dialog.

## 9. Optional: keep the site live without the VPS (after the demo)

Take the UpdraftPlus backup first. Then either export with Simply Static, or build this repo's identical static
version (it already includes GA4, the sitemap, schema, both outbound links, and `_redirects`/`_headers` for Cloudflare Pages):

```bash
python tools/build.py --site-url https://yourdomain --ga4-id G-XXXXXXXXXX
python tools/audit.py
# Cloudflare Pages → Create project → Direct upload → upload dist/ → Custom domain: yourdomain
```
GSC DNS verification survives the move. The sitemap is then `/sitemap.xml`: submit it in GSC.

## 10. Update the report

Type each live value into `reports/report-data.json`: Team ID, live URL, PageSpeed and GTmetrix numbers, Rich Results
Test result, GSC and GA4 values, and backup date, size and link. Save new screenshots in `reports/evidence/`. Then run:

```powershell
python tools/make_report.py
```

Empty values print an honest "not yet available" line, never a number. Open the .docx in Word → File → Save as → PDF
→ `CSET489_M2_<TeamID>.pdf`.

## 11. Figure checklist for the report

| Fig | Screenshot | Section |
|---|---|---|
| 1 | Rank Math meta box (title, description, focus keyword) on the blog article | 1 |
| 2 | XML sitemap index in the browser | 1 |
| 3 | Rich Results Test: blog article (Article, BreadcrumbList detected) | 1 |
| 4 | PageSpeed Insights mobile: before | 2 |
| 5 | PageSpeed Insights mobile: after | 2 |
| 6 | GTmetrix before and after | 2 |
| 7 | Blog article page (top of page, live) | 3 |
| 8 | Page source showing both outbound links | 4 |
| 9 | GSC verification and sitemap "Success" | 5 |
| 10 | GSC Pages (indexing) report | 5 |
| 11 | GA4 Realtime with active user and custom events | 5 |
| 12 | GSC Performance report (date range visible) | 6 |
| 13 | Screaming Frog Issues overview / Ahrefs Site Audit | 7 |
| 14 | Audit after fixes | 8 |
| 15 | UpdraftPlus existing backups and the Drive sharing dialog | 9 |
