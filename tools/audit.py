#!/usr/bin/env python3
"""Technical + on-page SEO audit and before/after crawl comparison for the EcoDesk prototype.

Crawls the built site (from the dist/ folder, or a live URL with --live) starting at the
homepage, and writes reports/audit-report.md and reports/audit-results.json.

  BEFORE crawl: follows every internal link (including ?filter_/?sort= links) and ignores
                robots.txt, canonical tags and meta robots - i.e. how the catalogue would
                behave with no crawl controls.
  AFTER crawl:  obeys robots.txt (Google-style wildcards, longest match wins), meta robots
                and canonical tags.

Every issue is tagged with a severity (error / warning / info) and a category, so the
report can be used directly as the Milestone II audit table:

  Technical    status codes, canonicals, sitemap hygiene, robots, redirects, orphans, lang
  On-page      titles, meta descriptions, H1, heading hierarchy, focus keyword placement
  Content      thin content, short articles, keyword density
  Structured   JSON-LD parsing, Product/Offer/BreadcrumbList/Article checks
  Links        broken internal links, redirects in internal links, outbound link quality
  Images       alt attributes, explicit width/height (layout shift)
  Mobile       viewport meta
  Social       Open Graph tags
  Analytics    GA4 tag present
  Compliance   "Transactions are disabled" notice (project rule)

    python tools/audit.py                                  # audit dist/
    python tools/audit.py --live https://ecodesk.online    # audit the deployed site
    python tools/audit.py --live https://ecodesk.online --check-external
"""
import argparse
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from collections import defaultdict, deque
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse, urlunparse

ROOT = Path(__file__).resolve().parent.parent
NOTICE = "Transactions are disabled"
SKIP_EXT = (".xml", ".txt", ".svg", ".webp", ".png", ".jpg", ".jpeg", ".pdf", ".zip")
UA = "EcoDesk-SEO-Audit/1.1 (academic project crawler)"
AUTHORITY_HOSTS = ("wikipedia.org", ".gov", ".gov.in", ".nic.in", ".edu", ".ac.in", ".ac.uk", "who.int", "un.org",
                   "unep.org", "europa.eu", "developers.google.com", "schema.org", "w3.org")
GENERIC_ANCHORS = {"click here", "here", "read more", "this", "link", "more", "website"}
STOPWORDS = {"a", "an", "the", "for", "of", "to", "in", "and", "with", "on", "is", "what"}


# ---------------------------------------------------------------- fetching
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Fetcher:
    def __init__(self, site_url, dist=None, live=False):
        self.site = site_url.rstrip("/")
        p = urlparse(self.site)
        self.origin, self.base = f"{p.scheme}://{p.netloc}", p.path.rstrip("/")
        self.dist, self.live = dist, live
        self.hops = {}      # url -> [(status, location), ...] when the URL redirects
        self.cache = {}
        self.opener = urllib.request.build_opener(_NoRedirect)
        self.redirect_rules = self._load_redirects() if not live else {}

    def _load_redirects(self):
        """Cloudflare Pages / Netlify `_redirects` file in dist/, so local audits see the same redirects."""
        rules, f = {}, self.dist / "_redirects" if self.dist else None
        if f and f.is_file():
            for line in f.read_text(encoding="utf-8").splitlines():
                parts = line.split("#", 1)[0].split()
                if len(parts) >= 2:
                    rules[parts[0]] = (parts[1], int(parts[2]) if len(parts) > 2 else 301)
        return rules

    def _raw_live(self, url):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with self.opener.open(req, timeout=20) as r:
                return r.status, r.read().decode("utf-8", "replace"), None
        except urllib.error.HTTPError as err:
            loc = err.headers.get("Location") if err.code in (301, 302, 303, 307, 308) else None
            return err.code, err.read().decode("utf-8", "replace"), loc
        except Exception as err:  # DNS, TLS (e.g. no certificate for www.*), timeout
            return 0, f"request failed: {err}", None

    def _raw_local(self, url):
        path = urlparse(url).path
        if self.base and path.startswith(self.base):
            path = path[len(self.base):]
        if path in self.redirect_rules:
            target, code = self.redirect_rules[path]
            return code, "", self.origin + self.base + target
        rel = path.lstrip("/")
        f = self.dist / rel
        if path.endswith("/") or f.is_dir():
            f = f / "index.html"
        if f.is_file():
            return 200, f.read_text(encoding="utf-8"), None
        return 404, (self.dist / "404.html").read_text(encoding="utf-8"), None

    def get(self, url):
        """Return (status, text) of the final response, recording any redirect hops in self.hops.
        Local mode mimics a static host: the query string is ignored."""
        if url in self.cache:
            return self.cache[url]
        hops, current = [], url
        for _ in range(6):
            status, text, loc = (self._raw_live if self.live else self._raw_local)(current)
            if not loc:
                break
            hops.append((status, urljoin(current, loc)))
            current = urljoin(current, loc)
        if hops:
            self.hops[url] = hops
        self.cache[url] = (status, text)
        return status, text

    def internal(self, url):
        p = urlparse(url)
        return f"{p.scheme}://{p.netloc}" == self.origin and p.path.startswith(self.base + "/")


def normalise(url):
    p = urlparse(url)
    return urlunparse((p.scheme, p.netloc, p.path, "", p.query, ""))


