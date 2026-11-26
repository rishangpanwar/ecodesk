#!/usr/bin/env python3
"""Static site generator for the EcoDesk e-commerce SEO prototype (SEO031).

Reads data/catalogue.json and src/assets/, writes a deployable static site to dist/:
clean directory URLs, canonical tags, Product/BreadcrumbList/ItemList/Article JSON-LD,
robots.txt and sitemap.xml. Standard library only.

    python tools/build.py                                   # https://ecodesk.online
    python tools/build.py --site-url http://localhost:8000  # local preview
    python tools/build.py --site-url https://user.github.io/ecodesk
    python tools/build.py --ga4-id G-XXXXXXXXXX             # add Google Analytics 4 (or set site.ga4_id)

If reports/audit-results.json exists (from tools/audit.py), its crawl comparison is
shown on the /project/ overview page, so the full sequence is build -> audit -> build.

Content can contain inline links written as [anchor text](target), where target is
product:slug, category:slug, guide:slug, page:/path/ or an absolute https:// URL.
External links are written without rel="nofollow" (they are editorial citations).
"""
import argparse
import datetime
import html
import json
import os
import re
import shutil
from pathlib import Path
from urllib.parse import quote, urlparse

ROOT = Path(__file__).resolve().parent.parent
e = html.escape

ICONS = {
    "leaf": '<path d="M5 19c0-8 6-14 15-14-1 9-6 14-13 14"/><path d="M5 20c3-4 6-7 10-9"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    "arrow": '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 8h.01"/>',
    "check": '<path d="m5 12 4.5 4.5L19 7"/>',
    "layers": '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 13 9 5 9-5"/>',
    "recycle": '<path d="M7 19H4.5a2 2 0 0 1-1.7-3l2.3-4"/><path d="M11 19h8.5a2 2 0 0 0 1.7-3l-1.6-2.8"/><path d="m14 16-3 3 3 3"/><path d="M8.3 7.6 10.3 4a2 2 0 0 1 3.4 0l2.1 3.6"/><path d="m4.4 9.7 2.9-2.2 1 3.5"/><path d="m16.8 10.9-1-3.5 3.5-.9"/>',
    "truck": '<path d="M3 6h11v10H3z"/><path d="M14 10h4l3 3v3h-7"/><circle cx="7" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/>',
    "shield": '<path d="M12 3 4.5 6v6c0 4.5 3.2 7.8 7.5 9 4.3-1.2 7.5-4.5 7.5-9V6z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    "book": '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
    "alert": '<path d="M12 3 2 20h20z"/><path d="M12 10v4"/><path d="M12 17h.01"/>',
    "box": '<path d="m3 7 9-4 9 4-9 4z"/><path d="M3 7v10l9 4 9-4V7"/><path d="M12 11v10"/>',
}


def icon(name, cls="icon"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def inr(n):
    return "₹" + f"{n:,}"


def jsonld(obj):
    # Escape "</" so JSON text can never close the script element early.
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False, indent=1).replace("</", "<\\/") + "</script>"


INTENT_PILL = {"Informational": "info", "Comparison": "comp", "Product": "prod"}
FONT_CSS = "https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&amp;display=swap"


def minify_css(css):
    """Conservative CSS minifier for the deployed copy: comments, whitespace, spaces around { } ; , and ;}."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    css = re.sub(r"\s*([{};,])\s*", r"\1", css)
    return css.replace(";}", "}").strip() + "\n"
# [anchor](target): the target may contain balanced parentheses, e.g. https://en.wikipedia.org/wiki/Cork_(material)
LINK_RX = re.compile(r"\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)")


def words(text):
    return len(re.findall(r"[A-Za-z0-9']+", text))


class Site:
    def __init__(self, data, site_url, out, ga4_id=None):
        self.d = data
        self.s = data["site"]
        self.ga4 = (ga4_id if ga4_id is not None else self.s.get("ga4_id", "")).strip()
        self.about_path = f"/{data['about'].get('slug', 'sustainability')}/"
        self.url = site_url.rstrip("/")
        self.base = urlparse(self.url).path.rstrip("/")
        self.out = out
        self.cats = {c["slug"]: c for c in data["categories"]}
        self.prods = {p["slug"]: p for p in data["products"]}
        self.guides = {g["slug"]: g for g in data["guides"]}
        self.updated = self.s["content_updated"]
        self.price_valid = f"{datetime.date.today().year + 1}-12-31"
        self.sitemap = []  # (path, image paths)
        self.pages = {}    # path -> schema types, for the project page test table

    # ---------- URL helpers ----------
    def href(self, path):
        return self.base + path

    def abs(self, path):
        return self.url + path

    def img(self, file):
        return f"/assets/img/{file}"

    @staticmethod
    def cat_path(slug):
        return f"/categories/{slug}/"

    @staticmethod
    def prod_path(slug):
        return f"/products/{slug}/"

    @staticmethod
    def guide_path(slug):
        return f"/guides/{slug}/"

    def cat_products(self, slug):
        return [p for p in self.d["products"] if p["category"] == slug]

    def target_path(self, kind, slug):
        return {"product": self.prod_path, "category": self.cat_path, "guide": self.guide_path}.get(kind, lambda s: s)(slug)

    def inline(self, text):
        """Escape text and turn [anchor](target) into links (internal kinds or absolute URLs)."""
        out, pos = [], 0
        for m in LINK_RX.finditer(text):
            out.append(e(text[pos:m.start()]))
            label, target = m.group(1), m.group(2)
            if target.startswith(("https://", "http://")):
                out.append(f'<a href="{e(target)}">{e(label)}</a>')
            else:
                kind, _, slug = target.partition(":")
                if kind not in ("product", "category", "guide", "page"):
                    raise ValueError(f"Unknown link target '{target}' in: {text[:60]}")
                if kind == "product" and slug not in self.prods or kind == "category" and slug not in self.cats \
                        or kind == "guide" and slug not in self.guides:
                    raise ValueError(f"Link to missing {kind} '{slug}'")
                out.append(f'<a href="{self.href(self.target_path(kind, slug))}">{e(label)}</a>')
            pos = m.end()
        out.append(e(text[pos:]))
        return "".join(out)

    @staticmethod
    def plain(text):
        """Text with link markup removed (for meta tags and structured data)."""
        return LINK_RX.sub(lambda m: m.group(1), text)

    def ga4_active(self):
        return bool(re.fullmatch(r"G-[A-Z0-9]{4,20}", self.ga4 or ""))

    def analytics(self):
        """GA4 tag (only when a Measurement ID is configured) and Search Console HTML-tag verification."""
        tags = []
        if self.s.get("gsc_verification"):
            tags.append(f'<meta name="google-site-verification" content="{e(self.s["gsc_verification"])}">')
        if self.ga4_active():
            tags.append(f'<script async src="https://www.googletagmanager.com/gtag/js?id={self.ga4}"></script>')
            tags.append("<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
                        f"gtag('js',new Date());gtag('config','{self.ga4}');</script>")
        return tags

    # ---------- shared fragments ----------
    def head(self, *, path, title, meta, robots, og_type, image, canonical):
        tags = [
            '<!doctype html>',
            f'<html lang="{self.s["lang"]}">',
            '<head>',
            '<meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            *self.analytics(),
            f'<title>{e(title)}</title>',
            f'<meta name="description" content="{e(meta)}">',
            f'<meta name="robots" content="{robots}">',
        ]
        if canonical:
            tags.append(f'<link rel="canonical" href="{self.abs(path)}">')
        tags += [
            f'<meta property="og:site_name" content="{e(self.s["name"])}">',
            f'<meta property="og:locale" content="{self.s["locale"]}">',
            f'<meta property="og:type" content="{og_type}">',
            f'<meta property="og:title" content="{e(title)}">',
            f'<meta property="og:description" content="{e(meta)}">',
            f'<meta property="og:url" content="{self.abs(path)}">',
        ]
        if image:
            tags.append(f'<meta property="og:image" content="{self.abs(self.img(image))}">')
        tags += [
            '<meta name="twitter:card" content="summary_large_image">',
            '<meta name="theme-color" content="#1f5c45">',
            f'<link rel="icon" href="{self.href("/assets/img/favicon.svg")}" type="image/svg+xml">',
            '<link rel="preconnect" href="https://fonts.googleapis.com">',
            '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
            # Heading font loaded without blocking the first paint (display=swap shows the fallback serif first).
            f'<link rel="preload" as="style" href="{FONT_CSS}" onload="this.onload=null;this.rel=\'stylesheet\'">',
            f'<noscript><link rel="stylesheet" href="{FONT_CSS}"></noscript>',
            f'<link rel="stylesheet" href="{self.href("/assets/css/style.css")}">',
            f'<script defer src="{self.href("/assets/js/main.js")}"></script>',
        ]
        return "\n".join(tags)

    def logo(self):
        return (f'<a class="logo" href="{self.href("/")}"><img src="{self.href("/assets/img/favicon.svg")}" alt="" width="34" height="34">'
                f'<span>EcoDesk<small>Sustainable desk goods</small></span></a>')

    def header(self, current):
        nav = [(c["name"], self.cat_path(c["slug"])) for c in self.d["categories"]]
        nav += [("Buying guides", "/guides/"), ("About us", self.about_path), ("All products", "/catalogue/")]
        here = ' aria-current="page"'  # kept outside the f-string so the script also runs on Python 3.9-3.11
        links = "".join(
            f'<a href="{self.href(p)}"{here if p == current else ""}>{e(n)}</a>' for n, p in nav
        )
        rest = self.s["notice"].split(". ", 1)[-1]
        return f"""<a class="skip" href="#main">Skip to content</a>
