#!/usr/bin/env python3
"""Builds the CSET489 Milestone II report (Word .docx) in the exact template structure.

Inputs (all inside the repository):
  reports/report-data.json      team details and live-site measurements (fill after deploying)
  reports/audit-results.json    current audit (tools/audit.py)
  reports/audit-before-m2.json  baseline audit
  reports/evidence/fig-*.png    screenshots embedded as figures

    python tools/make_report.py                       # -> reports/CSET489_M2_Report.docx
    python tools/make_report.py --out reports/CSET489_M2_T07.docx

Values left empty in report-data.json are printed as an honest "not yet available" line,
never as a made-up number. Open the .docx in Word and use File > Save as > PDF to submit.
Needs: pip install python-docx
"""
import argparse
import json
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
REP = ROOT / "reports"
GREEN = RGBColor(0x1F, 0x5C, 0x45)
TOKEN = re.compile(r"(\*\*.+?\*\*|\[\[.+?\]\])")


# ----------------------------------------------------------------------------- helpers
class Report:
    def __init__(self):
        self.doc = Document()
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Mm(210), Mm(297)
        sec.left_margin = sec.right_margin = Mm(20)
        sec.top_margin = sec.bottom_margin = Mm(18)
        st = self.doc.styles
        st["Normal"].font.name = "Calibri"
        st["Normal"].font.size = Pt(11)
        st["Normal"].paragraph_format.space_after = Pt(4)
        st["Normal"].paragraph_format.line_spacing = 1.08
        for name, size, before, after in (("Heading 1", 15, 14, 6), ("Heading 2", 12, 10, 4)):
            s = st[name]
            s.font.name, s.font.size, s.font.bold, s.font.color.rgb = "Calibri", Pt(size), True, GREEN
            s.paragraph_format.space_before, s.paragraph_format.space_after = Pt(before), Pt(after)
            s.paragraph_format.keep_with_next = True
            rpr = s.element.get_or_add_rPr()
            fonts = rpr.find(qn("w:rFonts"))
            if fonts is None:
                fonts = OxmlElement("w:rFonts")
                rpr.append(fonts)
            for att in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                fonts.set(qn(att), "Calibri")
        self.figures = []
        self._footer(sec)

    def _footer(self, sec):
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = fp.add_run("CSET489 Mini-Project, Milestone II  |  Page ")
        r.font.size = Pt(8.5)
        for code in ("begin", None, "end"):
            rr = fp.add_run()
            rr.font.size = Pt(8.5)
            if code is None:
                instr = OxmlElement("w:instrText")
                instr.set(qn("xml:space"), "preserve")
                instr.text = "PAGE"
                rr._r.append(instr)
            else:
                fc = OxmlElement("w:fldChar")
                fc.set(qn("w:fldCharType"), code)
                rr._r.append(fc)

    @staticmethod
    def runs(par, text, size=None, italic=False):
        for part in TOKEN.split(str(text)):
            if not part:
                continue
            if part.startswith("**"):
                r = par.add_run(part[2:-2])
                r.bold = True
            elif part.startswith("[["):
                r = par.add_run("[" + part[2:-2] + "]")
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW
            else:
                r = par.add_run(part)
            if size:
                r.font.size = Pt(size)
            if italic:
                r.italic = True
        return par

    def p(self, text, size=None, align=None, italic=False):
        par = self.runs(self.doc.add_paragraph(), text, size, italic)
        if align:
            par.alignment = align
        return par

    def h1(self, text):
        self.doc.add_heading(text, level=1)

    def h2(self, text):
        self.doc.add_heading(text, level=2)

    @staticmethod
    def shade(cell, fill):
        tcpr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), fill)
        tcpr.append(shd)

    def table(self, headers, rows, widths, size=9.5, header=True):
        t = self.doc.add_table(rows=0, cols=len(widths))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        all_rows = ([headers] if header and headers else []) + rows
        for i, row in enumerate(all_rows):
            cells = t.add_row().cells
            for j, (cell, text) in enumerate(zip(cells, row)):
                cell.width = Mm(widths[j])
                par = cell.paragraphs[0]
                par.paragraph_format.space_after = Pt(0)
                self.runs(par, text, size)
                if header and i == 0:
                    self.shade(cell, "1F5C45")
                    for r in par.runs:
                        r.bold = True
                        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                elif not header and j == 0:
                    self.shade(cell, "EEF3F0")
                    for r in par.runs:
                        r.bold = True
            if header and i == 0:
                trpr = t.rows[i]._tr.get_or_add_trPr()
                th = OxmlElement("w:tblHeader")
                th.set(qn("w:val"), "true")
                trpr.append(th)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(0)
        return t

    def figure(self, files, caption, section, width_mm=160):
        """One image, or several side by side; caption 'Figure N: ...' below. Missing files are skipped."""
        files = [f for f in ([files] if isinstance(files, str) else files) if (REP / "evidence" / f).exists()]
        if not files:
            return None
        n = len(self.figures) + 1
        if len(files) == 1:
            par = self.doc.add_paragraph()
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            par.paragraph_format.keep_with_next = True
            par.add_run().add_picture(str(REP / "evidence" / files[0]), width=Mm(width_mm))
        else:
            t = self.doc.add_table(rows=1, cols=len(files))
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            for cell, f in zip(t.rows[0].cells, files):
                cp = cell.paragraphs[0]
                cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cp.add_run().add_picture(str(REP / "evidence" / f), width=Mm(width_mm / len(files) - 4))
        cap = self.runs(self.doc.add_paragraph(), f"Figure {n}: {caption}", 9, italic=True)
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.figures.append((f"Figure {n}", caption, section))
        return f"Fig. {n}"


