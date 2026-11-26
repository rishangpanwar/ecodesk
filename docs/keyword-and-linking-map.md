# Keyword-to-Page Map & Internal Linking Map

Each primary keyword is assigned to exactly one page to avoid cannibalisation. `tools/audit.py` checks every page's keyword in the title, H1, meta description and body, and reports the density (section 4 of `reports/audit-report.md`). The source of truth is `data/catalogue.json` (`keyword`, `title`, `h1`, `meta`). The personas and full query map are on the `/project/` page.

## Keyword-to-page map (implemented pages)

| Page | Primary keyword | Intent | Title tag |
|---|---|---|---|
| `/` | sustainable desk accessories | Commercial | EcoDesk \| Sustainable Desk Accessories & Workspace |
| `/categories/desk-organization/` | eco friendly desk organizer | Commercial | Eco-Friendly Desk Organizers & Bamboo Storage \| EcoDesk |
| `/categories/desk-mats-pads/` | natural cork desk mat | Commercial | Natural Cork Desk Mats & Eco Desk Pads \| EcoDesk |
| `/categories/eco-stationery/` | eco friendly stationery set | Commercial | Eco-Friendly Stationery Sets & Recycled Paper \| EcoDesk |
| `/products/bamboo-multi-tier-organizer/` | bamboo desk organizer | Transactional | Bamboo Desk Organizer with Drawers \| EcoDesk |
| `/products/wheat-straw-pen-stand/` | biodegradable pen holder | Transactional | Biodegradable Pen Holder \| Wheat Straw Pen Stand \| EcoDesk |
| `/products/natural-cork-desk-mat/` | cork desk pad | Transactional | Cork Desk Pad: Large Dual-Sided Natural Cork Mat \| EcoDesk |
| `/products/recycled-felt-desk-tray/` | recycled felt desk tray | Transactional | Recycled Felt Desk Tray \| Minimalist Valet Tray \| EcoDesk |
| `/products/recycled-paper-a5-notebook/` | recycled paper notebook a5 | Transactional | Recycled Paper Notebook A5 \| Kraft Hardcover \| EcoDesk |
| `/products/plantable-seed-ink-pens/` | plantable seed pens 5 pack | Transactional | Plantable Seed Pens (Pack of 5) \| Eco Pens \| EcoDesk |
| `/products/bamboo-cable-management-box/` | bamboo cable management box | Transactional | Bamboo Cable Management Box \| Hide Power Strips \| EcoDesk |
| `/products/recycled-wool-felt-desk-pad/` | wool felt desk pad | Transactional | Wool Felt Desk Pad \| Recycled Wool, Stitched Edges \| EcoDesk |
| `/products/cork-mouse-pad/` | cork mouse pad | Transactional | Cork Mouse Pad \| Natural, Rubber-Free \| EcoDesk |
| `/products/cork-wrist-rest/` | cork wrist rest | Transactional | Cork Wrist Rest for Keyboard \| Natural Cork Bar \| EcoDesk |
| `/products/recycled-kraft-sticky-notes/` | recycled sticky notes | Transactional | Recycled Sticky Notes \| Kraft Paper, 400 Sheets \| EcoDesk |
| `/products/coconut-shell-desk-bowl/` | coconut shell bowl for desk | Transactional | Coconut Shell Bowl for Desk \| Clip & Pin Dish \| EcoDesk |
| `/guides/bamboo-vs-cork-desk-materials/` (in-depth blog article) | bamboo vs cork desk organizer; secondary: what is the most sustainable material for desk accessories, bamboo desk organizer vs recycled plastic organizer, is cork sustainable | Comparison / informational | Bamboo vs Cork Desk Organizers: Material Guide \| EcoDesk |
| `/guides/eco-friendly-notebooks-for-college-students/` | eco-friendly notebooks for college students | Informational | Best Eco-Friendly Notebooks for College Students \| EcoDesk |
| `/about/` (About Us; `/sustainability/` 301-redirects here) | sustainable desk accessories brands | Navigational / commercial | About EcoDesk \| Sustainable Desk Accessories Brand |

The long-tail and LSI terms appear as H2s or in body copy on their parent page. For example, "best eco friendly desk organizer for home office" and "zero waste desk accessories for college students" are H2s on their category pages. "Water resistant natural cork desk mat" appears in the cork mat's meta description and specifications.

## Internal linking structure

- **Header navigation (every page):** 3 categories, Buying guides, About us, All products, Search. Every indexable page is 1 click from the homepage. The audit reports click depth and inbound links.
- **Breadcrumbs:** Home › Category › Product, and Home › Guides › Guide. They are mirrored in BreadcrumbList JSON-LD, and the audit fails if the two differ.
- **Category → product:** product grid cards.
- **Product → category:** breadcrumb and a "Back to …" link.
- **Category ↔ guide:** each category links its material guide, and guides link back to categories and products.
- **Footer:** categories, guides, About us, catalogue and the XML sitemap.
- **Contextual links inside the blog article:** 15 internal links in body copy (products, categories, the notebook guide and About us), plus 2 outbound editorial links in body paragraphs (seonalabs.com and Wikipedia) and a cited sources list.

## Related-product map (with reasons)

| From | Links to | Reason shown on page |
|---|---|---|
| Bamboo organizer | Wheat straw pen stand | Lighter, cheaper option if you only need to organise pens |
| | Cork desk mat | Protects the desk under the organizer |
| | Felt tray | Holds items too small for the drawers |
| Wheat straw pen stand | Bamboo organizer | Upgrade path when clutter grows |
| | Seed pens | Fill the stand with paper-barrel pens |
| | A5 notebook | Simple study set |
| Cork desk mat | Felt tray | Keeps small items in one spot on the mat |
| | Bamboo organizer | Matching natural material |
| | A5 notebook | Firm writing surface |
| Felt tray | Cork desk mat | Sits beside the mouse on the mat |
| | Bamboo organizer | Drawers for stationery, tray for everyday carry |
| | Wheat straw pen stand | Another small-footprint organizer |
| A5 notebook | Seed pens | Natural partner |
| | Pen stand | Keeps pens next to the notebook |
| | Cork mat | Smooth writing surface |
| Seed pens (out of stock) | A5 notebook, pen stand, bamboo organizer | Alternatives while unavailable |

The six products added in phase 2 (cable box, wool felt pad, cork mouse pad, cork wrist rest, kraft sticky notes, coconut shell bowl) follow the same pattern; their reasons are in `data/catalogue.json` under `related`.

Every product links to products in at least one other category, so link equity is not confined to a single silo.
