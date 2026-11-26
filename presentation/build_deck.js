const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const path = require("path");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const OUT = process.argv[2];
const IMG = (f) => path.join(__dirname, "img", f);

const THEME = {
  name: "EcoDesk",
  headFontFace: "Georgia",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "16201B", lt1: "FFFFFF", dk2: "1F5C45", lt2: "F8F6F1",
    accent1: "1F5C45", accent2: "B87A3D", accent3: "2B7658", accent4: "EAF0EB",
    accent5: "65716B", accent6: "A33A2B", hlink: "1F5C45", folHlink: "2B7658",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "EcoDesk – E-commerce SEO Prototype for a Small Product Catalogue";
pres.author = "Rishang Panwar, Jenish Mandaliya";
pres.subject = "CSET489 SEO031 viva";
const C = pres.SchemeColor;

// ---------- icons ----------
async function icon(name, color = "FFFFFF", size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(fa[name], { color: "#" + color, size: String(size) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

// ---------- layouts ----------
const W = 13.333;
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: HEX.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 1.4, w: 7.0, h: 2.55, fontSize: 36, bold: true, color: C.background1, valign: "top", align: "left", fontFace: "Georgia" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 4.2, w: 7.0, h: 2.5, fontSize: 16, color: C.accent4, valign: "top", align: "left" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.lt2 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 36, bold: true, color: C.text1, valign: "middle", align: "left", fontFace: "Georgia" }, text: "" } },
    { text: { text: "EcoDesk · CSET489 SEO031", options: { x: 0.6, y: 7.0, w: 5, h: 0.3, fontSize: 10, color: C.accent5, margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent5, align: "right" },
});

// ---------- helpers ----------
const shadow = () => ({ type: "outer", color: "16201B", opacity: 0.12, blur: 8, offset: 2, angle: 90 });
function card(slide, x, y, w, h, fill = C.background1, name = "card") {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { color: "E6E1D6", width: 0.75 }, shadow: shadow(), objectName: name });
}
async function iconCircle(slide, x, y, d, iconName, fill = C.accent1, iconColor = "FFFFFF") {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { type: "none" }, objectName: "icon-circle" });
  const pad = d * 0.26;
  slide.addImage({ data: await icon(iconName, iconColor), x: x + pad, y: y + pad, w: d - 2 * pad, h: d - 2 * pad, objectName: "icon-" + iconName });
}
function text(slide, str, opts) {
  slide.addText(str, Object.assign({ isTextBox: true, margin: 0, color: C.text1, fontSize: 15, valign: "top" }, opts));
}
function framedImage(slide, file, x, y, w, h, name) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x - 0.06, y: y - 0.06, w: w + 0.12, h: h + 0.12, rectRadius: 0.1, fill: { color: C.background1 }, line: { color: "E6E1D6", width: 0.75 }, shadow: shadow(), objectName: name + "-frame" });
  slide.addImage({ path: IMG(file), x, y, w, h, objectName: name });
}