def has(v):
    return v not in (None, "", [], {})


def fmt(v, unit=""):
    return f"{v}{unit}" if has(v) else "–"


# ----------------------------------------------------------------------------- report
def build(out):
    D = json.loads((REP / "report-data.json").read_text(encoding="utf-8"))
    A = json.loads((REP / "audit-results.json").read_text(encoding="utf-8"))
    B = json.loads((REP / "audit-before-m2.json").read_text(encoding="utf-8"))
    cat = json.loads((ROOT / "data" / "catalogue.json").read_text(encoding="utf-8"))
    site = A["site_url"]
    domain = (D.get("live_url") or D.get("domain") or site).rstrip("/")
    blog_path = cat["site"]["required_outbound"]["page"]
    blog = f"{domain}{blog_path}"
    pages = {p["url"][len(site):] or "/": p for p in A["pages"]}
    live = has(D.get("live_url"))
    not_live = ("live, but this check has not been run on the live URL yet" if live
                else "not yet live on a public domain (26-11-2026)")
    members = D["members"]
    by_enrol = {m["enrolment"]: m["name"] for m in members}
    R = Report()

    # ------------------------------------------------------------------ Cover
    R.h1("Cover Page")
    R.p("**Bennett University – School of Computer Science Engineering and Technology (SCSET)**")
    R.p("**Course:** CSET489 – Search Engine Optimization")
    R.p("**Programme / Semester:** B.Tech CSE, Semester VII, 2026–27")
    R.p("**Assessment:** Mini-Project, Milestone II – SEO Implementation, Content, Backlinking, Analytics & Evaluation (20 marks)")
    R.p(f"**Course Facilitator:** {D['facilitator']}")
    live_entry = (f"{D['live_url']}. Hosting: {D.get('hosting') or 'see Section 2'}" if live else
                  f"Planned: {D['domain']}/ on a DigitalOcean VPS (Ubuntu 24.04, Nginx, PHP 8.3, MariaDB, WordPress + WooCommerce) "
                  f"behind Cloudflare. The site is {not_live}; it is built, audited and measured on a local preview, and the "
                  "deployment is scripted (deploy/install-wordpress.sh). A static mirror is ready for Vercel or Cloudflare Pages.")
    R.table(["Field", "Entry"], [
        ["Team ID (generate using the portal)", D["team_id"] or "[[Enter the Team ID generated on the portal]]"],
        ["Team Name", f"{D['team_name']}: EcoDesk"],
        ["Live Website URL (https://...) and hosting (VPS provider, or static host)", live_entry],
        ["Blog Article URL (with the outbound links)", blog + ("" if live else " (planned live URL; verified on the local build)")],
        ["UpdraftPlus Backup Link (Google Drive, public)", D["backup"]["link"] or
         "Not yet available: the UpdraftPlus backup is taken on the WordPress install after deployment (see Section 9)."],
        ["Submission Date (DD-MM-YYYY)", D["submission_date"]],
    ], [62, 108])

    R.h2("Team Members")
    rows = [[str(i + 1), m["name"], m["enrolment"], m["role"]] for i, m in enumerate(members)]
    rows += [[str(i + 1), "—", "—", "— (two-member team)" if i == len(members) else "—"] for i in range(len(members), 5)]
    R.table(["S. No.", "Full Name", "Enrolment No.", "Role (Leader / Member)"], rows, [16, 62, 42, 50])

    R.h2("Team Contribution Statement")
    tasks = [("Technical, on-page SEO and schema", "1"), ("Performance and security optimization", "2"),
             ("Website content creation", "3"), ("Outbound links in the blog article", "4"),
             ("GSC and GA4 setup and reporting", "5-6"), ("SEO audit and corrective actions", "7-8"),
             ("Backup and report compilation", "9-10")]
    R.table(["Task", "Report Section", "Led by (Enrolment No.)", "Supported by (Enrolment No.)"],
            [[t, s.replace("-", "–"), D["contributions"][s][0], D["contributions"][s][1]] for t, s in tasks], [64, 26, 40, 40])
    share_rows = [[m["enrolment"], m["name"], f"{m['share']}%"] for m in members]
    share_rows.append(["**Total**", "", f"**{sum(m['share'] for m in members)}%**"])
    R.table(["Enrolment No.", "Name", "Share of Work (%)"], share_rows, [45, 75, 50])
    led = {e: [t for t, s in tasks if D["contributions"][s][0] == e] for e in by_enrol}
    R.p("Each member leads at least one task: " + "; ".join(f"{by_enrol[e]} leads {len(v)}" for e, v in led.items()) + ".", size=10)
    R.doc.add_page_break()

    # ------------------------------------------------------------------ 1
    R.h1("1. Technical & On-Page SEO")
    R.p("**SEO plugin used:** Rank Math SEO (free). The project's importer writes every page's SEO title, meta description and "
        "focus keyword into Rank Math's fields, so the Milestone I keyword-to-page map carries over unchanged. Structured data "
        "comes from the EcoDesk Core plugin as one JSON-LD graph per page; Rank Math's own schema is switched off so no entity "
        "is duplicated. The static build outputs identical tags, and that build was used for the measurements below.")
    t_lens = [p["title_len"] for p in A["pages"]]
    m_lens = [p["meta_len"] for p in A["pages"]]
    blogp = pages[blog_path]
    fig_sitemap = "Fig. 1"
    R.table(["Element", "Done (Y/N)", "How / Setting Used", "Figure No."], [
        ["Unique title and meta description on every page", "Y",
         f"Written per page and imported into Rank Math. Audit of {len(A['pages'])} indexable pages: 0 duplicate titles or "
         f"descriptions; titles {min(t_lens)}–{max(t_lens)} characters, descriptions {min(m_lens)}–{max(m_lens)}.", "–"],
        ["One H1 per page, logical H2/H3 structure", "Y",
         f"One H1 per template ({len(A['pages'])}/{len(A['pages'])} pages). Heading skips fixed (H1 → H2 → H3 on category "
         f"pages). Blog article: {blogp['h2']} H2 and {blogp['h3']} H3.", "–"],
        ["SEO-friendly permalinks (/%postname%/)", "Y",
         "/%postname%/ with WooCommerce bases /products/ and /categories/; lowercase, hyphenated, trailing slash, no IDs or dates. "
         "Filter and sort URLs are canonicalised and blocked in robots.txt.", "–"],
        ["XML sitemap generated (give URL)", "Y",
         f"{domain}/sitemap.xml ({len(A['sitemap_urls'])} canonical URLs, 0 parameter URLs); on WordPress, Rank Math's "
         f"{domain}/sitemap_index.xml.", fig_sitemap],
        ["Breadcrumbs enabled", "Y",
         "Visible on every inner page (Home › Category › Product; Home › Guides › Article) and mirrored in BreadcrumbList; "
         "the audit checks that both match.", "–"],
        ["OpenGraph / social tags", "Y",
         f"og:title, og:description, og:image, og:url and a Twitter card on all {len(A['pages'])} indexable pages (2 missing "
         "share images fixed).", "–"],
        ["Schema: Organization or WebSite", "Y", "Homepage: WebSite + Organization (JSON-LD @graph); About Us: AboutPage + "
         "Organization with team members.", "–"],
        ["Schema: Article (on blog post)", "Y", f"Article with headline, authors, publisher, dates, wordCount, keywords and "
         f"{len(cat['guides'][0].get('sources', []))} citations, plus BreadcrumbList.", "–"],
        ["Internal links between pages", "Y",
         f"Header and footer navigation, breadcrumbs, related products with reasons; {blogp['internal_links_main']} contextual "
         "links inside the blog article; maximum click depth 2; 0 orphan pages.", "–"],
    ], [44, 15, 95, 16])
    rr = D["rich_results"]
    if has(rr.get("types")):
        R.p(f"**Schema validation:** Google Rich Results Test, {blog}, {rr['date']}. Detected: {rr['types']}. "
            f"Errors / warnings: {rr['issues'] or 'none'}.")
    else:
        R.p(f"**Schema validation:** Google's Rich Results Test only accepts public URLs, and the site is {not_live}. "
            f"The blog article ({blog_path}) was therefore tested in Google's Schema Markup Validator (validator.schema.org, "
            "code mode) on 26-11-2026. **Detected:** Article (with its Person authors and Organization publisher), "
            "BreadcrumbList and CreativeWork citations. **Errors: 0. Warnings: 0.** The homepage (WebSite), About Us "
            "(AboutPage, BreadcrumbList) and a product page (Product, BreadcrumbList, Organization) also gave 0 errors and 0 "
            "warnings. Raw results are in reports/schema/. The Rich Results Test will be re-run on the live URL; the expected "
            "rich-result types are Article and Breadcrumbs.")
    R.figure("fig-01-xml-sitemap.png", "XML sitemap of the production build: 20 canonical URLs (local preview, 26-11-2026)", "1", 140)

    # ------------------------------------------------------------------ 2
    R.h1("2. Performance & Security")
    perf, psi, gt = D["performance"], D["pagespeed_live"], D["gtmetrix"]
    use_live = has(psi["after"].get("score"))
    b, a = (psi["before"], psi["after"]) if use_live else (perf["before"], perf["after"])
    tool = "PageSpeed Insights" if use_live else "Lighthouse 12.8.2 (PSI engine)"
    date = psi["date"] if use_live else perf["date"]
    gt_ok = has(gt["after"].get("grade"))
    R.table(["Metric (mobile)", "Before", "After", "Tool", "Test Date"], [
        ["PageSpeed Insights performance score", fmt(b["score"]), fmt(a["score"]), tool, date],
        ["Largest Contentful Paint (LCP, s)", fmt(b["lcp_s"]), fmt(a["lcp_s"]), tool, date],
        ["Interaction to Next Paint (INP, ms) or Total Blocking Time (TBT, ms)",
         "TBT " + fmt(b.get("inp_or_tbt", b.get("tbt_ms"))), "TBT " + fmt(a.get("inp_or_tbt", a.get("tbt_ms"))), tool, date],
        ["Cumulative Layout Shift (CLS)", fmt(b["cls"]), fmt(a["cls"]), tool, date],
        ["GTmetrix grade", fmt(gt["before"]["grade"]) if gt_ok else "Not run", fmt(gt["after"]["grade"]) if gt_ok else "Not run",
         "GTmetrix", gt["date"] if gt_ok else "Needs a public URL"],
        ["Total page size (MB)", fmt(gt["before"]["size_mb"] if gt_ok else perf["before"]["size_mb"]),
         fmt(gt["after"]["size_mb"] if gt_ok else perf["after"]["size_mb"]), "GTmetrix" if gt_ok else "Lighthouse (total byte weight)",
         gt["date"] if gt_ok else perf["date"]],
    ], [62, 22, 22, 36, 28])
    if not use_live:
        R.p("Method: homepage, mobile form factor with simulated slow 4G, 3 runs each; the median-score run is reported and saved "
            "in reports/lighthouse/. **Before** = the Milestone II build before the performance fixes. **After** = the same page "
            "after the fixes in Section 8 (#2, #8, #9). Lighthouse is the engine PageSpeed Insights runs; because the site is "
            f"{not_live}, it was run on a local preview. PageSpeed Insights and GTmetrix will be re-run on the live URL. "
            "Accessibility rose from 96 to 100; Best Practices and SEO stayed at 100.", size=10)
    R.table(["Optimization Applied", "Plugin / Method"], [
        ["Caching", "Static build: 30-day Cache-Control on /assets (vercel.json, _headers, Nginx expires 30d). WordPress: Nginx "
         "FastCGI page cache (bypassed for logged-in users, wp-admin and query strings) + WP Super Cache. Cloudflare edge cache "
         "rule for static assets."],
        ["Image compression and WebP conversion", "Static build: optimised SVG illustrations (2.7–12.4 KB each). WordPress: the same "
         "14 images exported as WebP (quality 84; 157 KB in total) + Smush bulk compression. Every image has width/height "
         "(CLS 0), native lazy loading, and the hero image uses fetchpriority=high."],
        ["Cloudflare CDN and SSL mode", "Proxied DNS (CDN), SSL/TLS **Full (strict)** with a Let's Encrypt origin certificate "
         "(Certbot, auto-renewing), Always Use HTTPS, HSTS, TLS 1.2/1.3, HTTP/2, Brotli; applied at deployment by the script "
         "and runbook."],
        ["Other (minification, lazy loading, etc.)", "Web font loaded asynchronously (render-blocking time 1,870 → 160 ms); CSS "
         "minified at build (28.6 → 25.3 KB); JavaScript deferred (7 KB); no page builder or CSS framework; unused block and "
         "WooCommerce CSS dequeued. Security: nosniff, X-Frame-Options and Referrer-Policy headers; xmlrpc.php blocked; file "
         "editing disabled; UFW firewall. (Cloudflare retired Auto Minify in August 2024.)"],
    ], [45, 125])
    R.figure(["fig-02-lighthouse-mobile-before.png", "fig-03-lighthouse-mobile-after.png"],
             "Lighthouse, mobile, homepage: before (left, 93) and after (right, 100) the fixes, 26-11-2026", "2", 160)
    R.figure("fig-04-devtools-lighthouse-category.png",
             "Team's own Lighthouse run in Chrome DevTools on a category page (mobile mode, local preview, 24-11-2026): 99 / 96 / 100 / 100", "2", 150)

    # ------------------------------------------------------------------ 3
    R.h1("3. Keyword-Based Content")
    guides = {f"/guides/{g['slug']}/": g for g in cat["guides"]}
    other = [p for p in guides if p != blog_path][0]

    def row(label, path, kw):
        pg = pages[path]
        ob = pg["outbound_links"]
        src = len(guides[path].get("sources", [])) if path in guides else 0
        ob_txt = f"{ob} ({ob - src} in body text + {src} cited sources)" if ob else "0"
        return [label, path, kw, f"{pg['words']:,}", str(pg["internal_links_main"]), ob_txt]
    R.table(["Page", "URL", "Target Keyword", "Word Count", "Internal Links", "Outbound Citations"], [
        row("Homepage", "/", cat["home"]["keyword"]),
        row("About Us", "/about/", cat["about"]["keyword"]),
        row("Blog Article", blog_path, guides[blog_path]["keyword"]),
        row("Supporting guide", other, guides[other]["keyword"]),
    ], [22, 46, 38, 18, 18, 28])
    R.p(f"Word count = words in the page's main content; internal links = links inside the content (excluding header and "
        f"footer); measured by tools/audit.py. Keyword density is 0.4–2.5% on every page (blog article "
        f"{blogp['kw_density']}%), and the blog article's Flesch reading ease is about {round(blogp['flesch'])} (plain English). "
        "All target keywords come from the Milestone I keyword map.", size=10)
    R.p("**Search intent match:** \"bamboo vs cork desk organizer\" (with its secondary query \"what is the most sustainable material "
        "for desk accessories\") is a comparison query. The searcher has decided to buy a sustainable organizer and is choosing a "
        "material. The article gives a direct verdict in its first H2 (featured-snippet format). It then supports the verdict with "
        "a comparison table, each material's strengths and limits, a per-item recommendation list, care and end-of-life advice and "
        f"an FAQ, and hands readers on to the matching category and product pages through {blogp['internal_links_main']} "
        "contextual links.")
    R.figure("fig-05-blog-article.png", "The in-depth blog article: title, byline, read time and the start of the content (local preview)", "3", 120)

    # ------------------------------------------------------------------ 4
    R.h1("4. Outbound Links in the Blog Article")
    oc = A.get("outbound_check") or {}
    passed = all(c["met"] for c in oc.get("checks", [])) if oc else False
    R.table(["Item", "Entry"], [
        ["Blog article URL", blog],
        ["Link 1: seonalabs.com page linked", "https://seonalabs.com (homepage). It sits in the paragraph under the H2 \"How to spot "
         "vague eco claims when you shop online\", in a sentence explaining that sellers use eco words to rank in search results."],
        ["Link 1: anchor text", "\"search engine optimisation practice\" (4 words)"],
        ["Link 2: authority page linked", "https://en.wikipedia.org/wiki/Cork_(material). It supports the article's fact that cork bark "
         "is first harvested at 25–30 years and then about every nine years, without felling the tree."],
        ["Link 2: anchor text", "\"cork as a material\" (4 words)"],
        ["rel attribute of both links (from the page source)", "No rel attribute on either link, so both are do-follow (no "
         "nofollow, sponsored or ugc). Both open with HTTP 200 (checked 24-11-2026). "
         + ("The audit's required-outbound-link check: PASS for both." if passed else "")],
    ], [52, 118], header=False)
    R.figure("fig-06-page-source-outbound-links.png",
             "Page source of the blog article: both outbound links (highlighted) with no rel attribute", "4", 165)

    # ------------------------------------------------------------------ 5
    R.h1("5. Google Search Console & GA4 Setup")
    g, ga = D["gsc"], D["ga4"]
    R.table(["Item", "Status / Value", "Figure No."], [
        ["GSC property type (Domain / URL prefix) and verification method (DNS / HTML)",
         f"{g['property']}, verified on {g['verified_on']}" if has(g["property"]) else
         ("URL-prefix property for the live URL, HTML-tag verification (site.gsc_verification). Not verified yet." if live else
          f"Domain property with DNS TXT verification in Cloudflare (planned). Not verified yet: the domain is {not_live}."), "–"],
        ["Sitemap submitted (URL and status)", f"{g['sitemap_url']}: {g['sitemap_status']}" if has(g["sitemap_status"]) else
         f"Ready to submit: {domain}/sitemap.xml ({len(A['sitemap_urls'])} URLs; /sitemap_index.xml on WordPress). "
         "Submission follows verification.", "–"],
        ["Pages indexed / not indexed", f"Indexed {g['indexed']} / not indexed {g['not_indexed']}" if has(g["indexed"]) else
         f"No GSC data yet. Pre-launch crawl: {len(A['sitemap_urls'])} indexable pages, 2 noindex utility pages, "
         f"{len(A['after']['blocked'])} filter/sort URLs blocked by robots.txt.", "–"],
        ["GA4 Measurement ID (G-...) and how installed",
         f"{ga['measurement_id']}: gtag.js on every page via the EcoDesk Core plugin (Tools → EcoDesk → Analytics)"
         if has(ga["measurement_id"]) else
         "Tag implemented in the EcoDesk Core plugin (Tools → EcoDesk → Analytics) and the static build (--ga4-id). In a test "
         "build with a dummy ID, gtag.js appeared on every page and the audit reported 0 warnings. The real ID is added when the "
         "GA4 property is created at launch.", "–"],
        ["Real-time report showing an active user", ga["realtime"] or ("Not checked yet: needs the GA4 Measurement ID on the live site." if live else f"Not possible yet: the Realtime report needs the live site ({not_live})."), "–"],
        ["Custom event created (event name and trigger)",
         "**article_read**: reader scrolls past 75% of a guide; **outbound_link_click**: click on a link to another domain (both "
         "to be marked as key events). Also coded: filter_apply, variant_select, faq_open, search, with parameters for custom "
         "dimensions.", "–"],
    ], [55, 97, 18])

    # ------------------------------------------------------------------ 6
    R.h1("6. Performance Reporting & Ranking Analysis")
    if has(g["impressions"]):
        R.table(["Date Range", "Impressions", "Clicks", "CTR (%)", "Average Position"],
                [[g["date_range"], g["impressions"], g["clicks"], g["ctr"], g["position"]]], [50, 30, 25, 30, 35])
        R.p("**Top queries (up to 5):**")
        R.table(["Query", "Impressions", "Clicks", "Average Position", "In Milestone I keyword list? (Y/N)"],
                [[q["query"], q["impressions"], q["clicks"], q["position"], q["in_list"]] for q in g["queries"][:5]], [60, 25, 20, 30, 35])
        R.p(D["gsc_interpretation"] or "[[Write the 80–120 word interpretation of the GSC data]]")
    else:
        R.table(["Date Range", "Impressions", "Clicks", "CTR (%)", "Average Position"],
                [["No Search Console data yet (property just created)" if live else "No Search Console data yet (site not live, 26-11-2026)", "–", "–", "–", "–"]], [50, 30, 25, 30, 35])
        R.p("**Top queries (up to 5):**")
        R.table(["Query", "Impressions", "Clicks", "Average Position", "In Milestone I keyword list? (Y/N)"],
                [["No queries recorded yet", "–", "–", "–", "–"]], [60, 25, 20, 30, 35])
        R.p(("There is no Search Console data to interpret yet. The site went live recently and Google needs a few days to "
             "report impressions, so we have not estimated any. " if live else "There is no Search Console data to interpret yet. "
             "The site has not been launched on a verified public domain, so it has earned no impressions or clicks, and we "
             "have not estimated any. ") + "What we can report is readiness: all 20 "
            "canonical pages are indexable, listed in the sitemap and free of duplicate-content groups, and every page carries "
            "one mapped keyword in its title, H1 and body. As data arrives, we expect long-tail comparison and "
            "informational queries such as \"bamboo vs cork desk organizer\" to gain impressions first, and competitive head "
            "terms such as \"sustainable desk accessories\" to take longer. We will report the first 28 days of real data.")

    # ------------------------------------------------------------------ 7
    R.h1("7. SEO Audit & Issue Identification")
    R.p("**Audit tool and date:** tools/audit.py, the project's crawler (technical, on-page, content, links, images, mobile, "
        f"social and analytics checks), on all {A['after']['crawled']} crawlable pages, 24-11-2026; and Google Lighthouse 12.8.2 "
        "(performance and accessibility), mobile, homepage, 26-11-2026. Both ran on the pre-launch build.")
    R.table(["#", "Issue", "Category", "Severity (High / Medium / Low)", "Pages Affected", "Example URL"], [
        ["1", "Blog guides too short for an in-depth article (480 and 318 words)", "Content", "High", "2", "/guides/bamboo-vs-cork-desk-materials/"],
        ["2", "Render-blocking web-font and CSS requests delay first paint (est. 1,870 ms on mobile)", "Performance", "High", "All", "/"],
        ["3", "No GA4 tag on any page", "Technical / analytics", "High", "All", "/"],
        ["4", "Focus keyword never used in the body text", "On-page", "Medium", "11", "/products/bamboo-multi-tier-organizer/"],
        ["5", "Focus keyword missing from the H1 (and from the title on one page)", "On-page", "Medium", "6", "/categories/eco-stationery/"],
        ["6", "About page did not target its keyword in title, H1 or body", "On-page", "Medium", "1", "/sustainability/"],
        ["7", "Thin content on the guides hub (163 words)", "Content", "Medium", "1", "/guides/"],
        ["8", "Low colour contrast (3.3:1) in the footer tagline", "Mobile / accessibility", "Medium", "All", "/"],
        ["9", "Unminified CSS (about 4 KB avoidable)", "Performance", "Low", "All", "/"],
        ["10", "Heading level skipped (H1 → H3 product cards)", "On-page", "Low", "3", "/categories/desk-organization/"],
        ["11", "Missing og:image (no social preview image)", "On-page / social", "Low", "2", "/guides/"],
        ["12", "Focus keyword missing from the meta description", "On-page", "Low", "5", "/"],
    ], [8, 60, 25, 21, 15, 41], size=9)
    R.p("**Link health and mobile, checked with no issues found:** broken internal links 0; redirect chains 0 (one single-hop 301 "
        "added for /sustainability/); outbound links 7, all HTTP 200; responsive viewport on all pages; image alt text and "
        "dimensions 0 missing; sitemap 20 canonical URLs, 0 non-indexable, 0 orphans; duplicate content 0 groups (14 filter/sort "
        "URLs blocked and canonicalised); JSON-LD 0 errors.", size=10)

    # ------------------------------------------------------------------ 8
    R.h1("8. Corrective Actions & Impact")
    R.table(["Issue # (from Section 7)", "Fix Applied", "Before", "After", "Worked? (Y / Partly / N)"], [
        ["1", "Rewrote the bamboo vs cork guide as an in-depth blog article (13 H2, 10 H3, table, FAQ, sources); expanded the notebook guide",
         "480 / 318 words", f"{blogp['words']:,} / {pages[other]['words']:,} words", "Y"],
        ["2", "Web font loaded asynchronously (rel=preload + onload, noscript fallback), in the static build and the WordPress theme",
         "Perf. 93; LCP 2.6 s; blocking 1,870 ms", "Perf. 100; LCP 1.5 s; blocking 160 ms", "Y"],
        ["3", "GA4 tag and 6 custom events built in; Measurement ID set in Tools → EcoDesk", "No tag",
         "Tag on every page in the test build (0 warnings)", "Y" if has(ga["measurement_id"]) else "Partly (needs the live property)"],
        ["4", "Product summaries and guide intros use the exact focus phrase once, naturally", "11 pages with 0 uses", "0 pages; density 0.4–2.5%", "Y"],
        ["5", "H1s rewritten to include the keyword (e.g. \"Eco-Friendly Stationery Sets & Zero-Waste Supplies\")", "7 warnings on 6 pages", "0", "Y"],
        ["6", "About page moved to /about/ with a keyword-led title and H1; single-hop 301 from /sustainability/", "Keyword in 0 of 3 places", "Title, H1 and body", "Y"],
        ["7", "Three H2 sections added to the guides hub (scope, where to start, editorial policy)", "163 words", f"{pages['/guides/']['words']} words", "Y"],
        ["8", "Footer tagline colour changed to #a9b8b0", "3.3:1; Accessibility 96", "8.14:1; Accessibility 100", "Y"],
        ["9", "Conservative CSS minifier added to the build", "28.6 KB (audit failed)", "25.3 KB (audit passes)", "Y"],
        ["10", "Visually hidden H2 added before each category's product grid", "3 skips", "0", "Y"],
        ["11", "Share image added for the guides hub and About page", "2 pages", "0", "Y"],
        ["12", "Meta descriptions rewritten to include the keyword", "5 pages", "0", "Y"],
    ], [16, 68, 30, 36, 20], size=9)
    R.p(f"Overall: **audit warnings {B['counts'].get('warning', 0)} → {A['counts'].get('warning', 0)}, with 0 errors before and "
        "after** (reports/audit-before-m2.md vs reports/audit-report.md). The remaining warning is the GA4 Measurement ID. Mobile "
        "Lighthouse rose from 93 to 100 (reports/lighthouse/).", size=10)
    R.p("**Fix that did not work as expected:** our first fix for a 4.89% \"keyword stuffing\" warning on the desk mats category "
        "was renaming product cards. The count fell, but the warning stayed at 3.43%. The cause was the audit tool itself: it "
        "joined a card's material tag (\"Natural cork\") and the next label (\"Desk Mats & Pads\") into one phrase. Once it counted "
        "per HTML text node, the real density was 2.79% before and 1.37% after.")

    # ------------------------------------------------------------------ 9
    R.h1("9. UpdraftPlus Backup")
    bk = D["backup"]
    R.table(["Item", "Entry"], [
        ["Backup date", bk["date"] or "Not yet taken (26-11-2026)"],
        ["Contents included (database, plugins, themes, uploads, others)",
         "Database, plugins, themes, uploads and others (UpdraftPlus Backup Now → Google Drive), combined into one .zip"
         + ("" if has(bk["link"]) else " (planned)")],
        ["Total size (MB)", fmt(bk["size_mb"], " MB")],
        ["Google Drive link, shared as \"Anyone with the link\"", bk["link"] or "Not yet available"],
    ], [70, 100], header=False)
    if not has(bk["link"]):
        R.p("Reason: UpdraftPlus is a WordPress plugin, and the WordPress site is not yet deployed. It is installed and activated "
            "by deploy/install-wordpress.sh, and the backup is the first task after deployment (docs/milestone-2-runbook.md §8). "
            "The link will be tested in a private browser window before submission.", size=10)

    # ------------------------------------------------------------------ 10
    R.h1("10. Reflection")
    R.p("The biggest effect on our site's SEO came from mapping exactly one keyword to each page and letting an audit enforce it. "
        "Once each keyword had to appear in its page's title, H1 and body, 29 audit warnings fell to one, and the blog article grew "
        "from 480 to over 2,000 words with 15 contextual links. The largest performance gain came from one small change: loading "
        "the web font without blocking rendering lifted mobile Lighthouse from 93 to 100 and cut LCP from 2.6 s to 1.5 s. We "
        "would deploy the live site much earlier, so that Search Console and GA4 would have weeks of real data. One thing the "
        "course did not cover is that SEO tools can be wrong: our density checker reported keyword stuffing that did not exist, "
        "so we now verify a finding before changing a page.")

    # ------------------------------------------------------------------ 11
    R.h1("11. AI Use Disclosure & Declaration")
    R.table(["Tool or AI Assistant", "What It Was Used For", "Section(s)"], [
        ["Claude (Anthropic), in Claude Code",
         "Extended the code: the audit tool, site generator, WordPress plugin and theme, GA4 event tracking and the deploy script. "
         "Drafted the blog article, notebook guide and About Us copy from our keyword map and checked sources. Ran Lighthouse and "
         "the Schema Markup Validator, and drafted this report from the measured data. All facts were checked against the cited "
         "sources and tool outputs.", "1–4, 7, 8, 10"],
    ], [40, 105, 25])
    R.p("We declare that this report and our website content are our own work, that all data was collected by us using the tools "
        "named, and that all sources are cited. We understand that copied content, fabricated data ,or undisclosed AI-generated "
        "content will be treated as academic misconduct.")

    # ------------------------------------------------------------------ Appendix
    R.doc.add_page_break()
    R.h1("Appendix: Figure List")
    R.table(["Figure No.", "Caption", "Section"], [list(f) for f in R.figures], [25, 125, 20])
    R.doc.core_properties.title = "CSET489 Mini-Project – Milestone II Report"
    R.doc.core_properties.subject = "EcoDesk: SEO Implementation, Content, Backlinking, Analytics & Evaluation"
    R.doc.save(out)
    return len(R.figures)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(REP / "CSET489_M2_Report.docx"))
    args = ap.parse_args()
    n = build(args.out)
    print(f"Report written: {args.out} ({n} figures)")


if __name__ == "__main__":
    main()
