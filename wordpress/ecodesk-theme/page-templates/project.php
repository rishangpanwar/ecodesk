<?php
/**
 * Template Name: Project overview
 *
 * The opening page for evaluators: brief, personas, query map, architecture, templates,
 * URL policy, structured-data tests, crawl comparison, ethics and submission package.
 */

defined( 'ABSPATH' ) || exit;

get_header();

$ecodesk_d       = ecodesk_data();
$ecodesk_pr      = $ecodesk_d['project'] ?? array();
$ecodesk_site    = $ecodesk_d['site'] ?? array();
$ecodesk_audit   = function_exists( 'ecodesk_audit_results' ) ? ecodesk_audit_results() : null;
$ecodesk_cats    = ecodesk_categories();
$ecodesk_planned = $ecodesk_d['home']['planned_collection'] ?? array( 'name' => '', 'items' => array() );
$ecodesk_nprod   = (int) ( wp_count_posts( 'product' )->publish ?? 0 );
$ecodesk_pill    = array( 'Informational' => 'info', 'Comparison' => 'comp', 'Product' => 'prod' );
$ecodesk_url     = static fn( string $path ): string => home_url( $path );
$ecodesk_e       = static fn( $s ) => esc_html( (string) $s );

$ecodesk_toc = array(
	'brief'        => 'Brief',
	'personas'     => 'Personas & journeys',
	'queries'      => 'Query map',
	'architecture' => 'Catalogue architecture',
	'templates'    => 'Templates',
	'urls'         => 'URL & parameter policy',
	'schema'       => 'Structured-data tests',
	'crawl'        => 'Crawl comparison',
	'ethics'       => 'Ethics & scope',
	'package'      => 'Submission package',
);

// Pages to validate: home, categories, products, guides.
$ecodesk_tests = array( array( home_url( '/' ), 'WebSite, Organization' ) );
foreach ( $ecodesk_cats as $ecodesk_t ) {
	$ecodesk_tests[] = array( get_term_link( $ecodesk_t ), 'BreadcrumbList, CollectionPage' );
}
foreach ( wc_get_products( array( 'limit' => -1, 'status' => 'publish', 'orderby' => 'menu_order', 'order' => 'ASC' ) ) as $ecodesk_p ) {
	$ecodesk_tests[] = array( get_permalink( $ecodesk_p->get_id() ), 'BreadcrumbList, Product, Organization' );
}
$ecodesk_hub = get_page_by_path( 'guides' );
if ( $ecodesk_hub ) {
	foreach ( get_pages( array( 'child_of' => $ecodesk_hub->ID, 'sort_column' => 'menu_order' ) ) as $ecodesk_g ) {
		$ecodesk_tests[] = array( get_permalink( $ecodesk_g ), 'BreadcrumbList, Article, Organization' );
	}
}
$ecodesk_sitemap_count = count( $ecodesk_tests ) + 2; // + guides hub and About Us page
?>
<div class="wrap">
<section class="project-hero">
<span class="eyebrow"><?php echo ecodesk_icon( 'layers' ); // phpcs:ignore ?> CSET489 Search Engine Optimization &middot; Project SEO031</span>
<h1>E-commerce SEO Prototype for a Small Product Catalogue</h1>
<p class="lead">EcoDesk is a fictional catalogue of sustainable desk accessories, built on WordPress and WooCommerce to show how a small store can be structured for shoppers and search engines. Discovery and decision support only: checkout and payment are out of scope and disabled.</p>
<ul class="meta-pills">
<?php if ( ! empty( $ecodesk_site['organisation'] ) ) : ?><li><?php echo $ecodesk_e( $ecodesk_site['organisation'] ); ?></li><?php endif; ?>
<li>Supervisor: Dr. Amit Kumar</li>
<?php foreach ( $ecodesk_site['authors'] ?? array() as $ecodesk_a ) : ?><li><?php echo $ecodesk_e( $ecodesk_a['name'] . ' (' . $ecodesk_a['role'] . ')' ); ?></li><?php endforeach; ?>
</ul>
<div class="actions"><a class="btn" href="<?php echo esc_url( home_url( '/' ) ); ?>">Open the prototype store <?php echo ecodesk_icon( 'arrow' ); // phpcs:ignore ?></a><a class="btn btn-ghost" href="#crawl">See the crawl comparison</a></div>
<ul class="toc"><?php foreach ( $ecodesk_toc as $ecodesk_k => $ecodesk_v ) : ?><li><a href="#<?php echo esc_attr( $ecodesk_k ); ?>"><?php echo $ecodesk_e( $ecodesk_v ); ?></a></li><?php endforeach; ?></ul>
</section>

