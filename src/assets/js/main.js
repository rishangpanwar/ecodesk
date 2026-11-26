/*
 * EcoDesk prototype behaviour (progressive enhancement; every page works without JS).
 *  - Category pages: client-side material filter + sort. The URL query string is
 *    updated for sharing, but the static canonical tag always points to the clean
 *    category URL, and parameter views get a noindex fallback.
 *  - Product pages: variant selection on a single canonical URL.
 *  - Catalogue page: client-side search over the embedded product index.
 *  - GA4 custom events (only sent when the gtag.js tag is on the page):
 *      filter_apply, variant_select, outbound_link_click, faq_open, article_read, search
 */
(function () {
  "use strict";

  /* ---------- Analytics helper ---------- */
  function track(name, data) {
    if (typeof window.gtag === "function") window.gtag("event", name, data || {});
  }

  var params = new URLSearchParams(window.location.search);
  // Listing parameters that only re-sort or subset products. Variant parameters are not
  // here: variant URLs stay indexable and canonicalise to the base product.
  var LISTING_PARAMS = ["sort", "orderby", "s", "min_price", "max_price"];
  var isListingView = Array.from(params.keys()).some(function (k) {
    return LISTING_PARAMS.indexOf(k) !== -1 || k.indexOf("filter_") === 0;
  });

  // Fallback for parameter URLs: robots.txt and the canonical tag are the primary
  // controls; this only matters if a crawler renders a parameter URL anyway.
  if (isListingView) {
    var robots = document.querySelector('meta[name="robots"]');
    if (!robots) {
      robots = document.createElement("meta");
      robots.name = "robots";
      document.head.appendChild(robots);
    }
    robots.content = "noindex, follow";
  }

  function setQuery(updates) {
    var next = new URLSearchParams(window.location.search);
    Object.keys(updates).forEach(function (k) {
      if (updates[k]) next.set(k, updates[k]); else next.delete(k);
    });
    var qs = next.toString();
    history.replaceState(null, "", window.location.pathname + (qs ? "?" + qs : ""));
  }

  /* ---------- Category filters ---------- */
  var list = document.querySelector("[data-product-list]");
  if (list) {
    var cards = Array.prototype.slice.call(list.querySelectorAll("[data-material]"));
    var count = document.querySelector("[data-result-count]");
    var state = { material: params.get("filter_material") || "", sort: params.get("sort") || "" };

    var render = function () {
      var shown = 0;
      cards.forEach(function (c) {
        var ok = !state.material || c.dataset.material === state.material;
        c.hidden = !ok;
        if (ok) shown++;
      });
      var sorted = cards.slice();
      if (state.sort === "price_asc") sorted.sort(function (a, b) { return a.dataset.price - b.dataset.price; });
      else if (state.sort === "price_desc") sorted.sort(function (a, b) { return b.dataset.price - a.dataset.price; });
      else sorted.sort(function (a, b) { return a.dataset.order - b.dataset.order; });
      sorted.forEach(function (c) { list.appendChild(c); });
      if (count) count.textContent = shown + (shown === 1 ? " product" : " products");
      document.querySelectorAll("[data-filter]").forEach(function (a) {
        var key = a.dataset.filter, val = a.dataset.value;
        a.setAttribute("aria-current", String((state[key] || "") === val));
      });
    };

    document.querySelectorAll("[data-filter]").forEach(function (a) {
      a.addEventListener("click", function (e) {
        e.preventDefault();
        state[a.dataset.filter] = a.dataset.value;
        setQuery({ filter_material: state.material, sort: state.sort });
        render();
        track("filter_apply", { filter_type: a.dataset.filter, filter_value: a.dataset.value || "all" });
      });
    });
    render();
  }

  /* ---------- Product variants ---------- */
  var variantForm = document.querySelector("[data-variants]");
  if (variantForm) {
    var key = variantForm.dataset.variants;
    var priceEl = document.querySelector("[data-price]");
    var radios = variantForm.querySelectorAll("input[type=radio]");
    var fmt = new Intl.NumberFormat("en-IN");
    var apply = function (input, updateUrl) {
      input.checked = true;
      if (priceEl && input.dataset.price) priceEl.textContent = "₹" + fmt.format(Number(input.dataset.price));
      if (updateUrl) {
        var u = {}; u[key] = input.dataset.default === "true" ? "" : input.value;
        setQuery(u);
      }
    };
    radios.forEach(function (r) {
      if (r.value === params.get(key)) apply(r, false);
      r.addEventListener("change", function () {
        apply(r, true);
        var h1 = document.querySelector("h1");
        track("variant_select", { variant_type: key, variant_value: r.value, product_name: h1 ? h1.textContent.trim() : "" });
      });
    });
  }

  /* ---------- Catalogue search ---------- */
  var searchForm = document.querySelector("[data-search]");
  if (searchForm) {
    var input = searchForm.querySelector("input");
    var items = Array.prototype.slice.call(document.querySelectorAll("[data-search-text]"));
    var out = document.querySelector("[data-result-count]");
    var run = function () {
      var q = input.value.trim().toLowerCase();
      var n = 0;
      items.forEach(function (it) {
        var ok = !q || q.split(/\s+/).every(function (w) { return it.dataset.searchText.indexOf(w) !== -1; });
        it.hidden = !ok;
        if (ok) n++;
      });
      if (out) out.textContent = q ? n + " result" + (n === 1 ? "" : "s") + " for “" + input.value.trim() + "”" : n + " products";
    };
    input.value = params.get("s") || "";
    searchForm.addEventListener("submit", function (e) {
      e.preventDefault();
      setQuery({ s: input.value.trim() });
      run();
      if (input.value.trim()) track("search", { search_term: input.value.trim() });
    });
    input.addEventListener("input", run);
    run();
  }

  /* ---------- Outbound link clicks ---------- */
  document.addEventListener("click", function (e) {
    var a = e.target.closest ? e.target.closest("a[href]") : null;
    if (!a || !/^https?:/i.test(a.href) || a.hostname === window.location.hostname) return;
    track("outbound_link_click", { link_url: a.href, link_domain: a.hostname, link_text: a.textContent.trim().slice(0, 100) });
  });

  /* ---------- FAQ expanded ---------- */
  document.querySelectorAll("details").forEach(function (d) {
    d.addEventListener("toggle", function () {
      var q = d.querySelector("summary");
      if (d.open && q) track("faq_open", { question: q.textContent.trim().slice(0, 100) });
    });
  });

  /* ---------- Engaged reading on guides: 75% of the article scrolled ---------- */
  var article = document.querySelector("article .article-body");
  if (article && document.querySelector(".byline") && "IntersectionObserver" in window) {
    var marker = document.createElement("span");
    marker.setAttribute("aria-hidden", "true");
    var blocks = article.children;
    article.insertBefore(marker, blocks[Math.floor(blocks.length * 0.75)] || null);
    var seen = new IntersectionObserver(function (entries) {
      if (entries[0].isIntersecting) {
        var h1 = document.querySelector("h1");
        track("article_read", { article_title: h1 ? h1.textContent.trim() : document.title, percent_scrolled: 75 });
        seen.disconnect();
      }
    });
    seen.observe(marker);
  }
})();