<div class="notice" role="note"><div class="wrap"><span><strong>Transactions are disabled.</strong> This is an academic SEO prototype. {e(rest)}</span> <a href="{self.href("/project/")}">About this project &rarr;</a></div></div>
<header class="site-header">
<div class="wrap header-main">
{self.logo()}
<form class="header-search" action="{self.href("/catalogue/")}" method="get" role="search">
<label class="sr" for="site-search">Search products</label>
<input id="site-search" type="search" name="s" placeholder="Search bamboo, cork, notebooks…" autocomplete="off">
<button type="submit" aria-label="Search">{icon("search")}</button>
</form>
<nav class="header-links" aria-label="Secondary"><a href="{self.href("/guides/")}">{icon("book")}Guides</a><a href="{self.href("/project/")}">{icon("layers")}Project</a></nav>
</div>
<nav class="wrap nav-row" aria-label="Main">{links}</nav>
</header>"""

    def footer(self):
        cats = "".join(f'<li><a href="{self.href(self.cat_path(c["slug"]))}">{e(c["h1"])}</a></li>' for c in self.d["categories"])
        guides = "".join(f'<li><a href="{self.href(self.guide_path(g["slug"]))}">{e(g["h1"])}</a></li>' for g in self.d["guides"])
        authors = ", ".join(a["name"] for a in self.s["authors"])
        return f"""<footer class="site-footer"><div class="wrap">
<div class="footer-grid">
<div class="footer-brand">{self.logo()}<p>{e(self.s["notice"])}</p></div>
<div><h2>Shop</h2><ul>{cats}<li><a href="{self.href("/catalogue/")}">All products</a></li></ul></div>
<div><h2>Learn</h2><ul>{guides}<li><a href="{self.href(self.about_path)}">About us &amp; our standards</a></li></ul></div>
<div><h2>Prototype</h2><ul><li><a href="{self.href("/project/")}">Project overview (SEO031)</a></li><li><a href="{self.href("/sitemap.xml")}">XML sitemap</a></li><li><a href="{self.href("/robots.txt")}">robots.txt</a></li></ul></div>
</div>
<div class="fine"><span>&copy; {datetime.date.today().year} EcoDesk prototype &middot; Built by {e(authors)} &middot; {e(self.s["organisation"])}</span><span>Content reviewed {self.updated}</span></div>
</div></footer>"""

    def breadcrumb(self, crumbs):
        items = []
        for i, (name, path) in enumerate(crumbs):
            if i == len(crumbs) - 1:
                items.append(f'<li><span aria-current="page">{e(name)}</span></li>')
            else:
                items.append(f'<li><a href="{self.href(path)}">{e(name)}</a></li>')
        return f'<nav class="breadcrumb" aria-label="Breadcrumb"><ol>{"".join(items)}</ol></nav>'

    def breadcrumb_ld(self, crumbs):
        return {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": n, "item": self.abs(p)} for i, (n, p) in enumerate(crumbs)
            ],
        }

    def org_ld(self):
        return {
            "@type": "Organization",
            "@id": self.abs("/#organization"),
            "name": self.s["name"],
            "url": self.abs("/"),
            "logo": self.abs(self.img("favicon.svg")),
            "description": self.s["notice"],
        }

    def write(self, path, *, title, meta, body, ld=None, robots="index, follow", og_type="website",
              image=None, canonical=True, current=None, in_sitemap=True, sitemap_images=(), wrap=True):
        main = f'<div class="wrap">\n{body}\n</div>' if wrap else body
        doc = "\n".join([
            self.head(path=path, title=title, meta=meta, robots=robots, og_type=og_type, image=image, canonical=canonical),
            jsonld({"@context": "https://schema.org", "@graph": ld}) if ld else "",
            "</head>",
            "<body>",
            self.header(current or path),
            f'<main id="main">\n{main}\n</main>',
            self.footer(),
            "</body>",
            "</html>",
        ])
        target = self.out / (path.strip("/") + "/index.html" if path.endswith("/") else path.strip("/"))
        if path == "/":
            target = self.out / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(doc + "\n", encoding="utf-8")
        self.pages[path] = sorted({n["@type"] for n in (ld or [])})
        if in_sitemap:
            self.sitemap.append((path, list(sitemap_images)))

    def picture(self, image, *, w=800, h=600, eager=False):
        loading = 'fetchpriority="high"' if eager else 'loading="lazy"'
        return (f'<img src="{self.href(self.img(image["file"]))}" alt="{e(image["alt"])}" '
                f'width="{image.get("w", w)}" height="{image.get("h", h)}" {loading} decoding="async">')

    def availability(self, p):
        if p["availability"] == "InStock":
            return '<span class="badge">In stock</span>'
        return '<span class="badge out">Out of stock</span>'

    def material_label(self, p):
        for val, label in self.cats[p["category"]]["filters"]["material"]:
            if val == p["material_key"]:
                return label
        return p["material_key"]

    def product_card(self, p, order=0, reason=None, heading="h3"):
        url = self.href(self.prod_path(p["slug"]))
        cat = self.cats[p["category"]]
        search = " ".join([p["name"], p["h1"], p["keyword"], p["material"], cat["name"], p["summary"]]).lower()
        text = f'<p class="reason">{e(reason)}</p>' if reason else f"<p>{e(p['summary'])}</p>"
        return f"""<li class="card" data-material="{p["material_key"]}" data-price="{p["price"]}" data-order="{order}" data-search-text="{e(search)}">