(async () => {
  // ===== 1. Title =====
  pres.addSection({ title: "Introduction" });
  let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Introduction" });
  s.addText("CSET489 SEARCH ENGINE OPTIMIZATION · PROJECT SEO031", { isTextBox: true, x: 0.7, y: 0.9, w: 7, h: 0.4, fontSize: 12, bold: true, color: "E9D3A8", charSpacing: 2, margin: 0 });
  s.addText("EcoDesk: E-commerce SEO Prototype for a Small Product Catalogue", { placeholder: "title" });
  s.addText([
    { text: "Rishang Panwar (E23CSEU1594) · Jenish Mandaliya (E23CSEU1573)", options: { breakLine: true, bold: true, color: C.background1 } },
    { text: "Supervisor: Dr. Amit Kumar", options: { breakLine: true } },
    { text: "School of Engineering and Applied Sciences, Bennett University", options: { breakLine: true } },
    { text: "Niche: sustainable desk accessories for students & home offices in India", options: { italic: true, color: "E9D3A8" } },
  ], { placeholder: "body", paraSpaceAfter: 8 });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.05, y: 1.55, w: 4.75, h: 4.3, rectRadius: 0.2, fill: { color: "FFFFFF" }, line: { type: "none" }, objectName: "hero-frame" });
  s.addImage({ path: IMG("home-workspace.png"), x: 8.2, y: 2.18, w: 4.45, h: 2.6, objectName: "hero-image" });
  s.addText("Original illustration from the prototype", { isTextBox: true, x: 8.2, y: 5.0, w: 4.45, h: 0.4, fontSize: 11, color: C.accent5, align: "center", margin: 0 });
  s.addNotes("Good morning. We are presenting EcoDesk, an SEO-ready prototype for a small online catalogue of sustainable desk accessories. It was built for CSET489 under Dr. Amit Kumar, and the whole site is fictional: it demonstrates structure and search optimisation, not a real shop.");

  // ===== 2. Problem =====
  pres.addSection({ title: "Problem & goal" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Problem & goal" });
  s.addText("Why small catalogues struggle in search", { placeholder: "title" });
  const problems = [
    ["FaCopy", "Copied supplier text", "Product pages repeat the same manufacturer descriptions found on many other sites."],
    ["FaRegFileAlt", "Thin category pages", "Categories are just product grids with no intro, advice or answers."],
    ["FaFilter", "Filter URL explosion", "Every filter and sort combination creates another near-duplicate URL to crawl."],
    ["FaQuestionCircle", "Unclear product names", "Names like \"Eco Set 2\" don't say what the item is or what it is made of."],
  ];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + i * 3.08;
    card(s, x, 1.65, 2.83, 3.6, C.background1, "problem-card-" + (i + 1));
    await iconCircle(s, x + 0.3, 1.95, 0.75, problems[i][0], C.accent6);
    text(s, problems[i][1], { x: x + 0.3, y: 2.95, w: 2.3, h: 0.7, fontSize: 18, bold: true, fontFace: "Georgia" });
    text(s, problems[i][2], { x: x + 0.3, y: 3.7, w: 2.3, h: 1.4, fontSize: 14, color: C.accent5 });
  }
  card(s, 0.6, 5.55, 12.12, 1.05, C.accent4, "result-band");
  text(s, [
    { text: "Result: ", options: { bold: true, color: C.accent1 } },
    { text: "search engines and shoppers can't tell categories, variants and near-duplicate products apart, so the store is hard to find and hard to choose from." },
  ], { x: 0.9, y: 5.72, w: 11.5, h: 0.75, fontSize: 16, valign: "middle" });
  s.addNotes("These are the four problems the project brief describes. The combined effect is that neither shoppers nor search engines can distinguish one page from another, so small stores lose visibility.");

  // ===== 3. Goal =====
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Problem & goal" });
  s.addText("Goal: answer every search intent", { placeholder: "title" });
  text(s, "Category pages satisfy browsing intent.\nProduct pages answer detailed purchase questions.", { x: 0.6, y: 1.7, w: 5.4, h: 1.6, fontSize: 22, italic: true, fontFace: "Georgia", color: C.accent1 });
  text(s, "Search optimisation must support usability, not produce repetitive keyword blocks.", { x: 0.6, y: 3.45, w: 5.4, h: 0.9, fontSize: 16, color: C.accent5 });
  card(s, 0.6, 4.65, 5.4, 1.45, C.background1, "scope-card");
  await iconCircle(s, 0.85, 4.95, 0.7, "FaLock", C.accent2);
  text(s, [{ text: "Out of scope", options: { bold: true, breakLine: true } }, { text: "Checkout, payment and accounts are disabled. The focus is discovery and decision support." }], { x: 1.75, y: 4.85, w: 4.05, h: 1.1, fontSize: 14 });
  const decisions = [
    ["FaSitemap", "Which filtered / sorted URLs are crawlable"],
    ["FaLayerGroup", "How product variants are represented"],
    ["FaLink", "How canonical URLs are chosen"],
    ["FaCheckCircle", "How product information stays truthful and unique"],
  ];
  text(s, "Decisions the project had to make", { x: 6.7, y: 1.7, w: 6, h: 0.5, fontSize: 18, bold: true, fontFace: "Georgia" });
  for (let i = 0; i < 4; i++) {
    const y = 2.35 + i * 0.95;
    card(s, 6.7, y, 6.02, 0.78, C.background1, "decision-" + (i + 1));
    await iconCircle(s, 6.88, y + 0.12, 0.54, decisions[i][0]);
    text(s, decisions[i][1], { x: 7.6, y, w: 5, h: 0.78, fontSize: 16, valign: "middle" });
  }
  s.addNotes("The goal comes straight from the brief: category pages for browsing, product pages for purchase questions. On the right are the four technical decisions we had to justify, and each one appears later in the deck.");

  // ===== 4. Personas =====
  pres.addSection({ title: "Research" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Research" });
  s.addText("Two shopper personas", { placeholder: "title" });
  const personas = [
    ["A", C.accent1, "Ananya Sharma, 27", "Remote UX designer · Bengaluru", "A tidy, calm home office that lasts", "Cable clutter; vague \"eco\" claims she can't verify", "Clear material breakdown, care guides, no fake reviews"],
    ["R", C.accent2, "Rohan Verma, 21", "CS undergraduate · Greater Noida", "Affordable stationery for a full semester", "Thin paper that bleeds; pages with no specifications", "Paper weight stated, honest limits, price upfront"],
  ];
  for (let i = 0; i < 2; i++) {
    const x = 0.6 + i * 6.21;
    const p = personas[i];
    card(s, x, 1.55, 5.91, 4.95, C.background1, "persona-" + (i + 1));
    s.addShape(pres.shapes.OVAL, { x: x + 0.35, y: 1.85, w: 0.9, h: 0.9, fill: { color: p[1] }, line: { type: "none" }, objectName: "avatar-" + (i + 1) });
    s.addText(p[0], { isTextBox: true, x: x + 0.35, y: 1.85, w: 0.9, h: 0.9, fontSize: 28, bold: true, fontFace: "Georgia", color: C.background1, align: "center", valign: "middle", margin: 0 });
    text(s, p[2], { x: x + 1.45, y: 1.9, w: 4.2, h: 0.45, fontSize: 22, bold: true, fontFace: "Georgia" });
    text(s, p[3], { x: x + 1.45, y: 2.38, w: 4.2, h: 0.35, fontSize: 14, color: C.accent5 });
    const rows = [["FaBullseye", "Goal", p[4]], ["FaExclamationTriangle", "Pain points", p[5]], ["FaShieldAlt", "Trusts", p[6]]];
    for (let r = 0; r < 3; r++) {
      const y = 3.1 + r * 1.08;
      await iconCircle(s, x + 0.35, y, 0.5, rows[r][0], C.accent4, HEX.dk2);
      text(s, [{ text: rows[r][1], options: { bold: true, breakLine: true } }, { text: rows[r][2] }], { x: x + 1.05, y: y - 0.05, w: 4.6, h: 0.95, fontSize: 15 });
    }
  }
  text(s, "Both personas are fictional, based on the target-audience research.", { x: 0.6, y: 6.6, w: 12, h: 0.3, fontSize: 11, italic: true, color: C.accent5 });
  s.addNotes("Ananya represents the home-office buyer and Rohan the budget student. Their pain points shaped the content: material disclosure for Ananya, specifications such as paper weight for Rohan. Both are fictional personas.");

  // ===== 5. Search journey =====
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Research" });
  s.addText("Search journey: one query intent, one page", { placeholder: "title" });
  const stages = [
    ["Informational", "\"best eco-friendly notebooks for college students\"", "Buying guide", C.accent3],
    ["Category", "\"eco friendly desk organizer\"", "Category page", C.accent1],
    ["Comparison", "\"bamboo vs cork desk organizer\"", "Comparison guide", C.accent2],
    ["Product", "\"recycled paper notebook a5\"", "Product page", C.text1],
  ];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + i * 3.08;
    s.addShape(i === 0 ? pres.shapes.PENTAGON : pres.shapes.CHEVRON, { x, y: 1.75, w: 3.0, h: 0.95, fill: { color: stages[i][3] }, line: { type: "none" }, objectName: "stage-" + (i + 1) });
    s.addText(stages[i][0], { isTextBox: true, x: x + (i === 0 ? 0.2 : 0.45), y: 1.75, w: 2.3, h: 0.95, fontSize: 18, bold: true, color: C.background1, valign: "middle", margin: 0 });
    card(s, x, 2.95, 2.83, 2.25, C.background1, "query-card-" + (i + 1));
    text(s, stages[i][1], { x: x + 0.25, y: 3.15, w: 2.35, h: 1.25, fontSize: 15, italic: true });
    text(s, "→ " + stages[i][2], { x: x + 0.25, y: 4.55, w: 2.35, h: 0.45, fontSize: 15, bold: true, color: C.accent1 });
  }
  card(s, 0.6, 5.5, 3.2, 1.2, C.accent1, "stat-queries");
  text(s, "16", { x: 0.85, y: 5.55, w: 1.2, h: 1.1, fontSize: 54, bold: true, fontFace: "Georgia", color: C.background1, valign: "middle" });
  text(s, "queries mapped to pages", { x: 2.0, y: 5.55, w: 1.7, h: 1.1, fontSize: 15, color: C.background1, valign: "middle" });
  text(s, "Each query is assigned to exactly one page, so no two pages compete for the same search (no keyword cannibalisation).", { x: 4.15, y: 5.55, w: 8.5, h: 1.1, fontSize: 16, valign: "middle", color: C.accent5 });
  s.addNotes("Every persona moves through four stages. We gave each stage a page type that matches its intent, and each of the 16 mapped queries points to exactly one page. That is how we avoid keyword cannibalisation.");

  // ===== 6. Architecture =====
  pres.addSection({ title: "Design" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Design" });
  s.addText("Catalogue architecture", { placeholder: "title" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.42, y: 1.45, w: 2.5, h: 0.65, rectRadius: 0.1, fill: { color: C.text1 }, line: { type: "none" }, objectName: "home-node" });
  s.addText("Home", { isTextBox: true, x: 5.42, y: 1.45, w: 2.5, h: 0.65, fontSize: 18, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0 });
  const cats = [
    ["Desk Organization", ["Bamboo multi-tier organizer", "Wheat straw pen stand", "Recycled felt valet tray", "Bamboo cable management box"]],
    ["Desk Mats & Pads", ["Natural cork desk mat", "Recycled wool felt desk pad", "Cork mouse pad", "Cork wrist rest"]],
    ["Eco Stationery", ["Recycled paper A5 notebook", "Plantable seed pens (5 pack)", "Recycled kraft sticky notes", "Coconut shell desk bowl"]],
    ["Ergonomic Stands", ["Planned: 4 products", "Not built yet", "Not linked", "Not in sitemap"]],
  ];
  s.addShape(pres.shapes.LINE, { x: 2.1, y: 2.35, w: 9.15, h: 0, line: { color: C.accent5, width: 1.25 }, objectName: "tree-bar" });
  s.addShape(pres.shapes.LINE, { x: 6.67, y: 2.1, w: 0, h: 0.25, line: { color: C.accent5, width: 1.25 }, objectName: "tree-stem" });
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + i * 3.08, planned = i === 3;
    s.addShape(pres.shapes.LINE, { x: x + 1.41, y: 2.35, w: 0, h: 0.3, line: { color: C.accent5, width: 1.25, dashType: planned ? "dash" : "solid" }, objectName: "tree-drop-" + (i + 1) });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.65, w: 2.83, h: 3.25, rectRadius: 0.12, fill: { color: planned ? HEX.lt2 : HEX.lt1 }, line: { color: planned ? HEX.accent5 : "E6E1D6", width: 1, dashType: planned ? "dash" : "solid" }, shadow: planned ? undefined : shadow(), objectName: "category-" + (i + 1) });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + 0.15, y: 2.8, w: 2.53, h: 0.6, rectRadius: 0.08, fill: { color: planned ? C.accent4 : C.accent1 }, line: { type: "none" }, objectName: "category-head-" + (i + 1) });
    s.addText(cats[i][0], { isTextBox: true, x: x + 0.15, y: 2.8, w: 2.53, h: 0.6, fontSize: 16, bold: true, color: planned ? C.accent5 : C.background1, align: "center", valign: "middle", margin: 0 });
    text(s, cats[i][1].map((t, k) => ({ text: t, options: { bullet: !planned, breakLine: k < 3 } })), { x: x + 0.25, y: 3.6, w: 2.4, h: 2.2, fontSize: 14, color: planned ? C.accent5 : C.text1, paraSpaceAfter: 6 });
  }
  text(s, "Also: 2 buying guides · sustainability page · project overview page · related-product links across categories", { x: 0.6, y: 6.15, w: 12.1, h: 0.45, fontSize: 15, color: C.accent5 });
  s.addNotes("Home links to three live categories with four products each. A fourth category is planned but deliberately not linked or listed until its pages exist, which avoids thin or empty pages. Related-product links cross the categories.");

  // ===== 7. URL structure =====
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Design" });
  s.addText("Clean, descriptive URL structure", { placeholder: "title" });
  const urls = [
    ["/categories/desk-organization/", "Category: browsing intent"],
    ["/products/natural-cork-desk-mat/", "Product: purchase questions"],
    ["/guides/bamboo-vs-cork-desk-materials/", "Guide: informational and comparison"],
  ];
  for (let i = 0; i < 3; i++) {
    const y = 1.65 + i * 1.12;
    card(s, 0.6, y, 6.1, 0.92, C.background1, "url-card-" + (i + 1));
    text(s, urls[i][0], { x: 0.85, y: y + 0.1, w: 5.7, h: 0.4, fontSize: 15, bold: true, fontFace: "Courier New", color: C.accent1 });
    text(s, urls[i][1], { x: 0.85, y: y + 0.5, w: 5.7, h: 0.35, fontSize: 14, color: C.accent5 });
  }
  text(s, [
    { text: "Lowercase, hyphenated, no IDs or dates", options: { bullet: true, breakLine: true } },
    { text: "Products live under /products/, so a product keeps one URL even if it changes category", options: { bullet: true, breakLine: true } },
    { text: "Breadcrumbs show the hierarchy instead: Home › Desk Mats & Pads › product", options: { bullet: true } },
  ], { x: 0.6, y: 5.15, w: 6.1, h: 1.6, fontSize: 15, paraSpaceAfter: 8 });
  framedImage(s, "shot-pdp.png", 7.2, 1.65, 5.5, 4.58, "pdp-screenshot");
  text(s, "Live product page: breadcrumb above the H1", { x: 7.2, y: 6.35, w: 5.5, h: 0.3, fontSize: 11, color: C.accent5, align: "center" });
  s.addNotes("URLs describe the page in plain words. Keeping products under one /products/ folder means their URL never changes if we reorganise categories; the breadcrumb, visible and in structured data, carries the hierarchy instead.");

  // ===== 8. Parameter policy =====
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Design" });
  s.addText("URL & parameter policy", { placeholder: "title" });
  const hdr = (t) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.text1 }, fontSize: 14 } });
  const cell = (t, o = {}) => ({ text: t, options: Object.assign({ fontSize: 13, color: C.text1 }, o) });
  const ok = (t) => cell(t, { color: C.accent1, bold: true });
  const no = (t) => cell(t, { color: C.accent6, bold: true });
  const rows = [
    ["Sort", "?orderby=price", "Clean category", "noindex, follow", "Disallowed"],
    ["Filter", "?filter_material=bamboo", "Clean category", "noindex, follow", "Disallowed"],
    ["Variant", "?attribute_pa_size=medium", "Base product", "Canonicalised", "Allowed"],
    ["Search", "?s=cork", "None", "noindex", "Disallowed"],
    ["Pagination", "/page/2/", "Self", "Index", "Allowed"],
    ["Out of stock", "/products/plantable-seed-ink-pens/", "Self", "Index (HTTP 200)", "Allowed"],
    ["Cart / checkout", "/cart/", "–", "Redirected home", "Disallowed"],
  ];
  const table = [["URL type", "Example", "Canonical", "Indexing", "robots.txt"].map(hdr)];
  rows.forEach((r, i) => table.push([
    cell(r[0], { bold: true, fill: { color: i % 2 ? HEX.lt2 : HEX.lt1 } }),
    cell(r[1], { fontFace: "Courier New", fontSize: 12, fill: { color: i % 2 ? HEX.lt2 : HEX.lt1 } }),
    cell(r[2], { fill: { color: i % 2 ? HEX.lt2 : HEX.lt1 } }),
    cell(r[3], { fill: { color: i % 2 ? HEX.lt2 : HEX.lt1 } }),
    (r[4] === "Allowed" ? ok : no)(r[4]),
  ]));
  table.slice(1).forEach((row, i) => { row[4].options.fill = { color: i % 2 ? HEX.lt2 : HEX.lt1 }; });
  s.addTable(table, { x: 0.6, y: 1.5, w: 12.12, colW: [1.9, 3.75, 2.1, 2.37, 2.0], rowH: 0.52, border: { type: "solid", color: "E6E1D6", pt: 0.75 }, valign: "middle", margin: [0, 0.12, 0, 0.12], objectName: "policy-table" });
  await iconCircle(s, 0.6, 5.95, 0.6, "FaInfoCircle", C.accent2);
  text(s, "Filters only reorder or subset the same 4 products, so they are blocked to save crawl budget. Variants stay on one URL so pages don't compete. Out-of-stock pages stay live with OutOfStock markup.", { x: 1.4, y: 5.85, w: 11.3, h: 0.85, fontSize: 15, valign: "middle", color: C.accent5 });
  s.addNotes("This table is the heart of the project. Listing parameters are blocked and canonicalised to the clean category; variants are canonicalised to the base product; the out-of-stock page keeps its URL and link value. Cart and checkout don't exist in this prototype.");

  // ===== 9. Templates =====
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Design" });
  s.addText("Category and product templates", { placeholder: "title" });
  const tpls = [
    ["Category template", "shot-cat.png", ["Breadcrumb + H1 with a unique intro", "Material filter + price sort", "Product grid: material, price, stock", "Buying advice, comparison H2s, FAQ", "Links to guide and other categories"]],
    ["Product template", "shot-pdp.png", ["Descriptive H1: material + item type", "Indicative price, stock, variants on one URL", "Disabled checkout + prototype notice", "Specs table, use cases, lifecycle & care", "FAQ + related products with reasons"]],
  ];
  for (let i = 0; i < 2; i++) {
    const x = 0.6 + i * 6.21;
    text(s, tpls[i][0], { x, y: 1.45, w: 5.9, h: 0.45, fontSize: 20, bold: true, fontFace: "Georgia", color: C.accent1 });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x, y: 1.98, w: 5.9, h: 2.44, rectRadius: 0.1, fill: { color: C.background1 }, line: { color: "E6E1D6", width: 0.75 }, shadow: shadow(), objectName: "template-frame-" + (i + 1) });
    s.addImage({ path: IMG(tpls[i][1]), x: x + 0.06, y: 2.04, w: 5.78, h: 2.32, sizing: { type: "cover", w: 5.78, h: 2.32 }, objectName: "template-shot-" + (i + 1) });
    text(s, tpls[i][2].map((t, k) => ({ text: t, options: { bullet: { type: "number" }, breakLine: k < tpls[i][2].length - 1 } })), { x: x + 0.1, y: 4.6, w: 5.8, h: 1.9, fontSize: 15, paraSpaceAfter: 4 });
  }
  text(s, "WordPress theme files: woocommerce/archive-product.php and woocommerce/single-product.php", { x: 0.6, y: 6.55, w: 12.1, h: 0.35, fontSize: 12, italic: true, color: C.accent5 });
  s.addNotes("The category template serves browsing: an intro, filters, the grid and buying advice. The product template answers purchase questions: specifications, care, shipping assumptions and related items, with checkout clearly disabled.");

  // ===== 10. Structured data =====
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Design" });
  s.addText("Structured data from visible content only", { placeholder: "title" });
  card(s, 0.6, 1.5, 6.0, 5.1, C.text1, "json-card");
  text(s, [
    '{ "@type": "Product",',
    '  "name": "Natural Cork Desk Mat",',
    '  "sku": "ECO-MAT-001",',
    '  "material": "Natural cork, 4 mm",',
    '  "offers": { "@type": "AggregateOffer",',
    '    "priceCurrency": "INR",',
    '    "lowPrice": "999", "highPrice": "1499",',
    '    "availability": "InStock" } }',
  ].join("\n"), { x: 0.85, y: 1.7, w: 5.6, h: 4.7, fontSize: 15, fontFace: "Courier New", color: "D9E6DE", valign: "middle" });
  const types = [["Product + Offer / AggregateOffer", "Product pages"], ["BreadcrumbList", "Every page below home"], ["CollectionPage + ItemList", "Category pages"], ["Article", "Buying guides"], ["WebSite + Organization", "Homepage"]];
  for (let i = 0; i < 5; i++) {
    const y = 1.5 + i * 0.72;
    card(s, 6.95, y, 5.77, 0.6, C.background1, "schema-type-" + (i + 1));
    text(s, [{ text: types[i][0], options: { bold: true } }, { text: "  ·  " + types[i][1], options: { color: C.accent5 } }], { x: 7.15, y, w: 5.4, h: 0.6, fontSize: 14, valign: "middle" });
  }
  card(s, 6.95, 5.2, 5.77, 1.4, C.accent4, "validation-card");
  text(s, [
    { text: "Checked automatically: ", options: { bold: true, color: C.accent1 } },
    { text: "visible price, breadcrumb and stock must match the markup. Validated with Google Rich Results Test and the Schema.org Validator. Rich results are never guaranteed; validity and consistency are the goal.", options: {} },
  ], { x: 7.15, y: 5.3, w: 5.4, h: 1.2, fontSize: 14, valign: "middle" });
  s.addNotes("All JSON-LD is generated from the same data that renders the page, so it can't claim anything the shopper can't see. There is deliberately no review or rating markup. Our audit tool compares the visible price and breadcrumbs with the markup on every page.");

  // ===== 11. Crawl comparison =====
  pres.addSection({ title: "Results" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Crawl comparison: before vs after", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [
    { name: "Before (no controls)", labels: ["URLs fetched", "Indexable URLs", "Duplicate groups"], values: [54, 54, 4] },
    { name: "After (controls on)", labels: ["URLs fetched", "Indexable URLs", "Duplicate groups"], values: [22, 20, 0] },
  ], {
    x: 0.6, y: 1.45, w: 7.4, h: 4.6, barDir: "col", barGrouping: "clustered",
    chartColors: [HEX.accent2, HEX.accent1], showValue: true, dataLabelPosition: "outEnd",
    dataLabelFontSize: 14, dataLabelColor: HEX.dk1, dataLabelFontFace: "+mn-lt",
    showLegend: true, legendPos: "b", legendFontSize: 13, legendFontFace: "+mn-lt", legendColor: HEX.dk1,
    catAxisLabelColor: HEX.accent5, catAxisLabelFontSize: 13, catAxisLabelFontFace: "+mn-lt",
    valAxisLabelColor: HEX.accent5, valAxisLabelFontSize: 11, valAxisLabelFontFace: "+mn-lt",
    valGridLine: { color: "E6E1D6", size: 0.5 }, catGridLine: { style: "none" },
    showTitle: true, title: "WordPress site, crawled with tools/audit.py", titleFontSize: 14, titleColor: HEX.dk1, titleFontFace: "+mn-lt",
    objectName: "crawl-chart",
  });
  const stats = [["20", "indexable URLs = exactly the sitemap"], ["32", "filter/sort URLs blocked by robots.txt"], ["0", "duplicate groups and 0 audit errors"]];
  for (let i = 0; i < 3; i++) {
    const y = 1.45 + i * 1.55;
    card(s, 8.4, y, 4.32, 1.35, i === 0 ? C.accent1 : C.background1, "stat-" + (i + 1));
    text(s, stats[i][0], { x: 8.6, y, w: 1.4, h: 1.35, fontSize: 48, bold: true, fontFace: "Georgia", valign: "middle", color: i === 0 ? C.background1 : C.accent1 });
    text(s, stats[i][1], { x: 10.0, y, w: 2.55, h: 1.35, fontSize: 15, valign: "middle", color: i === 0 ? C.background1 : C.text1 });
  }
  text(s, "Before = same site crawled ignoring robots.txt, canonicals and meta robots. After = crawl controls respected.", { x: 0.6, y: 6.25, w: 12.1, h: 0.4, fontSize: 13, italic: true, color: C.accent5 });
  s.addNotes("We crawled the same WordPress site twice with our Python audit tool. Without controls, filter and sort URLs inflate the site to 54 indexable URLs in four duplicate groups. With controls on, only the 20 canonical pages remain, exactly the sitemap, with zero errors.");

  // ===== 12. Technology =====
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Technology & implementation", { placeholder: "title" });
  const stack = [
    ["FaCloud", "Cloudflare", "DNS, CDN, Full (Strict) SSL"],
    ["FaServer", "DigitalOcean VPS", "Ubuntu 24.04 · Nginx · MariaDB · PHP 8.3"],
    ["FaWordpress", "WordPress + WooCommerce", "Catalogue mode: browse, never buy"],
    ["FaPuzzlePiece", "EcoDesk theme + Core plugin", "Templates, SEO rules, schema, importer"],
  ];
  for (let i = 0; i < 4; i++) {
    const y = 1.5 + i * 1.22, inset = i * 0.2;
    card(s, 0.6 + inset, y, 6.4 - 2 * inset, 1.02, i === 3 ? C.accent1 : C.background1, "stack-" + (i + 1));
    await iconCircle(s, 0.85 + inset, y + 0.2, 0.62, stack[i][0], i === 3 ? C.accent2 : C.accent1);
    text(s, [{ text: stack[i][1], options: { bold: true, breakLine: true } }, { text: stack[i][2], options: { color: i === 3 ? C.accent4 : C.accent5 } }], { x: 1.7 + inset, y: y + 0.08, w: 5.1 - 2 * inset, h: 0.9, fontSize: 15, valign: "middle", color: i === 3 ? C.background1 : C.text1 });
  }
  text(s, "EcoDesk Core plugin handles", { x: 7.5, y: 1.5, w: 5.2, h: 0.45, fontSize: 18, bold: true, fontFace: "Georgia" });
  text(s, ["Disabled cart and checkout", "Titles, meta descriptions, canonicals", "Meta robots, robots.txt, sitemap rules", "JSON-LD structured data", "One-click content importer"].map((t, k, a) => ({ text: t, options: { bullet: true, breakLine: k < a.length - 1 } })), { x: 7.5, y: 2.05, w: 5.2, h: 2.4, fontSize: 15, paraSpaceAfter: 6 });
  card(s, 7.5, 4.6, 5.22, 1.95, C.accent4, "extras-card");
  text(s, [
    { text: "Also built: ", options: { bold: true, color: C.accent1 } },
    { text: "a static HTML/CSS/JS version from a Python generator (GitHub Pages ready), an automated VPS install script, mobile-first design, WebP images and fixed image sizes to prevent layout shift.", options: {} },
  ], { x: 7.7, y: 4.7, w: 4.85, h: 1.75, fontSize: 14, valign: "middle" });
  s.addNotes("The stack follows the handbook: Cloudflare in front of a DigitalOcean LEMP server running WordPress and WooCommerce. Our own theme and plugin implement every SEO rule, and the importer builds the whole catalogue in one click.");

  // ===== 13. Ethics =====
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Ethics & scope: truthful by design", { placeholder: "title" });
  const ethics = [
    "\"Transactions are disabled\" notice on every page; checkout off",
    "No fake ratings, reviews or review markup",
    "Prices labelled \"indicative\"; stock and shipping labelled as assumptions",
    "No certification claims without a certificate",
    "Material limits disclosed: PLA binders, polyester blends, plastic ink refills",
    "Original copy and original illustrations; no supplier text or photos",
    "No tracking cookies or personal-data collection",
  ];
  for (let i = 0; i < 7; i++) {
    const col = i < 4 ? 0 : 1, row = i < 4 ? i : i - 4;
    const x = 0.6 + col * 6.21, y = 1.5 + row * 1.12;
    card(s, x, y, 5.91, 0.92, C.background1, "ethics-" + (i + 1));
    await iconCircle(s, x + 0.2, y + 0.18, 0.56, "FaCheck");
    text(s, ethics[i], { x: x + 0.95, y, w: 4.8, h: 0.92, fontSize: 15, valign: "middle" });
  }
  framedImage(s, "plantable-seed-ink-pens.png", 6.87, 4.88, 2.2, 1.65, "ethics-image");
  text(s, "The seed pens are marked out of stock on purpose, to demonstrate honest availability handling.", { x: 9.3, y: 4.88, w: 3.4, h: 1.65, fontSize: 14, italic: true, color: C.accent5, valign: "middle" });
  s.addNotes("The brief forbids fabricated ratings, prices, availability or certifications. Every one of these points is enforced: our audit even fails if a page is missing the 'transactions are disabled' notice.");

  // ===== 14. Results & next steps =====
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Results & next steps", { placeholder: "title" });
  const done = ["3 categories, 12 product pages, 2 guides", "URL & parameter policy", "Structured data, validated locally", "Crawl comparison with our audit tool", "Project overview page", "WordPress theme + plugin"];
  const next = ["Deploy on the live domain", "Google Search Console + GA4", "Rank Math configuration", "PageSpeed / Lighthouse before-after", "Screaming Frog audit", "Backlink + UpdraftPlus backup"];
  const cols = [["Completed (Milestone I)", done, "FaCheck", C.accent1], ["Next (Milestone II)", next, "FaArrowRight", C.accent2]];
  for (let i = 0; i < 2; i++) {
    const x = 0.6 + i * 6.21;
    card(s, x, 1.5, 5.91, 4.65, C.background1, "column-" + (i + 1));
    await iconCircle(s, x + 0.3, 1.75, 0.6, cols[i][2], cols[i][3]);
    text(s, cols[i][0], { x: x + 1.1, y: 1.75, w: 4.6, h: 0.6, fontSize: 20, bold: true, fontFace: "Georgia", valign: "middle" });
    text(s, cols[i][1].map((t, k, a) => ({ text: t, options: { bullet: true, breakLine: k < a.length - 1 } })), { x: x + 0.4, y: 2.6, w: 5.2, h: 3.4, fontSize: 16, paraSpaceAfter: 8 });
  }
  text(s, "Traffic, rankings and Lighthouse scores will be measured on the live site in Milestone II, not estimated.", { x: 0.6, y: 6.35, w: 12.1, h: 0.4, fontSize: 13, italic: true, color: C.accent5 });
  s.addNotes("Milestone I delivered the full prototype, policies and evidence. Milestone II moves it to the live domain and adds real measurement. We will only report numbers we actually measure.");

  // ===== 15. Thank you =====
  pres.addSection({ title: "Close" });
  s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Close" });
  s.addText("Thank you · Questions?", { placeholder: "title" });
  s.addText([
    { text: "Rishang Panwar (E23CSEU1594)", options: { breakLine: true, bold: true, color: C.background1 } },
    { text: "Jenish Mandaliya (E23CSEU1573)", options: { breakLine: true, bold: true, color: C.background1 } },
    { text: "Supervisor: Dr. Amit Kumar · Bennett University", options: {} },
  ], { placeholder: "body", paraSpaceAfter: 8 });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.05, y: 1.55, w: 4.75, h: 4.3, rectRadius: 0.2, fill: { color: "FFFFFF" }, line: { type: "none" }, objectName: "demo-card" });
  text(s, "Live demo", { x: 8.45, y: 1.85, w: 4, h: 0.5, fontSize: 22, bold: true, fontFace: "Georgia", color: C.accent1 });
  const demo = [["/project/", "Project overview"], ["/", "Store homepage"], ["/robots.txt", "Crawl rules"], ["/wp-sitemap.xml", "XML sitemap"]];
  for (let i = 0; i < 4; i++) {
    text(s, [{ text: demo[i][0], options: { fontFace: "Courier New", bold: true, color: C.text1, breakLine: true } }, { text: demo[i][1], options: { color: C.accent5 } }], { x: 8.45, y: 2.55 + i * 0.8, w: 4, h: 0.75, fontSize: 15 });
  }
  s.addNotes("Thank you. We can now demonstrate the live site, starting from the project overview page, then the store, robots.txt and the sitemap.");

  // ===== 16. Viva questions =====
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Close" });
  s.addText("Appendix: viva questions", { placeholder: "title" });
  const qa = [
    ["Why block filters in robots.txt, not only canonicals?", "A canonical is a hint and the URL still gets crawled. robots.txt stops the crawl, saving crawl budget for real pages; the canonical remains a second layer."],
    ["Why keep variants on one URL?", "Size and colour pages would be near-duplicates competing for the same query. One URL concentrates links and relevance on the product."],
    ["Why does out-of-stock return HTTP 200, not 404?", "A 404 throws away the page's links and rankings. Keeping it live with OutOfStock markup and alternatives helps shoppers and keeps the URL for restock."],
    ["Why is \"All products\" set to noindex?", "It repeats what the three categories already cover. Noindex stops it competing with the homepage and categories, while follow still lets crawlers find products."],
  ];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + (i % 2) * 6.21, y = 1.5 + Math.floor(i / 2) * 2.6;
    card(s, x, y, 5.91, 2.35, C.background1, "qa-" + (i + 1));
    await iconCircle(s, x + 0.25, y + 0.25, 0.55, "FaQuestion", C.accent2);
    text(s, qa[i][0], { x: x + 1.0, y: y + 0.2, w: 4.7, h: 0.7, fontSize: 16, bold: true, valign: "middle" });
    text(s, qa[i][1], { x: x + 0.3, y: y + 1.0, w: 5.35, h: 1.25, fontSize: 14, color: C.accent5 });
  }
  s.addNotes("Backup slide with short answers to the questions examiners are most likely to ask about our crawl and indexing decisions.");

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written", OUT);
})().catch((e) => { console.error(e); process.exit(1); });