<div class="stats">
<div class="stat"><b><?php echo count( $ecodesk_cats ); ?> + 1</b><span>Categories live + planned</span></div>
<div class="stat"><b><?php echo $ecodesk_e( $ecodesk_nprod ); ?></b><span>Product pages implemented (<?php echo $ecodesk_e( $ecodesk_nprod + count( $ecodesk_planned['items'] ) ); ?> designed)</span></div>
<div class="stat"><b><?php echo $ecodesk_e( $ecodesk_sitemap_count ); ?></b><span>Canonical URLs in the XML sitemap</span></div>
<div class="stat"><b><?php echo count( $ecodesk_pr['personas'] ?? array() ); ?></b><span>Shopper personas mapped to queries</span></div>
</div>

<section class="section" id="brief"><div class="section-head"><div><span class="eyebrow">01 &middot; Brief</span><h2>The problem and the goal</h2></div></div>
<div class="brief"><div><?php echo ecodesk_icon( 'alert' ); // phpcs:ignore ?><h3>Problem</h3><p><?php echo $ecodesk_e( $ecodesk_pr['problem'] ?? '' ); ?></p></div>
<div><?php echo ecodesk_icon( 'target' ); // phpcs:ignore ?><h3>Goal</h3><p><?php echo $ecodesk_e( $ecodesk_pr['goal'] ?? '' ); ?></p></div></div>
<h3 style="margin-top:28px">How this prototype answers it</h3>
<ul class="answers"><?php foreach ( $ecodesk_pr['answers'] ?? array() as $ecodesk_a ) : ?><li><?php echo ecodesk_icon( 'check' ); // phpcs:ignore ?><div><strong><?php echo $ecodesk_e( $ecodesk_a[0] ); ?></strong><span><?php echo $ecodesk_e( $ecodesk_a[1] ); ?></span></div></li><?php endforeach; ?></ul></section>

<section class="section" id="personas"><div class="section-head"><div><span class="eyebrow">02 &middot; Personas &amp; journeys</span><h2>Two shoppers, four query stages each</h2><p>Informational &rarr; category &rarr; comparison &rarr; product, each mapped to the page that answers it.</p></div></div>
<div class="personas">
<?php foreach ( $ecodesk_pr['personas'] ?? array() as $ecodesk_i => $ecodesk_ps ) : ?>
<article class="persona-card"><div class="persona-top"><span class="avatar<?php echo $ecodesk_i ? ' alt' : ''; ?>"><?php echo $ecodesk_e( $ecodesk_ps['name'][0] ); ?></span>
<div><h3><?php echo $ecodesk_e( $ecodesk_ps['name'] . ', ' . $ecodesk_ps['age'] ); ?></h3><p><?php echo $ecodesk_e( $ecodesk_ps['role'] . ' · ' . $ecodesk_ps['location'] ); ?> (fictional persona)</p></div></div>
<div class="persona-grid">
	<?php foreach ( array( 'Goals' => 'goals', 'Pain points' => 'pains', 'Trust signals' => 'trust' ) as $ecodesk_label => $ecodesk_key ) : ?>