<div class="card-media">{self.picture(p["image"])}<span class="card-tag">{e(self.material_label(p))}</span></div>
<div class="card-body"><span class="card-cat">{e(cat["name"])}</span><{heading}><a href="{url}">{e(p["h1"])}</a></{heading}>{text}
<p class="price-row"><span class="price">{"From " if self.has_price_range(p) else ""}{inr(self.min_price(p))}</span>{self.availability(p)}</p></div></li>"""

    @staticmethod
    def variant_prices(p):
        v = p.get("variants")
        return [o[2] if len(o) > 2 else p["price"] for o in v["options"]] if v else [p["price"]]

    def has_price_range(self, p):
        return len(set(self.variant_prices(p))) > 1

    def min_price(self, p):
        return min(self.variant_prices(p))

    def faq_html(self, faq, heading="Frequently asked questions", hid=None):
        if not faq:
            return ""
        items = "".join(f"<details><summary>{e(q)}</summary><p>{self.inline(a)}</p></details>" for q, a in faq)
        idattr = f' id="{hid}" class="pdp-section"' if hid else ""
        return f"<h2{idattr}>{e(heading)}</h2>{items}"

    def block_html(self, s, level):
        """Heading + paragraphs + bullets + paragraphs after the list, at heading level 2 or 3."""
        out = [f"<h{level}>{e(s['h' + str(level)])}</h{level}>"] if s.get(f"h{level}") else []
        out += [f"<p>{self.inline(p)}</p>" for p in s.get("paragraphs", [])]
        if s.get("bullets"):
            out.append("<ul>" + "".join(f"<li>{self.inline(b)}</li>" for b in s["bullets"]) + "</ul>")
        out += [f"<p>{self.inline(p)}</p>" for p in s.get("after", [])]
        return out

    def sections_html(self, sections):
        out = []
        for s in sections:
            out += self.block_html(s, 2)
            for sub in s.get("subsections", []):
                out += self.block_html(sub, 3)
            if s.get("links"):
                links = [f'<a href="{self.href(self.target_path(kind, slug))}">{e(label)}</a>' for kind, slug, label in s["links"]]
                out.append('<p class="callout">See also: ' + " &middot; ".join(links) + "</p>")
        return "\n".join(out)

    def sources_html(self, sources):
        if not sources:
            return ""
        items = "".join(f'<li><a href="{e(url)}">{e(title)}</a>: {e(note)}</li>' for title, url, note in sources)
        return f'<h2>Sources and further reading</h2><ol class="sources">{items}</ol>'

    def trust_strip(self):
        items = [
            ("layers", "Materials disclosed", "Binders, blends and finishes listed"),
            ("recycle", "End-of-life guidance", "Care and disposal on every product"),
            ("shield", "No fake reviews", "No ratings until real ones exist"),
            ("lock", "Checkout disabled", "Prototype: nothing can be bought"),
        ]
        return '<div class="trust">' + "".join(
            f"<div>{icon(i)}<span><strong>{e(t)}</strong>{e(d)}</span></div>" for i, t, d in items) + "</div>"

    # ---------- pages ----------
    def build_home(self):
        h = self.d["home"]
        tiles = "".join(
            f"""<li class="tile">{self.picture(c["image"])}<div class="tile-body"><h3><a href="{self.href(self.cat_path(c["slug"]))}">{e(c["h1"])}</a></h3>
<p>{len(self.cat_products(c["slug"]))} products &middot; {e(", ".join(l for _, l in c["filters"]["material"]))}</p></div></li>"""
            for c in self.d["categories"]
        )
        picks = ["bamboo-multi-tier-organizer", "natural-cork-desk-mat", "recycled-paper-a5-notebook", "bamboo-cable-management-box",
                 "cork-wrist-rest", "recycled-wool-felt-desk-pad", "plantable-seed-ink-pens", "coconut-shell-desk-bowl"]
        prods = "".join(self.product_card(self.prods[s], i) for i, s in enumerate(picks))
        needs = ""
        for n in h["needs"]:
            rows = "".join(
                f'<li><a href="{self.href(self.prod_path(s))}"><img src="{self.href(self.img(self.prods[s]["image"]["file"]))}" alt="" width="64" height="48" loading="lazy">'
                f'<span>{e(self.prods[s]["h1"])}</span><small>{inr(self.min_price(self.prods[s]))}</small></a></li>' for s in n["products"])
            needs += f'<div class="need"><h3>{e(n["title"])}</h3><p class="persona">{e(n["text"])}</p><ul>{rows}</ul></div>'
        why = "".join(f'<div class="value">{icon(ic)}<h3>{e(t)}</h3><p>{e(d)}</p></div>' for ic, (t, d) in zip(("layers", "target", "recycle"), h["why"]))
        g = self.guides["bamboo-vs-cork-desk-materials"]
        planned = h["planned_collection"]
        body = f"""<section class="hero">
<div><span class="eyebrow">{icon("leaf")} For students &amp; home offices in India</span>
<h1>Sustainable desk accessories, made from <em>honest</em> materials</h1>
{"".join(f'<p class="lead">{e(p)}</p>' for p in h["intro"])}
<div class="actions"><a class="btn" href="{self.href(self.cat_path("desk-organization"))}">Shop desk organizers {icon("arrow")}</a><a class="btn btn-ghost" href="{self.href("/guides/")}">Read the buying guides</a></div></div>
<div class="hero-media">{self.picture(h["image"], eager=True)}<div class="hero-tag"><strong>{len(self.d["products"])} products, 3 collections</strong>Every page lists materials, care and end-of-life.</div></div>
</section>
{self.trust_strip()}
<section class="section"><div class="section-head"><div><span class="eyebrow">Collections</span><h2>Shop by collection</h2></div><a class="link-arrow" href="{self.href("/catalogue/")}">View all products {icon("arrow")}</a></div>
<ul class="tiles">{tiles}</ul></section>
<section class="section"><div class="section-head"><div><span class="eyebrow">Shop by need</span><h2>Start with what you are setting up</h2></div></div>
<div class="needs">{needs}</div></section>
<section class="section"><div class="section-head"><div><span class="eyebrow">Desk essentials</span><h2>Popular starting points</h2><p>Chosen to cover each collection, not ranked by sales.</p></div></div>
<ul class="grid">{prods}</ul></section>
<section class="section feature">
<div>{self.picture(g["image"])}</div>
<div><span class="eyebrow">{icon("book")} Buying guide</span><h2>{e(g["h1"])}</h2><p class="lead">{e(g["meta"])}</p>
<a class="btn" href="{self.href(self.guide_path(g["slug"]))}">Compare materials {icon("arrow")}</a></div>
</section>
<section class="section"><div class="section-head"><div><span class="eyebrow">Why EcoDesk</span><h2>Sustainability you can check</h2></div><a class="link-arrow" href="{self.href(self.about_path)}">About EcoDesk {icon("arrow")}</a></div>
<div class="values">{why}</div></section>
<section class="section planned-band"><span class="eyebrow">Coming next</span><h2>{e(planned["name"])}</h2>
<p class="muted">A fourth collection is planned. These products do not have pages yet, so they are not linked or listed in the sitemap.</p>
<ul>{"".join(f"<li>{e(i)}</li>" for i in planned["items"])}</ul></section>"""
        ld = [
            {"@type": "WebSite", "@id": self.abs("/#website"), "name": self.s["name"], "url": self.abs("/"),
             "inLanguage": self.s["lang"], "publisher": {"@id": self.abs("/#organization")}},
            self.org_ld(),
        ]
        self.write("/", title=h["title"], meta=h["meta"], body=body, ld=ld, image=h["image"]["file"],
                   sitemap_images=[self.img(h["image"]["file"])])

    def build_category(self, c):
        path = self.cat_path(c["slug"])
        crumbs = [("Home", "/"), (c["name"], path)]
        products = self.cat_products(c["slug"])
        chips = [f'<a class="chip" href="{self.href(path)}" data-filter="material" data-value="" rel="nofollow">All</a>']
        for val, label in c["filters"]["material"]:
            chips.append(f'<a class="chip" href="?filter_material={val}" data-filter="material" data-value="{val}" rel="nofollow">{e(label)}</a>')
        sorts = [
            f'<a class="chip" href="{self.href(path)}" data-filter="sort" data-value="" rel="nofollow">Featured</a>',
            '<a class="chip" href="?sort=price_asc" data-filter="sort" data-value="price_asc" rel="nofollow">Price ↑</a>',
            '<a class="chip" href="?sort=price_desc" data-filter="sort" data-value="price_desc" rel="nofollow">Price ↓</a>',
        ]
        others = "".join(
            f'<li><a href="{self.href(self.cat_path(o["slug"]))}">{e(o["h1"])}</a></li>' for o in self.d["categories"] if o["slug"] != c["slug"]
        )
        guide = self.guides[c["guide"]]
        planned = (f'<h2>Coming to this collection</h2><p class="muted">Planned products without pages yet (not linked, not in the sitemap):</p>'
                   f'<ul>{"".join(f"<li>{e(i)}</li>" for i in c["planned"])}</ul>') if c["planned"] else ""
        body = f"""{self.breadcrumb(crumbs)}