# ---------------------------------------------------------------- robots.txt
class Robots:
    def __init__(self, text):
        self.rules, self.sitemaps, active = [], [], False
        for raw in text.splitlines():
            line = raw.split("#", 1)[0].strip()
            if ":" not in line:
                continue
            key, val = (x.strip() for x in line.split(":", 1))
            key = key.lower()
            if key == "user-agent":
                active = val == "*"
            elif key == "sitemap":
                self.sitemaps.append(val)
            elif active and key in ("allow", "disallow") and val:
                self.rules.append((key == "allow", val, self._regex(val)))

    @staticmethod
    def _regex(pattern):
        anchored = pattern.endswith("$")
        body = re.escape(pattern.rstrip("$")).replace(r"\*", ".*")
        return re.compile("^" + body + ("$" if anchored else ""))

    def allowed(self, url):
        p = urlparse(url)
        target = p.path + ("?" + p.query if p.query else "")
        best = None
        for allow, pat, rx in self.rules:
            if rx.match(target):
                key = (len(pat), allow)  # longest match wins; Allow wins ties
                if best is None or key > best[0]:
                    best = (key, allow, pat)
        return (True, None) if best is None else (best[1], best[2])


# ---------------------------------------------------------------- HTML parsing
class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.meta, self.robots, self.canonical = "", None, None, None
        self.viewport, self.lang, self.og, self.ga4 = None, None, {}, False
        self.h1, self.links, self.images, self.jsonld = [], [], [], []
        self.anchors, self.headings, self.paragraphs = [], [], []
        self.crumbs, self.text_main, self.notice = [], [], False
        self._stack, self._cap, self._buf = [], None, []
        self._in_crumb = self._in_main = self._in_notice = self._in_article = 0
        self._crumb_item = None
        self._a_open = []      # anchors currently open (dicts)
        self._h_open = None    # [level, [text]]
        self._p_open = None    # [text] while inside <p> in <main>
        self.visible_price = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class", "") or ""
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "meta" and a.get("name") == "description":
            self.meta = a.get("content", "")
        elif tag == "meta" and a.get("name") == "robots":
            self.robots = a.get("content", "")
        elif tag == "meta" and a.get("name") == "viewport":
            self.viewport = a.get("content", "")
        elif tag == "meta" and (a.get("property") or "").startswith("og:"):
            self.og[a["property"]] = a.get("content", "")
        elif tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        elif tag == "script" and "googletagmanager.com/gtag/js?id=G-" in (a.get("src") or ""):
            self.ga4 = True
        elif tag == "a" and a.get("href") is not None:
            self.links.append((a["href"], a.get("rel", "") or ""))
            ctx = "p" if self._p_open is not None else ("li" if "li" in self._stack else "other")
            anchor = {"href": a["href"], "rel": a.get("rel", "") or "", "text": "", "in_main": bool(self._in_main),
                      "in_article": bool(self._in_article), "context": ctx}
            self.anchors.append(anchor)
            self._a_open.append(anchor)
            if self._in_crumb:
                self._crumb_item = [a["href"], ""]
        elif tag == "img":
            self.images.append((a.get("src"), a.get("alt"), a.get("width"), a.get("height")))
        elif tag == "script" and a.get("type") == "application/ld+json":
            self._cap, self._buf = "jsonld", []
        elif tag == "title":
            self._cap, self._buf = "title", []
        elif tag == "h1":
            self._cap, self._buf = "h1", []
        elif tag == "span" and "data-price" in a and self.visible_price is None:
            self._cap, self._buf = "price", []
        elif tag == "span" and a.get("aria-current") == "page" and self._in_crumb:
            self._crumb_item = [None, ""]
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6") and self._in_main:
            self._h_open = [int(tag[1]), []]
        if tag == "p" and self._in_main:
            self._p_open = []
        if tag == "nav" and "breadcrumb" in cls:
            self._in_crumb += 1
        if tag == "main":
            self._in_main += 1
        if tag == "article":
            self._in_article += 1
        if tag == "div" and "notice" in cls.split():
            self._in_notice += 1
        if tag not in ("meta", "link", "img", "br", "input", "hr", "source"):
            self._stack.append(tag)

    def handle_endtag(self, tag):
        if self._cap and tag in ("script", "title", "h1", "span"):
            text = "".join(self._buf).strip()
            if self._cap == "jsonld" and tag == "script":
                self.jsonld.append(text)
            elif self._cap == "title" and tag == "title":
                self.title = text
            elif self._cap == "h1" and tag == "h1":
                self.h1.append(text)
            elif self._cap == "price" and tag == "span":
                self.visible_price = text
            if (self._cap, tag) in (("jsonld", "script"), ("title", "title"), ("h1", "h1"), ("price", "span")):
                self._cap = None
        if tag == "a" and self._a_open:
            done = self._a_open.pop()
            done["text"] = " ".join(done["text"].split())
        if self._h_open and tag == f"h{self._h_open[0]}":
            self.headings.append((self._h_open[0], " ".join("".join(self._h_open[1]).split())))
            self._h_open = None
        if tag == "p" and self._p_open is not None:
            self.paragraphs.append(" ".join("".join(self._p_open).split()))
            self._p_open = None
        if self._crumb_item is not None and tag in ("a", "span"):
            self.crumbs.append(tuple(self._crumb_item))
            self._crumb_item = None
        if tag == "nav" and self._in_crumb:
            self._in_crumb -= 1
        if tag == "main" and self._in_main:
            self._in_main -= 1
        if tag == "article" and self._in_article:
            self._in_article -= 1
        if tag == "div" and self._in_notice:
            self._in_notice -= 1
        if tag in self._stack:
            while self._stack and self._stack.pop() != tag:
                pass

    def handle_data(self, data):
        if self._cap:
            self._buf.append(data)
        if self._crumb_item is not None:
            self._crumb_item[1] += data
        for anchor in self._a_open:
            anchor["text"] += data
        if self._h_open:
            self._h_open[1].append(data)
        if self._p_open is not None:
            self._p_open.append(data)
        if self._in_main and (not self._stack or self._stack[-1] not in ("script", "style")):
            self.text_main.append(data)
        if self._in_notice and NOTICE in data:
            self.notice = True