<div><h4><?php echo $ecodesk_e( $ecodesk_label ); ?></h4><ul><?php foreach ( $ecodesk_ps[ $ecodesk_key ] as $ecodesk_x ) : ?><li><?php echo $ecodesk_e( $ecodesk_x ); ?></li><?php endforeach; ?></ul></div>
	<?php endforeach; ?>
<div><h4>Devices</h4><p style="margin:0"><?php echo $ecodesk_e( $ecodesk_ps['device'] ); ?></p></div></div>
<ol class="journey"><?php foreach ( $ecodesk_ps['journey'] as $ecodesk_j ) : ?><li><div><span class="stage"><?php echo $ecodesk_e( $ecodesk_j[0] ); ?></span><q><?php echo $ecodesk_e( $ecodesk_j[1] ); ?></q><a href="<?php echo esc_url( $ecodesk_url( $ecodesk_j[2] ) ); ?>"><?php echo $ecodesk_e( $ecodesk_j[2] ); ?></a></div></li><?php endforeach; ?></ol>
</article>
<?php endforeach; ?>
</div></section>

<section class="section" id="queries"><div class="section-head"><div><span class="eyebrow">03 &middot; Query map</span><h2>One intent, one page</h2><p>Each query is assigned to exactly one page to avoid keyword cannibalisation.</p></div></div>
<div class="table-scroll"><table><thead><tr><th>Query</th><th>Intent</th><th>Answering page</th><th>Persona</th></tr></thead><tbody>
<?php foreach ( $ecodesk_pr['query_map'] ?? array() as $ecodesk_q ) : ?>
<tr><td><?php echo $ecodesk_e( $ecodesk_q[0] ); ?></td><td><span class="pill <?php echo esc_attr( $ecodesk_pill[ strtok( $ecodesk_q[1], ' ' ) ] ?? '' ); ?>"><?php echo $ecodesk_e( $ecodesk_q[1] ); ?></span></td>
<td><a href="<?php echo esc_url( $ecodesk_url( $ecodesk_q[2] ) ); ?>"><?php echo $ecodesk_e( $ecodesk_q[2] ); ?></a></td><td><?php echo $ecodesk_e( $ecodesk_q[3] ); ?></td></tr>
<?php endforeach; ?>
</tbody></table></div></section>

<section class="section" id="architecture"><div class="section-head"><div><span class="eyebrow">04 &middot; Catalogue architecture</span><h2><?php echo $ecodesk_e( $ecodesk_nprod + count( $ecodesk_planned['items'] ) ); ?> products designed across <?php echo count( $ecodesk_cats ) + 1; ?> categories</h2>
<p>Home &rarr; Category &rarr; Product, with breadcrumbs, related-product links across categories, and planned items left unlinked until they exist.</p></div></div>
<div class="arch">
<?php foreach ( $ecodesk_cats as $ecodesk_t ) : ?>
<div class="arch-col"><h3><a href="<?php echo esc_url( get_term_link( $ecodesk_t ) ); ?>"><?php echo $ecodesk_e( $ecodesk_t->name ); ?></a></h3><code><?php echo $ecodesk_e( wp_make_link_relative( get_term_link( $ecodesk_t ) ) ); ?></code><ul>
	<?php foreach ( wc_get_products( array( 'category' => array( $ecodesk_t->slug ), 'limit' => -1, 'orderby' => 'menu_order', 'order' => 'ASC' ) ) as $ecodesk_p ) : ?>
<li><a href="<?php echo esc_url( get_permalink( $ecodesk_p->get_id() ) ); ?>"><?php echo $ecodesk_e( $ecodesk_p->get_name() ); ?></a><span class="pill ok">Live</span></li>
	<?php endforeach; ?>