<section class="cat-hero">
<div><span class="eyebrow">{len(products)} products</span><h1>{e(c["h1"])}</h1>{"".join(f'<p class="lead">{e(p)}</p>' for p in c["intro"])}</div>
<div>{self.picture(c["image"], eager=True)}</div>
</section>
<div class="toolbar">
<nav class="filters" aria-label="Filter and sort products">
<div class="group"><span class="label">Material</span>{"".join(chips)}</div>
<div class="group"><span class="label">Sort</span>{"".join(sorts)}</div>
</nav>
<p class="result-count" data-result-count>{len(products)} products</p>
</div>
<h2 class="sr">Products in {e(c["name"])}</h2>
<ul class="grid" data-product-list>{"".join(self.product_card(p, i) for i, p in enumerate(products))}</ul>
<!-- Pagination placeholder: page 2+ would live at {path}page/2/ with a self-referencing canonical. -->
<nav class="pagination" aria-label="Pagination"><span aria-disabled="true">&larr; Previous</span><span class="current" aria-current="page">1</span><span aria-disabled="true">Next &rarr;</span></nav>
<div class="two-col">
<div class="prose">
{self.sections_html(c["sections"])}
{planned}
{self.faq_html(c["faq"])}
</div>
<aside class="aside-card"><span class="eyebrow">{icon("book")} Buying guide</span><h2><a href="{self.href(self.guide_path(guide["slug"]))}">{e(guide["h1"])}</a></h2>
<p class="muted">{e(guide["meta"])}</p><h2>Other collections</h2><ul>{others}</ul></aside>
</div>"""
        ld = [
            self.breadcrumb_ld(crumbs),
            {
                "@type": "CollectionPage",
                "@id": self.abs(path) + "#webpage",
                "name": c["h1"],
                "description": c["meta"],
                "url": self.abs(path),
                "isPartOf": {"@id": self.abs("/#website")},
                "mainEntity": {
                    "@type": "ItemList",
                    "numberOfItems": len(products),
                    "itemListElement": [
                        {"@type": "ListItem", "position": i + 1, "url": self.abs(self.prod_path(p["slug"])), "name": p["h1"]}
                        for i, p in enumerate(products)
                    ],
                },
            },
        ]
        self.write(path, title=c["title"], meta=c["meta"], body=body, ld=ld, image=c["image"]["file"], current=path)

    def build_product(self, p):
        path = self.prod_path(p["slug"])
        c = self.cats[p["category"]]
        crumbs = [("Home", "/"), (c["name"], self.cat_path(c["slug"])), (p["h1"], path)]
        v = p.get("variants")
        variant_html = ""
        prices = self.variant_prices(p)
        if v:
            opts = []
            for i, opt in enumerate(v["options"]):
                val, label = opt[0], opt[1]
                price = opt[2] if len(opt) > 2 else p["price"]
                opts.append(
                    f'<label><input type="radio" name="{v["param"]}" value="{val}" data-price="{price}" '
                    f'data-default="{str(i == 0).lower()}"{" checked" if i == 0 else ""}>{e(label)}</label>'
                )
            variant_html = (f'<fieldset class="variants" data-variants="{v["param"]}"><legend>{e(v["name"])}</legend>'
                            f'<div class="variant-options">{"".join(opts)}</div></fieldset>')
        if p["availability"] != "InStock":
            alternatives = " or ".join(
                f'<a href="{self.href(self.prod_path(s))}">{e(self.prods[s]["h1"])}</a>' for s, _ in p["related"][:2]
            )
            stock_note = f'<p class="callout warn">This product is currently out of stock. The page stays live so you can still read the details; you may also like {alternatives}.</p>'
        else:
            stock_note = ""
        specs = "".join(f"<tr><th scope=\"row\">{e(k)}</th><td>{e(val)}</td></tr>" for k, val in p["specs"])
        facts = [("Material", p["material"].split(",")[0])]
        for k, val in p["specs"]:
            if k.startswith(("Dimensions", "Size", "Outer size", "Pages", "Pack", "Contents", "Lengths", "Shapes", "Diameter")) and len(facts) < 3:
                facts.append((k.split(" (")[0], val))
        facts_html = "".join(f"<li><strong>{e(val)}</strong>{e(k)}</li>" for k, val in facts)
        related = "".join(self.product_card(self.prods[s], i, reason=r) for i, (s, r) in enumerate(p["related"]))
        jump = [("overview", "Overview"), ("specifications", "Specifications"), ("care", "Care & lifecycle"), ("shipping", "Shipping")]
        if p.get("faq"):
            jump.append(("faq", "FAQ"))
        body = f"""{self.breadcrumb(crumbs)}
<div class="pdp">
<figure class="gallery" style="margin:0"><div class="gallery-main">{self.picture(p["image"], eager=True)}</div><figcaption>Product illustration. Colours and grain of natural materials vary.</figcaption></figure>
<div class="pdp-info">
<a class="pdp-cat" href="{self.href(self.cat_path(c["slug"]))}">{e(c["name"])}</a>
<h1>{e(p["h1"])}</h1>
<p class="lead">{e(p["summary"])}</p>
<ul class="facts">{facts_html}</ul>
<div class="buybox">
<div class="buybox-row"><span class="price" data-price>{inr(p["price"])}</span><span class="price-note">Indicative prototype price</span></div>
<div class="buybox-row">{self.availability(p)}<span class="sku">SKU {e(p["sku"])}</span></div>
{variant_html}
<button class="btn" type="button" disabled>{icon("lock")} Checkout disabled in this prototype</button>
<p class="disabled-note">{icon("info")}<span>{e(self.s["notice"])}</span></p>
<ul class="assurances"><li>{icon("truck")}Assumed dispatch within India in 3–5 working days</li><li>{icon("recycle")}Assumed plastic-free recycled cardboard packaging</li></ul>
</div>
{stock_note}
</div>
</div>
<nav class="jump" aria-label="On this page">{"".join(f'<a href="#{a}">{e(l)}</a>' for a, l in jump)}</nav>
<div class="two-col" style="margin-top:16px">
<div class="prose">
<h2 id="overview" class="pdp-section">Product overview</h2>
{"".join(f"<p>{e(x)}</p>" for x in p["description"])}
<h3>Best for</h3>
<ul>{"".join(f"<li>{e(x)}</li>" for x in p["use_cases"])}</ul>
<h2 id="specifications" class="pdp-section">Specifications</h2>
<div class="spec"><table><tbody>{specs}</tbody></table></div>
<h2 id="care" class="pdp-section">Materials, lifecycle &amp; care</h2>
<details open><summary>Circular lifecycle &amp; care guide</summary><ul>{"".join(f"<li>{e(x)}</li>" for x in p["lifecycle"])}</ul></details>
<h2 id="shipping" class="pdp-section">Shipping &amp; availability</h2>
<p>Prototype assumption: in-stock items would ship within India in 3 to 5 working days in recycled cardboard packaging without plastic fillers. No orders are taken on this site, and stock levels shown are illustrative.</p>
{self.faq_html(p.get("faq"), hid="faq")}
</div>
<aside class="aside-card"><span class="eyebrow">{icon("leaf")} Material note</span><h2>{e(p["material"])}</h2>
<p class="muted">{e(p["lifecycle"][0])}</p><p><a class="link-arrow" href="{self.href(self.guide_path(c["guide"]))}">{e(self.guides[c["guide"]]["h1"])} {icon("arrow")}</a></p></aside>
</div>
<section class="section"><div class="section-head"><div><span class="eyebrow">Pairs well with</span><h2>Related products</h2></div><a class="link-arrow" href="{self.href(self.cat_path(c["slug"]))}">Back to {e(c["h1"])} {icon("arrow")}</a></div>
<ul class="grid">{related}</ul></section>"""
        availability = "https://schema.org/" + p["availability"]
        if len(set(prices)) > 1:
            offers = {"@type": "AggregateOffer", "priceCurrency": self.s["currency"], "lowPrice": str(min(prices)),
                      "highPrice": str(max(prices)), "offerCount": len(v["options"]), "availability": availability,
                      "url": self.abs(path)}
        else:
            offers = {"@type": "Offer", "url": self.abs(path), "priceCurrency": self.s["currency"], "price": str(p["price"]),
                      "priceValidUntil": self.price_valid, "availability": availability,
                      "itemCondition": "https://schema.org/NewCondition", "seller": {"@id": self.abs("/#organization")}}
        ld = [
            self.breadcrumb_ld(crumbs),
            {
                "@type": "Product",
                "@id": self.abs(path) + "#product",
                "name": p["h1"],
                "description": p["summary"],
                "sku": p["sku"],
                "image": [self.abs(self.img(p["image"]["file"]))],
                "brand": {"@type": "Brand", "name": self.s["name"]},
                "material": p["material"],
                "category": c["name"],
                "url": self.abs(path),
                "offers": offers,
            },
            self.org_ld(),
        ]
        self.write(path, title=p["title"], meta=p["meta"], body=body, ld=ld, og_type="product", image=p["image"]["file"],
                   current=self.cat_path(c["slug"]), sitemap_images=[self.img(p["image"]["file"])])

    def build_guide(self, g):
        path = self.guide_path(g["slug"])
        crumbs = [("Home", "/"), ("Guides", "/guides/"), (g["h1"], path)]
        table = ""
        if g.get("table"):
            t = g["table"]
            head = "".join(f'<th scope="col">{e(h)}</th>' for h in t["head"])
            rows = "".join("<tr>" + f'<th scope="row">{e(r[0])}</th>' + "".join(f"<td>{e(x)}</td>" for x in r[1:]) + "</tr>" for r in t["rows"])
            table = f'<h2>Quick comparison</h2><div class="table-scroll"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
        authors = ", ".join(a["name"] for a in self.s["authors"])
        published, updated = g.get("published", "2026-10-20"), g.get("updated", self.updated)
        body_html = f"""{table}
{self.sections_html(g["sections"])}
{self.faq_html(g.get("faq"), "Common questions")}
{self.sources_html(g.get("sources"))}"""
        n_words = words(html.unescape(re.sub(r"<[^>]+>", " ", body_html))) + sum(words(p) for p in g["intro"])
        minutes = max(1, round(n_words / 220))
        body = f"""{self.breadcrumb(crumbs)}