def parse(html_text):
    p = PageParser()
    p.feed(html_text)
    return p


def read_sitemap(fetcher, url, depth=0):
    """URLs from a sitemap, following sitemap indexes (WordPress, Rank Math, Yoast)."""
    xml = fetcher.get(url)[1]
    locs = re.findall(r"<loc>\s*(.*?)\s*</loc>", xml)
    if "<sitemapindex" in xml and depth < 2:
        return [u for child in locs for u in read_sitemap(fetcher, child, depth + 1)]
    return [normalise(u) for u in locs if not u.endswith(SKIP_EXT)]


# ---------------------------------------------------------------- text metrics
def norm_text(text):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower().replace("-", " ")).split())


def kw_tokens(keyword):
    return [t for t in norm_text(keyword).split() if t not in STOPWORDS]


def kw_in(field, keyword):
    """All significant keyword tokens appear in the field (plural-tolerant)."""
    words = set()
    for w in norm_text(field or "").split():
        words.update({w, w.rstrip("s")})
    return all(t in words or t.rstrip("s") in words for t in kw_tokens(keyword))


def kw_count(text, keyword):
    tokens = norm_text(keyword).split()
    if not tokens:
        return 0
    rx = re.compile(r"\b" + r"\s+".join(re.escape(t.rstrip("s")) + r"s?" for t in tokens) + r"\b")
    return len(rx.findall(norm_text(text)))


def syllables(word):
    word = word.lower()
    groups = re.findall(r"[aeiouy]+", word)
    n = len(groups)
    if word.endswith("e") and not word.endswith(("le", "ee")) and n > 1:
        n -= 1
    return max(n, 1)


def flesch(paragraphs):
    text = " ".join(paragraphs)
    words = re.findall(r"[A-Za-z]+", text)
    sentences = max(len(re.findall(r"[.!?]+(\s|$)", text)), 1)
    if len(words) < 30:
        return None
    syl = sum(syllables(w) for w in words)
    return round(206.835 - 1.015 * (len(words) / sentences) - 84.6 * (syl / len(words)), 1)


def is_authority(host):
    host = host.lower()
    return any(host == h.lstrip(".") or host.endswith(h if h.startswith(".") else "." + h) or host == h for h in AUTHORITY_HOSTS)


# ---------------------------------------------------------------- crawling
def crawl(fetcher, start, obey_controls, robots):
    pages, blocked, depth = {}, {}, {start: 0}
    queue, seen = deque([start]), {start}
    while queue:
        url = queue.popleft()
        if obey_controls:
            ok, rule = robots.allowed(url)
            if not ok:
                blocked[url] = rule
                continue
        status, body = fetcher.get(url)
        doc = parse(body)
        # Duplicate signal = same <title> and H1 (robust on CMSs whose HTML varies per request).
        key = hashlib.sha1(f"{doc.title}|{'|'.join(doc.h1)}".encode()).hexdigest()[:12]
        pages[url] = {"status": status, "doc": doc, "hash": key, "depth": depth[url], "bytes": len(body.encode("utf-8"))}
        if status != 200:
            continue
        robots_meta = (doc.robots or "").lower()
        if obey_controls and "nofollow" in robots_meta:
            continue
        for href, rel in doc.links:
            target = normalise(urljoin(url, href))
            if not fetcher.internal(target) or target in seen:
                continue
            if target.endswith(SKIP_EXT) or "/wp-admin/" in target or "/wp-json/" in target:
                continue
            seen.add(target)
            depth[target] = depth[url] + 1
            queue.append(target)
    return pages, blocked


def indexable(url, page, obey_controls):
    if page["status"] != 200:
        return False, f"HTTP {page['status']}"
    if not obey_controls:
        return True, "no controls applied"
    doc = page["doc"]
    if "noindex" in (doc.robots or "").lower():
        return False, "meta robots noindex"
    if doc.canonical and normalise(doc.canonical) != url:
        return False, f"canonicalised to {doc.canonical}"
    return True, "indexable"