</ul></div>
<?php endforeach; ?>
<div class="arch-col planned"><h3><?php echo $ecodesk_e( $ecodesk_planned['name'] ); ?></h3><code>/categories/ergonomic-stands/ (not built)</code><ul>
<?php foreach ( $ecodesk_planned['items'] as $ecodesk_x ) : ?><li><span><?php echo $ecodesk_e( $ecodesk_x ); ?></span><span class="pill plan">Planned</span></li><?php endforeach; ?>
</ul></div>
</div></section>

<section class="section" id="templates"><div class="section-head"><div><span class="eyebrow">05 &middot; Templates</span><h2>Category and product templates</h2><p>Theme files <code>woocommerce/archive-product.php</code> and <code>woocommerce/single-product.php</code>.</p></div></div>
<div class="anatomy">
<div><h3>Category template</h3><ol><li>Breadcrumb (visible + BreadcrumbList)</li><li>H1 + unique intro for browsing intent</li><li>Material filter and price sort (WooCommerce parameters, crawl-controlled)</li><li>Product grid with material, price and stock</li><li>Pagination (self-referencing canonical on /page/2/)</li><li>Buying advice, comparison H2s and FAQ</li><li>Guide and sibling-category links</li></ol>
<?php $ecodesk_sample = get_term_by( 'slug', 'desk-mats-pads', 'product_cat' ); ?>
<?php if ( $ecodesk_sample ) : ?><a class="link-arrow" href="<?php echo esc_url( get_term_link( $ecodesk_sample ) ); ?>">Sample: Desk Mats &amp; Pads <?php echo ecodesk_icon( 'arrow' ); // phpcs:ignore ?></a><?php endif; ?></div>
<div><h3>Product template</h3><ol><li>Breadcrumb and category link</li><li>Descriptive H1 (material + item type)</li><li>Key facts, indicative price, stock, variants on one URL</li><li>Disabled checkout + prototype notice</li><li>Overview, use cases, specification table</li><li>Lifecycle &amp; care, shipping assumptions, FAQ</li><li>Related products with a stated reason</li></ol>
<?php $ecodesk_sample = ecodesk_product_by_slug( 'natural-cork-desk-mat' ); ?>
<?php if ( $ecodesk_sample ) : ?><a class="link-arrow" href="<?php echo esc_url( get_permalink( $ecodesk_sample->get_id() ) ); ?>">Sample: Natural Cork Desk Mat <?php echo ecodesk_icon( 'arrow' ); // phpcs:ignore ?></a><?php endif; ?></div>
</div></section>

<section class="section" id="urls"><div class="section-head"><div><span class="eyebrow">06 &middot; URL &amp; parameter policy</span><h2>What is crawlable, and why</h2></div><a class="link-arrow" href="<?php echo esc_url( home_url( '/robots.txt' ) ); ?>">View robots.txt <?php echo ecodesk_icon( 'arrow' ); // phpcs:ignore ?></a></div>
<div class="table-scroll"><table><thead><tr><th>URL type</th><th>Example</th><th>Canonical</th><th>Indexing</th><th>robots.txt</th><th>Sitemap</th></tr></thead><tbody>
<?php
$ecodesk_policy = array(
	array( 'Category', '/categories/{slug}/', 'Self', 'Index', 'Allowed', 'Included' ),
	array( 'Product', '/products/{slug}/', 'Self', 'Index', 'Allowed', 'Included' ),
	array( 'Sort', '?orderby=price', 'Clean category', 'noindex, follow', 'Disallow /*?*orderby=', 'Excluded' ),
	array( 'Filter', '?filter_material=bamboo', 'Clean category', 'noindex, follow', 'Disallow /*?*filter_', 'Excluded' ),
	array( 'Variant', '?attribute_pa_size=medium', 'Base product', 'Index (canonicalised)', 'Allowed', 'Excluded' ),
	array( 'Search', '/?s=cork&post_type=product', 'None', 'noindex, follow', 'Disallow /*?s=', 'Excluded' ),
	array( 'Pagination', '/categories/{slug}/page/2/', 'Self', 'Index', 'Allowed', 'Excluded' ),
	array( 'Out of stock', '/products/plantable-seed-ink-pens/', 'Self', 'Index (HTTP 200)', 'Allowed', 'Included' ),
	array( 'Cart / checkout / account', '/cart/', 'n/a (302 to home)', 'n/a', 'Disallowed', 'Excluded' ),
);
foreach ( $ecodesk_policy as $ecodesk_row ) {
	echo '<tr><th scope="row">' . $ecodesk_e( $ecodesk_row[0] ) . '</th><td><code>' . $ecodesk_e( $ecodesk_row[1] ) . '</code></td>';
	foreach ( array_slice( $ecodesk_row, 2 ) as $ecodesk_cell ) {
		echo '<td>' . $ecodesk_e( $ecodesk_cell ) . '</td>';
	}
	echo '</tr>';
}
?>
</tbody></table></div>
<p class="muted" style="margin-top:12px">Filters only subset the same products, so they are blocked to save crawl budget; variants stay on one URL so pages do not compete; out-of-stock pages stay live with <code>OutOfStock</code> markup and alternatives.</p></section>

