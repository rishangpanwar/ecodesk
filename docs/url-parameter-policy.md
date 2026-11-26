# URL, Parameter & Duplicate-Control Policy

How every URL type on EcoDesk is handled. `tools/audit.py` checks these rules on each build (see `reports/audit-report.md`).

## URL structure

| Page type | Pattern | Example |
|---|---|---|
| Homepage | `/` | `/` |
| Category | `/categories/{slug}/` | `/categories/desk-organization/` |
| Product | `/products/{slug}/` | `/products/recycled-paper-a5-notebook/` |
| Guide | `/guides/{slug}/` | `/guides/bamboo-vs-cork-desk-materials/` |
| About Us | `/about/` | `/sustainability/` → 301 → `/about/` (moved in Milestone II) |
| Catalogue search | `/catalogue/` (+ `?s=`) | utility page, `noindex, follow` |
| Project overview | `/project/` | evaluator page, `noindex, follow`, not in sitemap |

Rules: lowercase, hyphen-separated, trailing slash, no IDs or dates. Products sit under `/products/`, not under their category, so a product keeps one URL even if it moves to another category. Breadcrumbs carry the hierarchy instead.

## Parameter rules

| URL type | Example | Canonical | Meta robots | robots.txt | Sitemap |
|---|---|---|---|---|---|
| Sort | `?sort=price_asc`, `?orderby=` | clean category | `noindex, follow` (JS fallback) | `Disallow: /*?*sort=`, `/*?*orderby=` | excluded |
| Material / colour filter | `?filter_material=bamboo` | clean category | `noindex, follow` (JS fallback) | `Disallow: /*?*filter_` | excluded |
| Internal search | `/catalogue/?s=cork` | `/catalogue/` | `noindex, follow` | `Disallow: /*?s=`, `/*&s=` | excluded |
| Product variant | `?size=medium`, `?ruling=dot` | base product URL | index (canonicalised) | allowed | excluded |
| Pagination (future) | `/categories/x/page/2/` | self-referencing | index, follow | allowed | excluded |
| Out of stock product | `/products/plantable-seed-ink-pens/` | self | index, follow | allowed | included |
| Cart / checkout / account | `/cart/` etc. | n/a (do not exist) | n/a | disallowed | excluded |

### Why these choices

- **Filters and sorts are blocked in robots.txt.** They only reorder or subset the same 2 to 4 products, so they have no unique search value. Blocking them saves crawl budget. The static canonical tag already points to the clean category URL as a second layer.
- **robots.txt vs noindex.** A URL blocked in robots.txt is never fetched, so Google cannot see a `noindex` on it. robots.txt is the primary control here. The JS-injected `noindex` only matters if a parameter URL is reached some other way, for example from an external link.
- **Variants use one URL.** Size, colour and ruling are chosen with radio buttons on the product page. The query string only makes the selection shareable, and the canonical always points to the base product. This avoids several near-identical pages competing for the same query.
- **Pagination does not canonicalise to page 1.** Page 2 lists different products, so it must keep its own canonical. Pointing it at page 1 would hide those products from crawlers. With 2 to 4 products per category, there is currently only one page.
- **Out-of-stock products stay live (HTTP 200).** Structured data reports `https://schema.org/OutOfStock`, and the page links to alternatives. The URL and its links are kept for when the product returns. A page is removed (404/410, or a 301 to a close replacement) only if a product is discontinued permanently.
- **Sitemap = canonical, indexable, 200 URLs only.** It currently lists 20 URLs. The audit fails if a sitemap URL is non-indexable, has parameters or is an orphan.

## Faceted links in the HTML

Filter and sort chips are real `<a href="?filter_material=…" rel="nofollow">` links, so the site works without JavaScript. That is also why the BEFORE crawl in the audit finds 14 parameter URLs that duplicate the 3 category pages. In the AFTER crawl, robots.txt blocks all 14, and no duplicate groups remain.