<article>
<header class="article-head"><span class="eyebrow">{icon("book")} {e(g.get("type", "Buying guide"))}</span>
<h1>{e(g["h1"])}</h1>
{"".join(f'<p class="lead">{self.inline(p)}</p>' for p in g["intro"])}
<p class="byline"><span>By {e(authors)}</span><span>Published <time datetime="{published}">{published}</time></span><span>Updated <time datetime="{updated}">{updated}</time></span><span>{minutes} min read</span></p></header>
<div class="article-media">{self.picture(g["image"], eager=True)}</div>
<div class="article-body">
{body_html}
</div>
</article>"""
        article = {
            "@type": "Article",
            "@id": self.abs(path) + "#article",
            "headline": g["h1"],
            "description": g["meta"],
            "image": [self.abs(self.img(g["image"]["file"]))],
            "datePublished": published,
            "dateModified": updated,
            "inLanguage": self.s["lang"],
            "wordCount": n_words,
            "articleSection": g.get("type", "Buying guide"),
            "keywords": ", ".join([g["keyword"]] + g.get("secondary_keywords", [])),
            "author": [{"@type": "Person", "name": a["name"]} for a in self.s["authors"]],
            "publisher": {"@id": self.abs("/#organization")},
            "isPartOf": {"@id": self.abs("/#website")},
            "mainEntityOfPage": self.abs(path),
        }
        if g.get("sources"):
            article["citation"] = [{"@type": "CreativeWork", "name": t, "url": u} for t, u, _ in g["sources"]]
        ld = [self.breadcrumb_ld(crumbs), article, self.org_ld()]
        self.write(path, title=g["title"], meta=g["meta"], body=body, ld=ld, og_type="article", image=g["image"]["file"],
                   current="/guides/", sitemap_images=[self.img(g["image"]["file"])])

    def build_guides_index(self):
        hub = self.d.get("guides_hub", {})
        crumbs = [("Home", "/"), ("Guides", "/guides/")]
        cards = "".join(
            f"""<li class="card"><div class="card-media">{self.picture(g["image"])}</div><div class="card-body"><span class="card-cat">{e(g.get("type", "Buying guide"))}</span>
<h2 style="font-size:1.3rem;margin:0"><a href="{self.href(self.guide_path(g["slug"]))}" style="color:inherit;text-decoration:none">{e(g["h1"])}</a></h2><p>{e(g["meta"])}</p></div></li>"""
            for g in self.d["guides"])
        body = f"""{self.breadcrumb(crumbs)}
<header class="article-head"><span class="eyebrow">{icon("book")} Learn before you choose</span><h1>{e(hub.get("h1", "Sustainable Desk Buying Guides"))}</h1>
<p class="lead">{e(hub.get("lead", ""))}</p></header>
<ul class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr))">{cards}</ul>
<div class="prose section">
{self.sections_html(hub.get("sections", []))}
<p>Looking for something specific? Browse <a href="{self.href(self.cat_path("desk-organization"))}">eco-friendly desk organizers</a>, <a href="{self.href(self.cat_path("desk-mats-pads"))}">natural cork desk mats</a> or <a href="{self.href(self.cat_path("eco-stationery"))}">sustainable stationery</a>.</p>
</div>"""
        ld = [self.breadcrumb_ld(crumbs),
              {"@type": "CollectionPage", "@id": self.abs("/guides/#webpage"), "name": hub.get("h1"), "url": self.abs("/guides/"),
               "isPartOf": {"@id": self.abs("/#website")},
               "hasPart": [{"@id": self.abs(self.guide_path(g["slug"])) + "#article"} for g in self.d["guides"]]}]
        image = hub.get("image", {}).get("file")
        self.write("/guides/", title=hub.get("title", "Sustainable Desk Buying Guides | EcoDesk"), meta=hub.get("meta", ""),
                   body=body, ld=ld, image=image, sitemap_images=[self.img(image)] if image else ())

    def build_about(self):
        a = self.d["about"]
        path = self.about_path
        crumbs = [("Home", "/"), (a.get("crumb", "About us"), path)]
        secs = "".join(f"<h2>{e(h)}</h2>" + "".join(f"<p>{self.inline(p)}</p>" for p in ps) for h, ps in a["sections"])
        team = "".join(f"<li><strong>{e(m['name'])}</strong>: {e(m['role'])}</li>" for m in self.s["authors"])
        body = f"""{self.breadcrumb(crumbs)}
<article>
<header class="article-head"><span class="eyebrow">{icon("leaf")} About us</span><h1>{e(a["h1"])}</h1><p class="lead">{e(a.get("lead", a["meta"]))}</p></header>
<div class="article-media">{self.picture(self.d["home"]["image"], eager=True)}</div>
<div class="article-body">{secs}
<h2>The team</h2><ul>{team}</ul>
<h2>Explore the catalogue</h2><ul>{"".join(f'<li><a href="{self.href(self.cat_path(c["slug"]))}">{e(c["h1"])}</a></li>' for c in self.d["categories"])}</ul></div>
</article>"""
        ld = [self.breadcrumb_ld(crumbs),
              {"@type": "AboutPage", "@id": self.abs(path) + "#webpage", "name": a["h1"], "description": a["meta"], "url": self.abs(path),
               "isPartOf": {"@id": self.abs("/#website")}, "about": {"@id": self.abs("/#organization")}},
              dict(self.org_ld(), member=[{"@type": "Person", "name": m["name"], "jobTitle": m["role"]} for m in self.s["authors"]])]
        self.write(path, title=a["title"], meta=a["meta"], body=body, ld=ld, current=path, image=self.d["home"]["image"]["file"],
                   og_type="website")

    def build_catalogue(self):
        crumbs = [("Home", "/"), ("All products", "/catalogue/")]
        body = f"""{self.breadcrumb(crumbs)}