# ---------------------------------------------------------------- checks
def check_jsonld(url, doc, add, fetcher, schema_log):
    types = []
    for raw in doc.jsonld:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as err:
            add("error", "Structured data", url, f"JSON-LD does not parse: {err}")
            continue
        nodes = data.get("@graph", [data])
        for n in nodes:
            t = n.get("@type")
            types.append(t)
            if t == "Product":
                for f in ("name", "image", "offers", "sku", "brand", "description"):
                    if not n.get(f):
                        add("error", "Structured data", url, f"Product missing '{f}'")
                o = n.get("offers", {})
                need = ["priceCurrency", "availability"] + (["lowPrice", "highPrice"] if o.get("@type") == "AggregateOffer" else ["price"])
                for f in need:
                    if not o.get(f):
                        add("error", "Structured data", url, f"Offer missing '{f}'")
                shown = re.sub(r"[^\d]", "", doc.visible_price or "")
                ld_price = str(o.get("price") or o.get("lowPrice") or o.get("highPrice") or "")
                if shown and shown not in (str(o.get("price")), str(o.get("lowPrice")), str(o.get("highPrice"))):
                    add("error", "Structured data", url, f"Visible price {doc.visible_price} does not match structured data {ld_price}")
                if not (n.get("aggregateRating") or n.get("review")):
                    add("info", "Structured data", url, "Product has no review/aggregateRating (intentional: no fabricated ratings)")
                schema_log.append({"url": url, "type": "Product", "name": n.get("name"), "sku": n.get("sku"),
                                   "offer": o.get("@type"), "price": ld_price, "availability": o.get("availability", "").rsplit("/", 1)[-1]})
            if t == "Article":
                for f in ("headline", "image", "datePublished", "author", "publisher"):
                    if not n.get(f):
                        add("error", "Structured data", url, f"Article missing '{f}'")
                if len(n.get("headline", "")) > 110:
                    add("warning", "Structured data", url, "Article headline longer than 110 characters")
            if t == "BreadcrumbList":
                items = n.get("itemListElement", [])
                if [i.get("position") for i in items] != list(range(1, len(items) + 1)):
                    add("error", "Structured data", url, "BreadcrumbList positions are not sequential")
                if items and normalise(items[-1].get("item", "")) != url:
                    add("error", "Structured data", url, "Last breadcrumb item is not the page URL")
                visible = [c[1].strip() for c in doc.crumbs]
                if visible != [i.get("name") for i in items]:
                    add("error", "Structured data", url, f"Visible breadcrumb {visible} differs from BreadcrumbList")
                for i in items[:-1]:
                    if fetcher.get(i["item"])[0] != 200:
                        add("error", "Structured data", url, f"Breadcrumb target {i['item']} is not 200")
    return types


def keyword_map(data):
    """URL path -> focus keyword, from the same catalogue the site is built from."""
    m = {"/": data["home"]["keyword"]}
    for c in data["categories"]:
        m[f"/categories/{c['slug']}/"] = c["keyword"]
    for p in data["products"]:
        m[f"/products/{p['slug']}/"] = p["keyword"]
    for g in data["guides"]:
        m[f"/guides/{g['slug']}/"] = g["keyword"]
    about = data.get("about", {})
    if about.get("keyword"):
        m[f"/{about.get('slug', 'sustainability')}/"] = about["keyword"]
    hub = data.get("guides_hub", {})
    if hub.get("keyword"):
        m["/guides/"] = hub["keyword"]
    return m


def check_external(url):
    """Status of an outbound URL: HEAD first, GET if the server refuses HEAD."""
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status
        except urllib.error.HTTPError as err:
            if method == "GET" or err.code not in (403, 405, 501):
                return err.code
        except Exception as err:  # DNS, TLS, timeout
            if method == "GET":
                return f"failed ({err.__class__.__name__})"
    return None