<section class="section" id="schema"><div class="section-head"><div><span class="eyebrow">07 &middot; Structured-data tests</span><h2>Product + BreadcrumbList, validated</h2><p>Rich-result eligibility is never guaranteed; validity and consistency with the visible page are the goal.</p></div></div>
<?php
if ( $ecodesk_audit ) :
	$ecodesk_errors = count( array_filter( $ecodesk_audit['issues'] ?? array(), static fn( $i ) => 'error' === $i['severity'] ) );
	?>
<p class="callout">Latest crawl audit (<?php echo $ecodesk_e( strtok( (string) ( $ecodesk_audit['mode'] ?? '' ), ' ' ) ); ?>, <?php echo $ecodesk_e( $ecodesk_audit['site_url'] ?? '' ); ?>): <strong><?php echo count( $ecodesk_audit['schema'] ?? array() ); ?> Product entities</strong> parsed, <strong><?php echo $ecodesk_e( $ecodesk_errors ); ?> errors</strong>. Visible price, breadcrumb and availability are compared with the markup.</p>
<?php endif; ?>
<div class="table-scroll"><table><thead><tr><th>Page</th><th>Schema types</th><th>Test on the live URL</th></tr></thead><tbody>
<?php
foreach ( $ecodesk_tests as $ecodesk_row ) :
	if ( is_wp_error( $ecodesk_row[0] ) ) {
		continue;
	}
	$ecodesk_enc = rawurlencode( $ecodesk_row[0] );
	?>
<tr><td><a href="<?php echo esc_url( $ecodesk_row[0] ); ?>"><?php echo $ecodesk_e( wp_make_link_relative( $ecodesk_row[0] ) ); ?></a></td><td><?php echo $ecodesk_e( $ecodesk_row[1] ); ?></td>
<td><a href="https://search.google.com/test/rich-results?url=<?php echo esc_attr( $ecodesk_enc ); ?>" rel="nofollow noopener" target="_blank">Rich Results Test</a> &middot; <a href="https://validator.schema.org/#url=<?php echo esc_attr( $ecodesk_enc ); ?>" rel="nofollow noopener" target="_blank">Schema validator</a></td></tr>
<?php endforeach; ?>
</tbody></table></div></section>

<section class="section" id="crawl"><div class="section-head"><div><span class="eyebrow">08 &middot; Crawl comparison</span><h2>Before vs after crawl controls</h2></div></div>
<?php
if ( $ecodesk_audit ) :
	$ecodesk_b = $ecodesk_audit['before'];
	$ecodesk_a = $ecodesk_audit['after'];
	?>