<h1>All Products</h1>
<p class="lead">Every product in the EcoDesk prototype on one page. Type a material or product name to filter the list.</p>
<form class="search-form" action="{self.href("/catalogue/")}" method="get" role="search" data-search>
<label class="sr" for="q">Search products</label><input id="q" type="search" name="s" placeholder="e.g. bamboo, cork, notebook">
<button class="btn" type="submit">{icon("search")} Search</button></form>
<p class="result-count" data-result-count style="margin-bottom:16px">{len(self.d["products"])} products</p>
<ul class="grid">{"".join(self.product_card(p, i) for i, p in enumerate(self.d["products"]))}</ul>"""
        # Utility page: crawlable for link discovery, but kept out of the index so it
        # cannot compete with the homepage and category pages for the same queries.
        self.write("/catalogue/", title="Search All Products | EcoDesk Catalogue",
                   meta="Search every product in the EcoDesk sustainable desk accessories prototype catalogue by name or material.",
                   body=body, ld=[self.breadcrumb_ld(crumbs)], robots="noindex, follow", in_sitemap=False)

    def build_project(self):
        pr = self.d["project"]
        results_file = ROOT / "reports" / "audit-results.json"
        audit = json.loads(results_file.read_text(encoding="utf-8")) if results_file.exists() else None
        n_prod = len(self.d["products"])
        planned_count = len(self.d["home"]["planned_collection"]["items"])

        toc = [("brief", "Brief"), ("personas", "Personas & journeys"), ("queries", "Query map"), ("architecture", "Catalogue architecture"),
               ("templates", "Templates"), ("urls", "URL & parameter policy"), ("schema", "Structured-data tests"),
               ("crawl", "Crawl comparison"), ("ethics", "Ethics & scope"), ("package", "Submission package"),
               ("m2", "Milestone II evidence")]
        authors = " &middot; ".join(f"{e(a['name'])} ({e(a['role'])})" for a in self.s["authors"])

        # Personas
        personas = ""
        for i, ps in enumerate(pr["personas"]):
            steps = "".join(
                f'<li><div><span class="stage">{e(stage)}</span><q>{e(q)}</q><a href="{self.href(path)}">{e(path)}</a></div></li>'
                for stage, q, path in ps["journey"])
            lists = "".join(f"<div><h4>{e(t)}</h4><ul>{''.join(f'<li>{e(x)}</li>' for x in ps[k])}</ul></div>"
                            for t, k in (("Goals", "goals"), ("Pain points", "pains"), ("Trust signals", "trust")))
            personas += f"""<article class="persona-card"><div class="persona-top"><span class="avatar{' alt' if i else ''}">{e(ps["name"][0])}</span>
<div><h3>{e(ps["name"])}, {ps["age"]}</h3><p>{e(ps["role"])} &middot; {e(ps["location"])} (fictional persona)</p></div></div>
<div class="persona-grid">{lists}<div><h4>Devices</h4><p style="margin:0">{e(ps["device"])}</p></div></div>
<ol class="journey">{steps}</ol></article>"""

        # Query map
        qrows = "".join(
            f'<tr><td>{e(q)}</td><td><span class="pill {INTENT_PILL.get(t.split(" ")[0], "")}">{e(t)}</span></td>'
            f'<td><a href="{self.href(p)}">{e(p)}</a></td><td>{e(who)}</td></tr>' for q, t, p, who in pr["query_map"])

        # Architecture
        arch = ""
        for c in self.d["categories"]:
            items = "".join(f'<li><a href="{self.href(self.prod_path(p["slug"]))}">{e(p["name"])}</a><span class="pill ok">Live</span></li>'
                            for p in self.cat_products(c["slug"]))
            arch += f'<div class="arch-col"><h3><a href="{self.href(self.cat_path(c["slug"]))}">{e(c["name"])}</a></h3><code>{self.cat_path(c["slug"])}</code><ul>{items}</ul></div>'
        pc = self.d["home"]["planned_collection"]
        arch += (f'<div class="arch-col planned"><h3>{e(pc["name"])}</h3><code>/categories/ergonomic-stands/ (not built)</code><ul>'
                 + "".join(f'<li><span>{e(i)}</span><span class="pill plan">Planned</span></li>' for i in pc["items"]) + "</ul></div>")

        # URL policy
        policy = [
            ("Category", "/categories/{slug}/", "Self", "Index", "Allowed", "Included"),
            ("Product", "/products/{slug}/", "Self", "Index", "Allowed", "Included"),
            ("Sort", "?sort=price_asc", "Clean category", "noindex (fallback)", "Disallow /*?*sort=", "Excluded"),
            ("Filter", "?filter_material=bamboo", "Clean category", "noindex (fallback)", "Disallow /*?*filter_", "Excluded"),
            ("Variant", "?size=medium", "Base product", "Index (canonicalised)", "Allowed", "Excluded"),
            ("Internal search", "/catalogue/?s=cork", "/catalogue/", "noindex, follow", "Disallow /*?s=", "Excluded"),
            ("Pagination (future)", "/page/2/", "Self", "Index", "Allowed", "Excluded"),
            ("Out of stock", "/products/plantable-seed-ink-pens/", "Self", "Index (HTTP 200)", "Allowed", "Included"),
        ]
        prow = "".join("<tr>" + f'<th scope="row">{e(r[0])}</th>' + "".join(f"<td><code>{e(x)}</code></td>" if i == 0 else f"<td>{e(x)}</td>" for i, x in enumerate(r[1:])) + "</tr>" for r in policy)

        # Structured-data tests
        srows = ""
        for path, types in self.pages.items():
            if not path.startswith(("/products/", "/categories/", "/guides/b", "/guides/e")) and path != "/":
                continue
            u = quote(self.abs(path), safe="")
            srows += (f'<tr><td><a href="{self.href(path)}">{e(path)}</a></td><td>{e(", ".join(types))}</td>'
                      f'<td><a href="https://search.google.com/test/rich-results?url={u}" rel="nofollow noopener" target="_blank">Rich Results Test</a> &middot; '
                      f'<a href="https://validator.schema.org/#url={u}" rel="nofollow noopener" target="_blank">Schema validator</a></td></tr>')
        schema_note = ""
        if audit:
            errs = [i for i in audit["issues"] if i["severity"] == "error"]
            schema_note = (f'<p class="callout">Local build check ({e(audit["mode"].split(" ")[0])} audit): <strong>{len(audit["schema"])} Product entities</strong> parsed, '
                           f'<strong>{len(errs)} errors</strong>. Visible price, breadcrumb and availability are compared with the markup on every build.</p>')

        # Crawl comparison
        if audit:
            b, a = audit["before"], audit["after"]
            crawl = f"""<div class="stats">
<div class="stat"><b>{b["crawled"]} &rarr; {a["crawled"]}</b><span>URLs fetched by a crawler</span></div>
<div class="stat"><b>{b["indexable"]} &rarr; {a["indexable"]}</b><span>Indexable URLs (after = sitemap)</span></div>
<div class="stat"><b>{len(b["duplicate_groups"])} &rarr; {len(a["duplicate_groups"])}</b><span>Duplicate-content groups</span></div>
<div class="stat"><b>{len(a["blocked"])}</b><span>Filter/sort URLs blocked by robots.txt</span></div>
</div>
<p class="muted" style="margin-top:14px"><strong>Before</strong> = the same site crawled while ignoring robots.txt, canonical and meta robots (a store without crawl controls). <strong>After</strong> = controls respected. Regenerate with <code>python tools/audit.py</code>; the full table is in <code>reports/audit-report.md</code>.</p>"""
        else:
            crawl = '<p class="callout">Run <code>python tools/audit.py</code> and rebuild to show the crawl comparison here.</p>'

        ethics = ["No ratings, reviews or review markup anywhere on the site",
                  "Prices labelled \"indicative prototype price\"; stock and shipping labelled as assumptions",
                  "No certification claims (FSC, organic, etc.) without a certificate",
                  "Material limits disclosed: PLA binders, polyester blends, plastic ink refills",
                  "\"Transactions are disabled\" notice on every page, checked by the audit",
                  "Structured data generated only from information visible on the page",
                  "Original copy and original illustrations; no supplier text or photos",
                  "Analytics limited to Google Analytics 4 (no advertising features), disclosed on the About Us page"]
        package = [
            ("Persona and journey sheet", "#personas"), ("Query map", "#queries"), ("Catalogue architecture", "#architecture"),
            ("URL / parameter policy", "#urls"), ("Working prototype", "/"), ("Category and product templates", "#templates"),
            ("Implemented sample pages", "#architecture"), ("Structured-data tests", "#schema"), ("Crawl comparison", "#crawl"),
            ("Report and demonstration", "#package")]

        body = f"""<section class="project-hero">
