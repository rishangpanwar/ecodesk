#!/usr/bin/env python3
"""Packages the WordPress theme and plugin from the shared sources.

  - src/assets/css/style.css  -> wordpress/ecodesk-theme/style.css (with the theme header)
  - src/assets/js/main.js     -> wordpress/ecodesk-theme/assets/js/main.js
  - src/assets/img/*.svg      -> wordpress/ecodesk-core/assets/images/*.webp
                                 (WordPress does not accept SVG uploads, so the illustrations
                                  are rendered with headless Chrome and saved as WebP)
  - data/catalogue.json       -> wordpress/ecodesk-core/data/catalogue.json
  - reports/audit-results.json -> wordpress/ecodesk-core/data/audit-results.json (if present)
  - wordpress/dist/ecodesk-theme.zip and ecodesk-core.zip, ready for Plugins/Themes > Upload

    python tools/package_wordpress.py            # re-render images only if missing
    python tools/package_wordpress.py --images   # force re-render of all images

Needs Pillow (pip install pillow) and Google Chrome or Microsoft Edge for image rendering.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WP = ROOT / "wordpress"
THEME = WP / "ecodesk-theme"
PLUGIN = WP / "ecodesk-core"

THEME_HEADER = """/*
Theme Name: EcoDesk
Theme URI: https://ecodesk.online/
Author: Rishang Panwar, Jenish Mandaliya (Vibgyor Tech, Bennett University)
Description: WooCommerce catalogue theme for the EcoDesk e-commerce SEO prototype (CSET489 SEO031). Mobile-first, no page builder, works with the EcoDesk Core plugin.
Version: 1.1.0
Requires at least: 6.4
Requires PHP: 8.0
License: GPL-2.0-or-later
Text Domain: ecodesk
Tags: e-commerce, woocommerce, custom-menu
*/

"""

WP_EXTRAS = """
/* ---------- WordPress extras ---------- */
.screen-reader-text { position: absolute !important; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
.alignleft { float: left; margin: 0 1.5em 1em 0; }
.alignright { float: right; margin: 0 0 1em 1.5em; }
.aligncenter { display: block; margin: 0 auto 1em; }
.wp-caption-text, .wp-element-caption { font-size: .85rem; color: var(--muted); }
.pagination .page-numbers { display: inline-grid; place-items: center; min-width: 36px; height: 36px; padding: 0 10px; border-radius: 999px; text-decoration: none; color: var(--ink-2); }
.pagination .page-numbers.current { background: var(--ink); color: #fff; font-weight: 600; }
.article-body table, .prose table { margin: 0 0 1.5em; }
.article-body img { border-radius: var(--radius-s); }
.woocommerce-notices-wrapper:empty { display: none; }
"""


def find_browser():
    candidates = [
        os.environ.get("CHROME"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        shutil.which("google-chrome") or "", shutil.which("chromium") or "", shutil.which("chromium-browser") or "",
    ]
    return next((c for c in candidates if c and Path(c).exists()), None)


def render_images(force):
    from PIL import Image  # imported here so packaging text files never needs Pillow

    out = PLUGIN / "assets" / "images"
    out.mkdir(parents=True, exist_ok=True)
    svgs = [p for p in sorted((ROOT / "src" / "assets" / "img").glob("*.svg")) if p.name != "favicon.svg"]
    todo = [p for p in svgs if force or not (out / (p.stem + ".webp")).exists()]
    if not todo:
        print(f"Images: {len(svgs)} WebP files up to date")
        return
    browser = find_browser()
    if not browser:
        sys.exit("Chrome/Edge not found: set CHROME=/path/to/chrome, or keep the existing WebP files.")
    with tempfile.TemporaryDirectory() as tmp:
        for svg in todo:
            m = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg.read_text(encoding="utf-8"))
            w, h = (int(m.group(1)), int(m.group(2))) if m else (800, 600)
            png = Path(tmp) / (svg.stem + ".png")
            # Render at 2x for sharp images on high-density screens, then downscale.
            page = Path(tmp) / (svg.stem + ".html")
            page.write_text(f'<!doctype html><html><body style="margin:0"><img src="{svg.as_uri()}" '
                            f'style="display:block;width:{w * 2}px;height:{h * 2}px"></body></html>', encoding="utf-8")
            subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                            f"--window-size={w * 2},{h * 2}", f"--screenshot={png}", page.as_uri()],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
            img = Image.open(png).convert("RGB").resize((w * 3 // 2, h * 3 // 2), Image.LANCZOS)
            img.save(out / (svg.stem + ".webp"), "WEBP", quality=84, method=6)
            print(f"  rendered {svg.stem}.webp ({img.width}x{img.height})")
    # Theme screenshot shown in Appearance > Themes (1200x900).
    hero = Image.open(out / "home-workspace.webp").convert("RGB")
    shot = Image.new("RGB", (1200, 900), (248, 246, 241))
    hero = hero.resize((1200, int(hero.height * 1200 / hero.width)), Image.LANCZOS)
    shot.paste(hero, (0, (900 - hero.height) // 2))
    shot.save(THEME / "screenshot.png", optimize=True)
    print(f"Images: {len(todo)} rendered to {out}")


def copy_sources():
    css = (ROOT / "src" / "assets" / "css" / "style.css").read_text(encoding="utf-8")
    (THEME / "style.css").write_text(THEME_HEADER + css + WP_EXTRAS, encoding="utf-8")
    for src, dst in [
        (ROOT / "src" / "assets" / "js" / "main.js", THEME / "assets" / "js" / "main.js"),
        (ROOT / "src" / "assets" / "img" / "favicon.svg", THEME / "assets" / "img" / "favicon.svg"),
        (ROOT / "data" / "catalogue.json", PLUGIN / "data" / "catalogue.json"),
        (ROOT / "reports" / "audit-results.json", PLUGIN / "data" / "audit-results.json"),
    ]:
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    print("Sources: style.css, main.js, favicon, catalogue.json, audit-results.json copied")


def make_zip(folder):
    dist = WP / "dist"
    dist.mkdir(exist_ok=True)
    target = dist / f"{folder.name}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(folder.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                z.write(f, Path(folder.name) / f.relative_to(folder))
    print(f"Zip: {target} ({target.stat().st_size // 1024} KB)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--images", action="store_true", help="re-render every illustration")
    args = ap.parse_args()
    copy_sources()
    render_images(args.images)
    make_zip(THEME)
    make_zip(PLUGIN)


if __name__ == "__main__":
    main()