def audit(args):
    data = json.loads(Path(args.data).read_text(encoding="utf-8"))
    site_url = (args.live or args.site_url or data["site"]["site_url"]).rstrip("/")
    fetcher = Fetcher(site_url, dist=Path(args.dist), live=bool(args.live))
    start = site_url + "/"
    robots = Robots(fetcher.get(start + "robots.txt")[1])
    sitemap = read_sitemap(fetcher, robots.sitemaps[0] if robots.sitemaps else start + "sitemap.xml")
    kw_by_path = keyword_map(data)
    req_out = data["site"].get("required_outbound") or {}

    before, _ = crawl(fetcher, start, False, robots)
    after, blocked = crawl(fetcher, start, True, robots)
    # In the AFTER crawl, parameter URLs are never fetched, so collect them from the BEFORE set
    # to show which rule blocks each one.
    for url in before:
        if url not in after and url not in blocked:
            ok, rule = robots.allowed(url)
            if not ok:
                blocked[url] = rule

    def summarise(pages, obey):
        rows, groups = [], defaultdict(list)
        for url, pg in sorted(pages.items()):
            ok, why = indexable(url, pg, obey)
            rows.append({"url": url, "status": pg["status"], "indexable": ok, "reason": why, "depth": pg["depth"]})
            if ok:
                groups[pg["hash"]].append(url)
        dupes = [g for g in groups.values() if len(g) > 1]
        return rows, dupes

    before_rows, before_dupes = summarise(before, False)
    after_rows, after_dupes = summarise(after, True)

    issues, schema_log, page_rows, outbound = [], [], [], []

    def add(sev, cat, url, msg):
        issues.append((sev, url, msg, cat))

    titles, metas = defaultdict(list), defaultdict(list)
    inbound = defaultdict(set)
    redirect_links = set()
    ga4_pages = 0
    for url, pg in after.items():
        doc = pg["doc"]
        if pg["status"] != 200:
            continue
        ga4_pages += doc.ga4
        for href in sorted({h for h, _ in doc.links if not h.startswith("#")}):
            t = normalise(urljoin(url, href))
            if fetcher.internal(t):
                inbound[t.split("?")[0]].add(url)
                if not t.endswith(SKIP_EXT):
                    status = fetcher.get(t)[0]
                    if t in fetcher.hops and (url, t) not in redirect_links:
                        redirect_links.add((url, t))
                        hops = fetcher.hops[t]
                        add("warning", "Links", url, f"Internal link points to a redirect: {href} -> {hops[-1][1]} ({len(hops)} hop{'s' if len(hops) > 1 else ''})")
                    if status != 200:
                        add("error", "Links", url, f"Broken internal link: {href} (HTTP {status})")
        if not doc.notice:
            add("error", "Compliance", url, "'Transactions are disabled' notice missing")
        if not doc.viewport or "width=device-width" not in doc.viewport:
            add("error", "Mobile", url, "Missing responsive viewport meta tag")
        is_idx, _ = indexable(url, pg, True)
        if not is_idx:
            continue
        path = url[len(site_url):] or "/"
        titles[doc.title].append(url)
        metas[doc.meta].append(url)
        if not doc.lang:
            add("warning", "Technical", url, "<html> has no lang attribute")
        if not doc.title:
            add("error", "On-page", url, "Missing <title>")
        elif len(doc.title) > 60:
            add("warning", "On-page", url, f"Title is {len(doc.title)} chars (> 60): {doc.title}")
        if not doc.meta:
            add("error", "On-page", url, "Missing meta description")
        elif not 70 <= len(doc.meta) <= 160:
            add("warning", "On-page", url, f"Meta description is {len(doc.meta)} chars (aim for 70-160)")
        if len(doc.h1) != 1:
            add("error", "On-page", url, f"{len(doc.h1)} H1 elements (expected 1)")
        last = 0
        for level, text in doc.headings:
            if last and level > last + 1:
                add("warning", "On-page", url, f"Heading level skipped: H{last} -> H{level} ('{text[:50]}')")
                break
            last = level
        if not doc.canonical:
            add("error", "Technical", url, "Missing canonical tag")
        if url not in sitemap:
            add("error", "Technical", url, "Indexable page missing from sitemap.xml")
        for prop in ("og:title", "og:description", "og:image", "og:url"):
            if not doc.og.get(prop):
                add("warning", "Social", url, f"Missing Open Graph tag {prop}")
        for src, alt, w, h in doc.images:
            if alt is None:
                add("error", "Images", url, f"Image without alt attribute: {src}")
            if not (w and h):
                add("warning", "Images", url, f"Image without width/height (layout shift risk): {src}")
        if site_url.startswith("https://"):
            for href, _ in doc.links:
                if href.startswith("http://"):
                    add("warning", "Technical", url, f"Insecure http:// link or resource: {href}")
        types = check_jsonld(url, doc, add, fetcher, schema_log)
        main_text = " ".join(doc.text_main)
        words = len(main_text.split())
        if words < 250:
            add("warning", "Content", url, f"Thin content: {words} words in <main>")
        if "Article" in types and words < 600:
            add("warning", "Content", url, f"Article is short for an in-depth guide: {words} words (aim for 600+)")
        # Focus keyword placement, density and readability
        kw = kw_by_path.get(path, "")
        # Count per text node so a phrase never spans two separate elements (e.g. a card tag + a label).
        occ = sum(kw_count(chunk, kw) for chunk in doc.text_main) if kw else 0
        density = round(100 * occ * max(len(kw.split()), 1) / max(words, 1), 2) if kw else 0
        if kw:
            if not kw_in(doc.title, kw):
                add("warning", "On-page", url, f"Focus keyword '{kw}' not in <title>")
            if not kw_in(" ".join(doc.h1), kw):
                add("warning", "On-page", url, f"Focus keyword '{kw}' not in H1")
            if not kw_in(doc.meta, kw):
                add("info", "On-page", url, f"Focus keyword '{kw}' not in meta description")
            if occ == 0:
                add("warning", "Content", url, f"Focus keyword '{kw}' never appears in the page body")
            elif density > 3:
                add("warning", "Content", url, f"Focus keyword density {density}% (> 3%: reads as keyword stuffing)")
        # Links inside <main>
        internal_main = {normalise(urljoin(url, a["href"])) for a in doc.anchors
                         if a["in_main"] and not a["href"].startswith("#") and fetcher.internal(normalise(urljoin(url, a["href"])))}
        for a in doc.anchors:
            host = urlparse(a["href"]).netloc
            if not a["href"].startswith(("http://", "https://")) or fetcher.internal(normalise(a["href"])):
                continue
            if not a["in_main"] or host.endswith(("search.google.com", "validator.schema.org")):
                continue
            rel = {r.lower() for r in a["rel"].split()}
            row = {"page": url, "href": a["href"], "host": host, "anchor": a["text"], "anchor_words": len(a["text"].split()),
                   "rel": a["rel"] or "(none)", "dofollow": not rel & {"nofollow", "sponsored", "ugc"},
                   "context": a["context"], "authority": is_authority(host), "status": None}
            if args.check_external or args.live:
                row["status"] = check_external(a["href"])
                if not isinstance(row["status"], int) or row["status"] >= 400:
                    add("warning" if row["status"] in (403, 429) else "error", "Links", url,
                        f"Outbound link returned {row['status']}: {a['href']}")
            if not a["text"] or a["text"].lower() in GENERIC_ANCHORS or a["text"].startswith(("http", "www.")):
                add("warning", "Links", url, f"Outbound link has non-descriptive anchor text '{a['text']}': {a['href']}")
            outbound.append(row)
        page_rows.append({"url": url, "title": doc.title, "title_len": len(doc.title), "meta_len": len(doc.meta or ""),
                          "h1": doc.h1[0] if doc.h1 else "", "words": words, "depth": pg["depth"],
                          "schema": ", ".join(sorted({t for t in types if t})), "inbound": 0,
                          "keyword": kw, "kw_title": kw_in(doc.title, kw) if kw else None, "kw_h1": kw_in(" ".join(doc.h1), kw) if kw else None,
                          "kw_meta": kw_in(doc.meta, kw) if kw else None, "kw_count": occ, "kw_density": density,
                          "flesch": flesch(doc.paragraphs), "internal_links_main": len(internal_main - {url}),
                          "outbound_links": sum(1 for o in outbound if o["page"] == url), "kb": round(pg["bytes"] / 1024, 1),
                          "h2": sum(1 for lv, _ in doc.headings if lv == 2), "h3": sum(1 for lv, _ in doc.headings if lv == 3)})
    for t, urls in titles.items():
        if len(urls) > 1:
            add("error", "On-page", urls[0], f"Duplicate title shared by {len(urls)} pages")
    for m, urls in metas.items():
        if len(urls) > 1:
            add("error", "On-page", urls[0], f"Duplicate meta description shared by {len(urls)} pages")
    for row in page_rows:
        row["inbound"] = len(inbound[row["url"]] - {row["url"]})
    if not ga4_pages:
        add("warning", "Analytics", start, "No GA4 tag (gtag.js with a G- Measurement ID) found on any page")

    # Required outbound links in the blog article (Milestone II, Section 4)
    outbound_check = None
    if req_out.get("page"):
        page_url = site_url + req_out["page"]
        rows = [o for o in outbound if o["page"] == page_url]
        checks = []
        for dom in req_out.get("domains", []):
            hits = [o for o in rows if o["host"] == dom or o["host"].endswith("." + dom)]
            good = [o for o in hits if o["dofollow"] and o["context"] == "p" and 2 <= o["anchor_words"] <= 6]
            checks.append({"requirement": f"Do-follow link to {dom} in a body paragraph, 2-6 word anchor", "met": bool(good),
                           "evidence": good[0] if good else (hits[0] if hits else None)})
        if req_out.get("authority"):
            good = [o for o in rows if o["authority"] and o["dofollow"] and o["context"] == "p" and 2 <= o["anchor_words"] <= 6]
            checks.append({"requirement": "Do-follow link to an authority source in a body paragraph, 2-6 word anchor",
                           "met": bool(good), "evidence": good[0] if good else None})
        for c in checks:
            if not c["met"]:
                add("error", "Links", page_url, f"Required outbound link missing: {c['requirement']}")
        outbound_check = {"page": page_url, "checks": checks}

    # Sitemap hygiene and orphans
    for url in sitemap:
        pg = after.get(url)
        if pg is None:
            st = fetcher.get(url)[0]
            add("error", "Technical", url, f"Sitemap URL not reachable by crawling from the homepage (orphan, HTTP {st})")
            continue
        ok, why = indexable(url, pg, True)
        if not ok:
            add("error", "Technical", url, f"Sitemap lists a non-indexable URL ({why})")
        if "?" in url:
            add("error", "Technical", url, "Parameter URL in sitemap")
        if url in fetcher.hops:
            add("error", "Technical", url, "Sitemap lists a URL that redirects")
        if not (inbound[url] - {url}):
            add("error", "Technical", url, "Orphan page: no internal links point to it")
        if pg["depth"] > 3:
            add("warning", "Technical", url, f"Click depth {pg['depth']} (> 3)")

    # Redirect checks: HTTPS, www, legacy URLs
    redirect_rows = []
    host = urlparse(site_url).netloc
    probes_redirect = []
    if args.live:
        probes_redirect += [("HTTP -> HTTPS", f"http://{host}/")]
        if host.count(".") == 1:  # www only exists on a registered domain, not on *.vercel.app
            probes_redirect.append(("www -> apex", f"https://www.{host}/"))
    for src in sorted(fetcher.redirect_rules) if not args.live else []:
        probes_redirect.append(("Legacy URL", site_url + src))
    for label, src in probes_redirect + [("Legacy URL", site_url + p) for p in data["site"].get("redirects", {})]:
        if any(r["from"] == src for r in redirect_rows):
            continue
        fetcher.get(src)
        hops = fetcher.hops.get(src, [])
        redirect_rows.append({"check": label, "from": src, "hops": len(hops),
                              "chain": " -> ".join(f"{s} {u}" for s, u in hops) or "no redirect",
                              "final": hops[-1][1] if hops else src})
        if len(hops) > 1:
            add("warning", "Technical", src, f"Redirect chain with {len(hops)} hops: {redirect_rows[-1]['chain']}")
        if hops and hops[0][0] not in (301, 308):
            add("warning", "Technical", src, f"Redirect uses HTTP {hops[0][0]} instead of a permanent 301/308")

    # Spot-check the parameter policy table against robots.txt
    probes = [
        ("Sort", "/categories/desk-organization/?sort=price_asc"),
        ("Sort (orderby)", "/categories/desk-organization/?orderby=popularity"),
        ("Material filter", "/categories/desk-organization/?filter_material=bamboo"),
        ("Colour filter", "/categories/desk-mats-pads/?filter_color=natural"),
        ("Internal search", "/catalogue/?s=bamboo+tray"),
        ("WordPress search", "/?s=cork&post_type=product"),
        ("Search, 2nd param", "/catalogue/?page=1&s=cork"),
        ("Product variant", "/products/natural-cork-desk-mat/?size=medium"),
        ("Pagination", "/categories/desk-organization/page/2/"),
        ("Clean category", "/categories/desk-organization/"),
        ("Clean product", "/products/recycled-paper-a5-notebook/"),
        ("Cart (not built)", "/cart/"),
    ]
    probe_rows = []
    for label, path in probes:
        ok, rule = robots.allowed(site_url + path)
        probe_rows.append({"type": label, "url": path, "robots": "allowed" if ok else f"blocked by `{rule}`"})

    counts, by_cat = defaultdict(int), defaultdict(lambda: defaultdict(int))
    for sev, _, _, cat in issues:
        counts[sev] += 1
        by_cat[cat][sev] += 1
    result = {
        "site_url": site_url,
        "mode": "live" if args.live else f"local ({args.dist})",
        "sitemap_urls": sitemap,
        "before": {"crawled": len(before_rows), "indexable": sum(r["indexable"] for r in before_rows),
                   "parameter_urls": sum("?" in r["url"] for r in before_rows), "duplicate_groups": before_dupes, "rows": before_rows},
        "after": {"crawled": len(after_rows), "indexable": sum(r["indexable"] for r in after_rows), "blocked": blocked,
                  "duplicate_groups": after_dupes, "rows": after_rows},
        "pages": page_rows,
        "schema": schema_log,
        "outbound": outbound,
        "outbound_check": outbound_check,
        "redirects": redirect_rows,
        "ga4_pages": ga4_pages,
        "robots_probes": probe_rows,
        "issues": [{"severity": s, "category": c, "url": u, "message": m} for s, u, m, c in issues],
        "counts": dict(counts),
        "by_category": {c: dict(v) for c, v in sorted(by_cat.items())},
    }
    return result