<div class="stats">
<div class="stat"><b><?php echo $ecodesk_e( $ecodesk_b['crawled'] ); ?> &rarr; <?php echo $ecodesk_e( $ecodesk_a['crawled'] ); ?></b><span>URLs fetched by a crawler</span></div>
<div class="stat"><b><?php echo $ecodesk_e( $ecodesk_b['indexable'] ); ?> &rarr; <?php echo $ecodesk_e( $ecodesk_a['indexable'] ); ?></b><span>Indexable URLs (after = sitemap)</span></div>
<div class="stat"><b><?php echo count( $ecodesk_b['duplicate_groups'] ); ?> &rarr; <?php echo count( $ecodesk_a['duplicate_groups'] ); ?></b><span>Duplicate-content groups</span></div>
<div class="stat"><b><?php echo count( (array) $ecodesk_a['blocked'] ); ?></b><span>Filter/sort URLs blocked by robots.txt</span></div>
</div>
<p class="muted" style="margin-top:14px"><strong>Before</strong> = the same site crawled while ignoring robots.txt, canonical and meta robots (a store without crawl controls). <strong>After</strong> = controls respected. Source: <code><?php echo $ecodesk_e( $ecodesk_audit['site_url'] ?? '' ); ?></code>. Update with <code>python tools/audit.py --live <?php echo $ecodesk_e( home_url() ); ?></code> and upload the result in Tools &rarr; EcoDesk.</p>
<?php else : ?>
<p class="callout">Run <code>python tools/audit.py --live <?php echo $ecodesk_e( home_url() ); ?></code> and upload <code>reports/audit-results.json</code> in Tools &rarr; EcoDesk to show the crawl comparison here.</p>
<?php endif; ?>
</section>

<section class="section" id="ethics"><div class="section-head"><div><span class="eyebrow">09 &middot; Ethics &amp; scope</span><h2>Truthful by design</h2></div></div>
<ul class="checklist">
<?php
foreach ( array(
	'No ratings, reviews or review markup anywhere on the site (WooCommerce reviews are switched off)',
	'Prices labelled "indicative prototype price"; stock and shipping labelled as assumptions',
	'No certification claims (FSC, organic, etc.) without a certificate',
	'Material limits disclosed: PLA binders, polyester blends, plastic ink refills',
	'"Transactions are disabled" notice on every page; cart and checkout are switched off',
	'Structured data generated only from information visible on the page',
	'Original copy and original illustrations; no supplier text or photos',
	'No tracking cookies or personal-data collection; customer registration disabled',
) as $ecodesk_x ) :
	?>
<li><?php echo ecodesk_icon( 'check' ); // phpcs:ignore ?><span><?php echo $ecodesk_e( $ecodesk_x ); ?></span></li>
<?php endforeach; ?>
</ul></section>

<section class="section" id="package"><div class="section-head"><div><span class="eyebrow">10 &middot; Submission package</span><h2>Where each deliverable lives</h2><p>Repository documents: <code>docs/</code> (policy, maps, demo script), <code>reports/</code> (audit) and <code>wordpress/</code> (theme, plugin, setup guide).</p></div></div>
<ul class="checklist">
<?php
foreach ( array(
	'Persona and journey sheet' => '#personas',
	'Query map'                 => '#queries',
	'Catalogue architecture'    => '#architecture',
	'URL / parameter policy'    => '#urls',
	'Working prototype'         => home_url( '/' ),
	'Category and product templates' => '#templates',
	'Implemented sample pages'  => '#architecture',
	'Structured-data tests'     => '#schema',
	'Crawl comparison'          => '#crawl',
	'Report and demonstration'  => '#package',
) as $ecodesk_label => $ecodesk_href ) :
	?>
<li><?php echo ecodesk_icon( 'check' ); // phpcs:ignore ?><a href="<?php echo esc_url( $ecodesk_href ); ?>"><?php echo $ecodesk_e( $ecodesk_label ); ?></a></li>
<?php endforeach; ?>
</ul></section>
</div>
<?php
get_footer();
