# EcoDesk on WordPress + WooCommerce

The same EcoDesk prototype as the static site: same design, URLs, content, crawl rules and structured data. It is built as:

| Part | Folder / zip | What it does |
|---|---|---|
| **EcoDesk theme** | `ecodesk-theme/` → `dist/ecodesk-theme.zip` | Homepage, category, product, guide, project-overview and 404 templates (classic PHP theme with WooCommerce support) |
| **EcoDesk Core plugin** | `ecodesk-core/` → `dist/ecodesk-core.zip` | Catalogue mode (no cart or checkout), titles and meta descriptions, canonicals, meta robots, `robots.txt`, sitemap rules, Product/BreadcrumbList JSON-LD, and a one-click importer |
| **WooCommerce** | from wordpress.org | Products, categories, variants, filters and sorting |

Tested on WordPress 6 + WooCommerce + PHP 8.3 (version 1.0). The importer creates **3 categories, 12 products (19 variants), 14 images and 7 pages**. Version 1.1 (Milestone II) adds the in-depth blog article, the About Us page at `/about/` (with a 301 from `/sustainability/`), GA4 and Search Console settings, and richer Article schema. Its PHP passes a syntax check but has not yet been run on a WordPress install, so re-import on LocalWP or the VPS and run the audit before the demo. The live crawl audit reports **0 errors** (see `../reports/wordpress-test-audit.md`).

---

## Option A: try it on your laptop (LocalWP, about 10 minutes)

1. Install **Local** from https://localwp.com, then click **+ → Create a new site**. Name it `ecodesk` and choose the **Preferred** environment.
2. Open **WP Admin** for the site from Local.
3. Go to **Plugins → Add New**, search for **WooCommerce**, then click **Install → Activate**. Skip or close the setup wizard.
4. Go to **Plugins → Add New → Upload Plugin**, choose `wordpress/dist/ecodesk-core.zip`, then **Install → Activate**.
5. Go to **Appearance → Themes → Add New → Upload Theme**, choose `wordpress/dist/ecodesk-theme.zip`, then **Install → Activate**.
6. Go to **Tools → EcoDesk** and click **Import catalogue**. Wait about 30 seconds.
7. Open the site. Start with the project opening page at `/project/`, then the store at `/`.

## Option B: the real VPS (handbook setup: DigitalOcean + Cloudflare)

1. Create an **Ubuntu 24.04** droplet. In Cloudflare DNS, add `A @` and `A www` records pointing at its IP, set to **DNS only** while the Let's Encrypt certificate is issued.
2. From the project folder on your computer:
   ```bash
   python tools/package_wordpress.py
   scp -r deploy wordpress/dist root@SERVER_IP:/root/ecodesk/
   ssh root@SERVER_IP
   cd /root/ecodesk
   DOMAIN=yourdomain ADMIN_EMAIL=you@example.com bash deploy/install-wordpress.sh 2>&1 | tee install-log.txt
   ```
   This installs the LEMP stack (Nginx, MariaDB, PHP 8.3-FPM), sets up the firewall, creates the database with a random password, and gets a **Let's Encrypt** certificate with Certbot (auto-renewing). It then installs WordPress, WooCommerce, the EcoDesk plugin and theme, Rank Math, UpdraftPlus, WP Super Cache and Smush, and runs the importer. Keep `install-log.txt`: it is your SSH command log for the report, and the passwords are kept out of it (the admin password is in `/root/ecodesk-admin.txt`). To use a Cloudflare Origin CA certificate instead, add `SSL_MODE=origin-ca`.
3. In Cloudflare, switch both records to **Proxied** and set **SSL/TLS mode to Full (strict)**.
4. Log in at `https://yourdomain/wp-admin`, then follow [docs/milestone-2-runbook.md](../docs/milestone-2-runbook.md).

---

## URLs (same as the static site)

| Page | URL |
|---|---|
| Home | `/` |
| Category | `/categories/desk-organization/` |
| Product | `/products/natural-cork-desk-mat/` |
| Guides | `/guides/`, `/guides/bamboo-vs-cork-desk-materials/` |
| About Us | `/about/` (`/sustainability/` 301-redirects here) |
| Project overview (opening page, noindex) | `/project/` |
| All products / search (noindex) | `/catalogue/`, `/?s=cork&post_type=product` |
| robots.txt / sitemap | `/robots.txt`, `/wp-sitemap.xml` |

How WordPress handles the URL policy:
- **Filters and sorting** use WooCommerce's own parameters (`?filter_material=`, `?orderby=price`). They work, but `robots.txt` blocks them, the page gets `noindex, follow`, and the canonical tag points at the clean category URL.
- **Variants** are WooCommerce variable products shown as radio buttons on one URL. The price updates in place.
- **Cart, checkout and my-account** redirect to the homepage (302). Products can't be bought: WooCommerce rejects add-to-cart attempts.
- **The out-of-stock product** (seed pens) stays live with `OutOfStock` in its structured data.
- **The sitemap** lists only pages, products and categories. Cart, checkout, the shop page, the project page, user pages and tags are left out.

## Milestone II checklist (handbook)

| Handbook item | How to do it with this setup |
|---|---|
| SEO plugin (Rank Math/Yoast) | **Rank Math** is installed and activated by the script, and the importer already wrote each page's title, description and focus keyword into its fields. EcoDesk Core switches off Rank Math's own JSON-LD, so each page has one validated graph (Organization, WebSite, Article, Product, BreadcrumbList). It also keeps enforcing the noindex and canonical rules through Rank Math's filters. Keep **Nofollow External Links OFF**, and keep breadcrumbs off (the theme prints them). Full settings: runbook §2. |
| Caching / image optimisation | Nginx FastCGI cache (`deploy/nginx-wordpress.conf`) plus **WP Super Cache** and **Smush** (both installed by the script); images are already WebP. The before/after PageSpeed protocol is in runbook §3. |
| GSC + GA4 | Verify a **Domain** property in Google Search Console with a DNS TXT record in Cloudflare, and submit `/sitemap_index.xml`. Paste the GA4 Measurement ID in **Tools → EcoDesk → Analytics**; the theme then sends 6 custom events. Use only one GA4 method (not Site Kit as well). Report real numbers only. |
| Audit | Run `python tools/audit.py --live https://ecodesk.online`, then upload `reports/audit-results.json` in **Tools → EcoDesk** so the project page shows the live crawl comparison. Use Screaming Frog for the handbook audit as well. |
| UpdraftPlus backup | Activate **UpdraftPlus**, run **Backup Now** with database and files, download the archive and share the Google Drive link. |

## Updating content

Edit `data/catalogue.json`, run `python tools/package_wordpress.py`, upload the new `ecodesk-core.zip` (Plugins → Add New → Upload, replace current), then click **Tools → EcoDesk → Re-import**. Items are matched by slug and updated in place, not duplicated. Changes you make directly in the WordPress editor are overwritten by a re-import, so edit one place or the other.

## Troubleshooting

- **Pages return 404:** go to **Settings → Permalinks** and click **Save**. This flushes the rewrite rules.
- **Shop shows "coming soon":** go to **WooCommerce → Settings → Site visibility → Live**. The importer already sets this.
- **Images missing:** run `python tools/package_wordpress.py --images` (needs Chrome or Edge and Pillow), re-upload the plugin, then re-import.
- **Theme warning "works with EcoDesk Core":** activate the plugin.