# ---------------------------------------------------------------- report
def short(url, site):
    return url[len(site):] or "/" if url.startswith(site) else url


def cell(text):
    return str(text).replace("|", r"\|")


def yn(v):
    return "-" if v is None else ("Y" if v else "**N**")


def write_report(r, out_dir, name="audit-report"):
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name.replace('report', 'results')}.json").write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf-8")
    s = r["site_url"]
    b, a = r["before"], r["after"]
    L = ["# EcoDesk Technical & On-Page SEO Audit", "",
         f"- Site: `{s}`  ",
         f"- Crawl source: {r['mode']}  ",
         f"- Generated by `tools/audit.py` (reproducible: rebuild and rerun to regenerate).", "",
         "## 1. Crawl comparison: before vs after crawl controls", "",
         "BEFORE ignores robots.txt, canonical tags and meta robots (a catalogue with no crawl controls). "
         "AFTER obeys them, which is how the deployed prototype is configured.", "",
         "| Metric | Before | After |", "|---|---|---|",
         f"| URLs crawled (fetched) | {b['crawled']} | {a['crawled']} |",
         f"| Parameter URLs fetched | {b['parameter_urls']} | {sum('?' in x['url'] for x in a['rows'])} |",
         f"| URLs blocked by robots.txt | 0 | {len(a['blocked'])} |",
         f"| Indexable URLs | {b['indexable']} | {a['indexable']} |",
         f"| Duplicate-content groups among indexable URLs | {len(b['duplicate_groups'])} | {len(a['duplicate_groups'])} |",
         f"| URLs in sitemap.xml | - | {len(r['sitemap_urls'])} |", ""]
    if b["duplicate_groups"]:
        L += ["**Duplicate groups found in the BEFORE crawl** (same <title> and H1 served on several URLs):", ""]
        for g in b["duplicate_groups"]:
            L.append("- " + " = ".join(f"`{short(u, s)}`" for u in g))
        L.append("")
    L += ["### AFTER crawl: URL decisions", "", "| URL | Decision | Reason |", "|---|---|---|"]
    for row in a["rows"]:
        L.append(f"| `{short(row['url'], s)}` | {'Indexable' if row['indexable'] else 'Not indexed'} | {row['reason']} |")
    for url, rule in sorted(a["blocked"].items()):
        L.append(f"| `{short(url, s)}` | Blocked (not crawled) | robots.txt `{rule}` |")
    L += ["", "## 2. Parameter policy spot-check (robots.txt)", "", "| URL type | Example | robots.txt result |", "|---|---|---|"]
    for p in r["robots_probes"]:
        L.append(f"| {p['type']} | `{p['url']}` | {p['robots']} |")
    L += ["", "## 3. Indexable page inventory", "",
          "| URL | Title (chars) | Meta desc chars | Words | H2/H3 | Click depth | Inbound links | Schema types |", "|---|---|---|---|---|---|---|---|"]
    for p in sorted(r["pages"], key=lambda x: x["url"]):
        L.append(f"| `{short(p['url'], s)}` | {cell(p['title'])} ({p['title_len']}) | {p['meta_len']} | {p['words']} | {p['h2']}/{p['h3']} | {p['depth']} | {p['inbound']} | {p['schema']} |")
    L += ["", "## 4. On-page keyword, readability and link metrics", "",
          "Focus keyword = the keyword mapped to the page in `data/catalogue.json` (one keyword per page). "
          "Density = keyword words / words in `<main>`. Flesch = approximate Flesch Reading Ease of paragraph text "
          "(60-70 is plain English; higher is easier).", "",
          "| URL | Focus keyword | In title | In H1 | In meta | Uses | Density % | Flesch | Internal links in content | Outbound links | HTML KB |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for p in sorted(r["pages"], key=lambda x: x["url"]):
        L.append(f"| `{short(p['url'], s)}` | {cell(p['keyword'] or '-')} | {yn(p['kw_title'])} | {yn(p['kw_h1'])} | {yn(p['kw_meta'])} | "
                 f"{p['kw_count']} | {p['kw_density']} | {p['flesch'] if p['flesch'] is not None else '-'} | {p['internal_links_main']} | {p['outbound_links']} | {p['kb']} |")
    L += ["", "## 5. Outbound links", ""]
    if r["outbound"]:
        L += ["| Page | Link | Anchor text (words) | rel | Do-follow | In paragraph | Authority | HTTP |", "|---|---|---|---|---|---|---|---|"]
        for o in r["outbound"]:
            L.append(f"| `{short(o['page'], s)}` | {o['href']} | {cell(o['anchor'])} ({o['anchor_words']}) | {o['rel']} | "
                     f"{'Y' if o['dofollow'] else 'N'} | {'Y' if o['context'] == 'p' else 'N'} | {'Y' if o['authority'] else 'N'} | {o['status'] or 'not checked'} |")
    else:
        L.append("No outbound links in page content.")
    if r.get("outbound_check"):
        oc = r["outbound_check"]
        L += ["", f"**Required outbound links on `{short(oc['page'], s)}`:**", ""]
        for c in oc["checks"]:
            ev = c["evidence"]
            L.append(f"- {'PASS' if c['met'] else 'FAIL'}: {c['requirement']}" + (f" (found: [{ev['anchor']}]({ev['href']}), rel {ev['rel']})" if ev else ""))
    L += ["", "## 6. Redirect checks", ""]
    if r["redirects"]:
        L += ["| Check | From | Hops | Chain |", "|---|---|---|---|"]
        for d in r["redirects"]:
            L.append(f"| {d['check']} | `{d['from']}` | {d['hops']} | {cell(d['chain'])} |")
    else:
        L.append("No redirects configured or probed (run with `--live` to test HTTP->HTTPS and www->apex).")
    L += ["", "## 7. Product structured data", "", "| Product | SKU | Offer type | Price (INR) | Availability |", "|---|---|---|---|---|"]
    for p in r["schema"]:
        L.append(f"| {p['name']} | {p['sku']} | {p['offer']} | {p['price']} | {p['availability']} |")
    L += ["", "Local checks confirm the JSON-LD parses, required Product/Offer/Article fields are present, visible prices match "
          "the markup and visible breadcrumbs match BreadcrumbList. Confirm on the live URL with Google's Rich Results "
          "Test and the Schema.org Validator, and save screenshots as evidence.", "",
          "## 8. Issues", "",
          f"Errors: **{r['counts'].get('error', 0)}** · Warnings: **{r['counts'].get('warning', 0)}** · Info: {r['counts'].get('info', 0)} · "
          f"GA4 tag found on {r['ga4_pages']} page(s)", "",
          "| Category | Errors | Warnings | Info |", "|---|---|---|---|"]
    for cat, v in r["by_category"].items():
        L.append(f"| {cat} | {v.get('error', 0)} | {v.get('warning', 0)} | {v.get('info', 0)} |")
    L.append("")
    if r["issues"]:
        L += ["| Severity | Category | URL | Issue |", "|---|---|---|---|"]
        for i in sorted(r["issues"], key=lambda x: (["error", "warning", "info"].index(x["severity"]), x["category"])):
            L.append(f"| {i['severity']} | {i['category']} | `{short(i['url'], s)}` | {cell(i['message'])} |")
    else:
        L.append("No issues found.")
    (out_dir / f"{name}.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dist", default=str(ROOT / "dist"), help="built site folder (local mode)")
    ap.add_argument("--data", default=str(ROOT / "data" / "catalogue.json"), help="catalogue the site was built from")
    ap.add_argument("--site-url", help="URL the site was built for (default: catalogue.json site_url)")
    ap.add_argument("--live", metavar="URL", help="crawl a deployed site over HTTP instead of dist/")
    ap.add_argument("--check-external", action="store_true", help="request every outbound link (always on with --live)")
    ap.add_argument("--out", default=str(ROOT / "reports"))
    ap.add_argument("--name", default="audit-report", help="report file name without extension")
    args = ap.parse_args()
    r = audit(args)
    write_report(r, Path(args.out), args.name)
    b, a = r["before"], r["after"]
    print(f"BEFORE: {b['crawled']} crawled, {b['indexable']} indexable, {len(b['duplicate_groups'])} duplicate groups")
    print(f"AFTER : {a['crawled']} crawled, {a['indexable']} indexable, {len(a['blocked'])} blocked, {len(a['duplicate_groups'])} duplicate groups")
    print(f"Issues: {r['counts']}")
    for i in r["issues"]:
        if i["severity"] != "info":
            print(f"  [{i['severity']}] [{i['category']}] {i['url']}: {i['message']}")
    print(f"Report: {Path(args.out) / (args.name + '.md')}")
    return 1 if r["counts"].get("error") else 0


if __name__ == "__main__":
    sys.exit(main())