<span class="eyebrow">{icon("layers")} CSET489 Search Engine Optimization &middot; Project SEO031</span>
<h1>{e(pr["h1"])}</h1>
<p class="lead">EcoDesk is a fictional catalogue of sustainable desk accessories, built to show how a small store can be structured for shoppers and search engines. Discovery and decision support only: checkout and payment are out of scope and disabled.</p>
<ul class="meta-pills"><li>{e(self.s["organisation"])}</li><li>Supervisor: Dr. Amit Kumar</li><li>{authors}</li></ul>
<div class="actions"><a class="btn" href="{self.href("/")}">Open the prototype store {icon("arrow")}</a><a class="btn btn-ghost" href="#crawl">See the crawl comparison</a></div>
<ul class="toc">{"".join(f'<li><a href="#{a}">{e(l)}</a></li>' for a, l in toc)}</ul>
</section>
<div class="stats">
<div class="stat"><b>3 + 1</b><span>Categories live + planned</span></div>
<div class="stat"><b>{n_prod}</b><span>Product pages implemented ({n_prod + planned_count} designed)</span></div>
<div class="stat"><b>{len(self.sitemap)}</b><span>Canonical URLs in sitemap.xml</span></div>
<div class="stat"><b>2</b><span>Shopper personas mapped to queries</span></div>
</div>

<section class="section" id="brief"><div class="section-head"><div><span class="eyebrow">01 &middot; Brief</span><h2>The problem and the goal</h2></div></div>
<div class="brief"><div>{icon("alert")}<h3>Problem</h3><p>{e(pr["problem"])}</p></div><div>{icon("target")}<h3>Goal</h3><p>{e(pr["goal"])}</p></div></div>
<h3 style="margin-top:28px">How this prototype answers it</h3>
<ul class="answers">{"".join(f"<li>{icon('check')}<div><strong>{e(t)}</strong><span>{e(d)}</span></div></li>" for t, d in pr["answers"])}</ul></section>

<section class="section" id="personas"><div class="section-head"><div><span class="eyebrow">02 &middot; Personas &amp; journeys</span><h2>Two shoppers, four query stages each</h2><p>Informational &rarr; category &rarr; comparison &rarr; product, each mapped to the page that answers it.</p></div></div>
<div class="personas">{personas}</div></section>

<section class="section" id="queries"><div class="section-head"><div><span class="eyebrow">03 &middot; Query map</span><h2>One intent, one page</h2><p>Each query is assigned to exactly one page to avoid keyword cannibalisation.</p></div></div>
<div class="table-scroll"><table><thead><tr><th>Query</th><th>Intent</th><th>Answering page</th><th>Persona</th></tr></thead><tbody>{qrows}</tbody></table></div></section>

<section class="section" id="architecture"><div class="section-head"><div><span class="eyebrow">04 &middot; Catalogue architecture</span><h2>{n_prod + planned_count} products designed across 4 categories</h2>
<p>Home &rarr; Category &rarr; Product, with breadcrumbs, related-product links across categories, and planned items left unlinked until they exist.</p></div></div>
<div class="arch">{arch}</div></section>

<section class="section" id="templates"><div class="section-head"><div><span class="eyebrow">05 &middot; Templates</span><h2>Category and product templates</h2></div></div>
<div class="anatomy">
<div><h3>Category template</h3><ol><li>Breadcrumb (visible + BreadcrumbList)</li><li>H1 + unique intro for browsing intent</li><li>Material filter and price sort (crawl-controlled links)</li><li>Product grid with material, price and stock</li><li>Pagination placeholder</li><li>Buying advice, comparison H2s and FAQ</li><li>Guide and sibling-category links</li></ol>
<a class="link-arrow" href="{self.href(self.cat_path("desk-mats-pads"))}">Sample: Desk Mats &amp; Pads {icon("arrow")}</a></div>
<div><h3>Product template</h3><ol><li>Breadcrumb and category link</li><li>Descriptive H1 (material + item type)</li><li>Key facts, indicative price, stock, variants on one URL</li><li>Disabled checkout + prototype notice</li><li>Overview, use cases, specification table</li><li>Lifecycle &amp; care, shipping assumptions, FAQ</li><li>Related products with a stated reason</li></ol>
<a class="link-arrow" href="{self.href(self.prod_path("natural-cork-desk-mat"))}">Sample: Natural Cork Desk Mat {icon("arrow")}</a></div>
</div></section>

<section class="section" id="urls"><div class="section-head"><div><span class="eyebrow">06 &middot; URL &amp; parameter policy</span><h2>What is crawlable, and why</h2></div><a class="link-arrow" href="{self.href("/robots.txt")}">View robots.txt {icon("arrow")}</a></div>
<div class="table-scroll"><table><thead><tr><th>URL type</th><th>Example</th><th>Canonical</th><th>Indexing</th><th>robots.txt</th><th>Sitemap</th></tr></thead><tbody>{prow}</tbody></table></div>
<p class="muted" style="margin-top:12px">Filters only subset the same products, so they are blocked to save crawl budget; variants stay on one URL so pages do not compete; out-of-stock pages stay live with <code>OutOfStock</code> markup and alternatives.</p></section>

<section class="section" id="schema"><div class="section-head"><div><span class="eyebrow">07 &middot; Structured-data tests</span><h2>Product + BreadcrumbList, validated</h2><p>Rich-result eligibility is never guaranteed; validity and consistency with the visible page are the goal.</p></div></div>
{schema_note}
<div class="table-scroll"><table><thead><tr><th>Page</th><th>Schema types</th><th>Test on the live URL</th></tr></thead><tbody>{srows}</tbody></table></div></section>

<section class="section" id="crawl"><div class="section-head"><div><span class="eyebrow">08 &middot; Crawl comparison</span><h2>Before vs after crawl controls</h2></div></div>
{crawl}</section>

<section class="section" id="ethics"><div class="section-head"><div><span class="eyebrow">09 &middot; Ethics &amp; scope</span><h2>Truthful by design</h2></div></div>
<ul class="checklist">{"".join(f"<li>{icon('check')}<span>{e(x)}</span></li>" for x in ethics)}</ul></section>

<section class="section" id="package"><div class="section-head"><div><span class="eyebrow">10 &middot; Submission package</span><h2>Where each deliverable lives</h2><p>Repository documents: <code>docs/</code> (policy, maps, demo script) and <code>reports/</code> (audit).</p></div></div>
<ul class="checklist">{"".join(f'<li>{icon("check")}<a href="{a if a.startswith("#") else self.href(a)}">{e(t)}</a></li>' for t, a in package)}</ul></section>

{self.milestone2_html(audit)}"""
        self.write("/project/", title=pr["title"], meta=pr["meta"], body=body, ld=[self.org_ld()],
                   robots="noindex, follow", in_sitemap=False, current="/project/")

    def milestone2_html(self, audit):
        req = self.s.get("required_outbound", {})
        blog = next((g for g in self.d["guides"] if self.guide_path(g["slug"]) == req.get("page")), self.d["guides"][0])
        blog_path = self.guide_path(blog["slug"])
        outbound = [m for sec in blog["sections"] for blk in [sec] + sec.get("subsections", [])
                    for t in blk.get("paragraphs", []) + blk.get("after", []) for m in LINK_RX.findall(t) if m[1].startswith("http")]
        events = [("filter_apply", "Material filter or price sort chip clicked on a category page"),
                  ("variant_select", "Size, colour or ruling option chosen on a product page"),
                  ("outbound_link_click", "Click on a link to another website (e.g. the cited sources)"),
                  ("faq_open", "An FAQ question is expanded"),
                  ("article_read", "Reader scrolls past 75% of a guide (engaged reading)"),
                  ("search", "Product search submitted on the catalogue page")]
        ga = (f'<span class="pill ok">Active</span> Measurement ID <code>{e(self.ga4)}</code>' if self.ga4_active()
              else '<span class="pill plan">Ready</span> Set <code>site.ga4_id</code> or build with <code>--ga4-id</code>')
        rows = [
            ("In-depth blog article", f'<a href="{self.href(blog_path)}">{e(blog["h1"])}</a>, focus keyword <q>{e(blog["keyword"])}</q>'),
            ("Outbound links in the article", " &middot; ".join(f'<a href="{e(u)}">{e(t)}</a>' for t, u in outbound) + " (do-follow, in body paragraphs)"),
            ("About Us page", f'<a href="{self.href(self.about_path)}">{e(self.d["about"]["h1"])}</a>'),
            ("XML sitemap", f'<a href="{self.href("/sitemap.xml")}">/sitemap.xml</a> ({len(self.sitemap)} canonical URLs; WordPress: /sitemap_index.xml)'),
            ("Google Analytics 4", ga),
            ("Search Console", "Domain property verified by DNS TXT record in Cloudflare; sitemap submitted"),
        ]
        if audit:
            rows.append(("Latest audit", f'{audit["counts"].get("error", 0)} errors, {audit["counts"].get("warning", 0)} warnings '
                                         f'(<code>reports/audit-report.md</code>)'))
        table = "".join(f'<tr><th scope="row">{t}</th><td>{v}</td></tr>' for t, v in rows)
        ev = "".join(f"<tr><td><code>{n}</code></td><td>{e(d)}</td></tr>" for n, d in events)
        return f"""<section class="section" id="m2"><div class="section-head"><div><span class="eyebrow">11 &middot; Milestone II</span><h2>Implementation evidence</h2><p>Content, outbound links, analytics and audit, mapped to the Milestone II report.</p></div></div>
<div class="table-scroll"><table><tbody>{table}</tbody></table></div>
<h3 style="margin-top:24px">GA4 custom events</h3>
<div class="table-scroll"><table><thead><tr><th>Event name</th><th>Trigger</th></tr></thead><tbody>{ev}</tbody></table></div></section>"""

    def build_404(self):
        body = f"""<header class="article-head" style="padding-top:48px"><span class="eyebrow">Error 404</span><h1>Page not found</h1>
<p class="lead">The page you were looking for does not exist or has moved.</p>
<div class="actions" style="justify-content:center"><a class="btn" href="{self.href("/")}">Go to the homepage</a><a class="btn btn-ghost" href="{self.href("/catalogue/")}">Search products</a></div></header>
<ul class="tiles">{"".join(f'<li class="tile">{self.picture(c["image"])}<div class="tile-body"><h3><a href="{self.href(self.cat_path(c["slug"]))}">{e(c["h1"])}</a></h3></div></li>' for c in self.d["categories"])}</ul>"""
        self.write("/404.html", title="Page Not Found | EcoDesk", meta="This page could not be found on EcoDesk.",
                   body=body, robots="noindex, follow", canonical=False, in_sitemap=False)

    # ---------- crawl control files ----------
    def build_robots(self):
        b = self.base
        rules = f"""# robots.txt for {self.url} - EcoDesk e-commerce SEO prototype (SEO031)
# Note: crawlers only read robots.txt at the host root.
User-agent: *
Allow: {b}/

# Faceted navigation, sorting and internal search (crawl-budget containment)
Disallow: {b}/*?*sort=
Disallow: {b}/*?*orderby=
Disallow: {b}/*?*filter_
Disallow: {b}/*?*color=
Disallow: {b}/*?*material=
Disallow: {b}/*?s=
Disallow: {b}/*&s=

# Transactional paths do not exist in this catalogue-only prototype
Disallow: {b}/cart/
Disallow: {b}/checkout/
Disallow: {b}/my-account/

Sitemap: {self.abs("/sitemap.xml")}
"""
        (self.out / "robots.txt").write_text(rules, encoding="utf-8")

    def build_sitemap(self):
        rows = []
        for path, images in self.sitemap:
            imgs = "".join(f"<image:image><image:loc>{self.abs(i)}</image:loc></image:image>" for i in images)
            rows.append(f"  <url><loc>{self.abs(path)}</loc><lastmod>{self.updated}</lastmod>{imgs}</url>")
        xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
               'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' + "\n".join(rows) + "\n</urlset>\n")
        (self.out / "sitemap.xml").write_text(xml, encoding="utf-8")

    def build_host_files(self):
        """_redirects and _headers for Cloudflare Pages / Netlify (ignored by GitHub Pages)."""
        lines = ["# Permanent redirects for moved pages (Cloudflare Pages / Netlify format)"]
        lines += [f"{self.base}{src} {self.base}{dst} 301" for src, dst in self.s.get("redirects", {}).items()]
        (self.out / "_redirects").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (self.out / "_headers").write_text("""/*
  X-Content-Type-Options: nosniff
  X-Frame-Options: SAMEORIGIN
  Referrer-Policy: strict-origin-when-cross-origin
  Strict-Transport-Security: max-age=31536000
/assets/*
  Cache-Control: public, max-age=2592000
""", encoding="utf-8")

    def build(self):
        if self.out.exists():
            shutil.rmtree(self.out)
        shutil.copytree(ROOT / "src", self.out)
        css = self.out / "assets" / "css" / "style.css"
        css.write_text(minify_css(css.read_text(encoding="utf-8")), encoding="utf-8")
        self.build_home()
        for c in self.d["categories"]:
            self.build_category(c)
        for p in self.d["products"]:
            self.build_product(p)
        self.build_guides_index()
        for g in self.d["guides"]:
            self.build_guide(g)
        self.build_about()
        self.build_catalogue()
        self.build_404()
        self.build_project()  # last: lists the schema types of every page built above
        self.build_robots()
        self.build_sitemap()
        self.build_host_files()
        (self.out / ".nojekyll").write_text("", encoding="utf-8")  # GitHub Pages: serve files as-is
        host = urlparse(self.url).hostname or ""
        if host and not host.endswith("github.io") and host not in ("localhost", "127.0.0.1"):
            (self.out / "CNAME").write_text(host + "\n", encoding="utf-8")
        return len(list(self.out.rglob("*.html")))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # Hosting platforms: SITE_URL wins; on Vercel the production domain (*.vercel.app or your custom domain)
    # is used automatically, so canonicals and the sitemap always match the address the site is served from.
    vercel = os.environ.get("VERCEL_PROJECT_PRODUCTION_URL")
    env_url = os.environ.get("SITE_URL") or (f"https://{vercel}" if vercel else None)
    ap.add_argument("--site-url", default=env_url, help="absolute base URL used in canonicals, sitemap and JSON-LD "
                                                         "(default: $SITE_URL, Vercel's production domain, then site.site_url)")
    ap.add_argument("--out", default=str(ROOT / "dist"))
    ap.add_argument("--ga4-id", default=os.environ.get("GA4_ID"), help="GA4 Measurement ID (G-...); overrides site.ga4_id")
    args = ap.parse_args()
    data = json.loads((ROOT / "data" / "catalogue.json").read_text(encoding="utf-8"))
    site = Site(data, args.site_url or data["site"]["site_url"], Path(args.out), ga4_id=args.ga4_id or None)
    n = site.build()
    ga = f"GA4 {site.ga4}" if site.ga4_active() else "GA4 not configured"
    print(f"Built {n} HTML pages + robots.txt + sitemap.xml ({len(site.sitemap)} URLs) -> {site.out}  [{site.url}] ({ga})")


if __name__ == "__main__":
    main()
