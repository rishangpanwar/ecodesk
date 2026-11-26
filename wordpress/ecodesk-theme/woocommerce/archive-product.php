<?php
/**
 * Product listings: category pages, the "All products" shop page and product search.
 * Overrides woocommerce/templates/archive-product.php.
 *
 * Filters (?filter_material=) and sorting (?orderby=) are handled by WooCommerce on the
 * server. They are plain links so the page works without JavaScript; robots.txt blocks
 * them and the canonical tag always points at the clean category URL.
 */

defined( 'ABSPATH' ) || exit;

get_header();

global $wp_query;
$ecodesk_is_cat = is_product_category();
$ecodesk_term   = $ecodesk_is_cat ? get_queried_object() : null;
$ecodesk_total  = (int) $wp_query->found_posts;
$ecodesk_base   = $ecodesk_is_cat ? get_term_link( $ecodesk_term ) : wc_get_page_permalink( 'shop' );
$ecodesk_order  = isset( $_GET['orderby'] ) ? sanitize_key( wp_unslash( $_GET['orderby'] ) ) : ''; // phpcs:ignore WordPress.Security.NonceVerification
$ecodesk_mat    = isset( $_GET['filter_material'] ) ? sanitize_title( wp_unslash( $_GET['filter_material'] ) ) : ''; // phpcs:ignore WordPress.Security.NonceVerification

/** Chip link that keeps the other active parameter. */
$ecodesk_chip = static function ( string $label, array $set, bool $active ) use ( $ecodesk_base, $ecodesk_order, $ecodesk_mat ): string {
	$args = array_filter( array_merge( array( 'filter_material' => $ecodesk_mat, 'orderby' => $ecodesk_order ), $set ) );
	$url  = $args ? add_query_arg( $args, $ecodesk_base ) : $ecodesk_base;
	return sprintf( '<a class="chip" href="%s" rel="nofollow" aria-current="%s">%s</a>', esc_url( $url ), $active ? 'true' : 'false', esc_html( $label ) );
};
?>
<div class="wrap">
<?php echo ecodesk_breadcrumb(); // phpcs:ignore ?>

<?php if ( $ecodesk_is_cat ) : ?>
<section class="cat-hero">
<div><span class="eyebrow"><?php echo esc_html( $ecodesk_term->count ); ?> products</span>
<h1><?php echo esc_html( get_term_meta( $ecodesk_term->term_id, '_ecodesk_h1', true ) ?: $ecodesk_term->name ); ?></h1>
	<?php foreach ( (array) get_term_meta( $ecodesk_term->term_id, '_ecodesk_intro', true ) as $ecodesk_p ) : ?>
<p class="lead"><?php echo esc_html( $ecodesk_p ); ?></p>
	<?php endforeach; ?></div>
<div><?php echo ecodesk_attachment_img( (int) get_term_meta( $ecodesk_term->term_id, 'thumbnail_id', true ), (string) get_term_meta( $ecodesk_term->term_id, '_ecodesk_image_alt', true ), true ); // phpcs:ignore ?></div>
</section>
<?php elseif ( is_search() ) : ?>
<h1>Search results for &ldquo;<?php echo esc_html( get_search_query() ); ?>&rdquo;</h1>
<p class="lead">Search the EcoDesk catalogue by product name or material.</p>
<?php else : ?>
<h1>All Products</h1>
<p class="lead">Every product in the EcoDesk prototype on one page. Use the search box above to find a material or product.</p>
<?php endif; ?>

<div class="toolbar">
<nav class="filters" aria-label="Filter and sort products">
<?php if ( $ecodesk_is_cat ) : ?>
<div class="group"><span class="label">Material</span>
	<?php
	echo $ecodesk_chip( 'All', array( 'filter_material' => '' ), '' === $ecodesk_mat ); // phpcs:ignore
	foreach ( (array) get_term_meta( $ecodesk_term->term_id, '_ecodesk_filters', true ) as $ecodesk_f ) {
		echo $ecodesk_chip( $ecodesk_f[1], array( 'filter_material' => $ecodesk_f[0] ), $ecodesk_mat === $ecodesk_f[0] ); // phpcs:ignore
	}
	?>
</div>
<?php endif; ?>
<?php if ( ! is_search() ) : ?>
<div class="group"><span class="label">Sort</span>
	<?php
	echo $ecodesk_chip( 'Featured', array( 'orderby' => '' ), '' === $ecodesk_order || 'menu_order' === $ecodesk_order ); // phpcs:ignore
	echo $ecodesk_chip( 'Price ↑', array( 'orderby' => 'price' ), 'price' === $ecodesk_order ); // phpcs:ignore
	echo $ecodesk_chip( 'Price ↓', array( 'orderby' => 'price-desc' ), 'price-desc' === $ecodesk_order ); // phpcs:ignore
	?>
</div>
<?php endif; ?>
</nav>
<p class="result-count"><?php echo esc_html( $ecodesk_total . ( 1 === $ecodesk_total ? ' product' : ' products' ) ); ?></p>
</div>

<?php if ( have_posts() ) : ?>
<h2 class="sr">Products<?php echo $ecodesk_is_cat ? ' in ' . esc_html( $ecodesk_term->name ) : ''; ?></h2>
<ul class="grid">
	<?php
	while ( have_posts() ) {
		the_post();
		$ecodesk_product = wc_get_product( get_the_ID() );
		if ( $ecodesk_product ) {
			echo ecodesk_product_card( $ecodesk_product ); // phpcs:ignore
		}
	}
	?>
</ul>
<?php else : ?>
<p class="callout">No products match. <a href="<?php echo esc_url( $ecodesk_base ); ?>">Clear the filters</a>.</p>
<?php endif; ?>

<?php if ( $wp_query->max_num_pages > 1 ) : ?>
<nav class="pagination" aria-label="Pagination"><?php echo wp_kses_post( paginate_links( array( 'type' => 'plain', 'prev_text' => '&larr; Previous', 'next_text' => 'Next &rarr;' ) ) ); ?></nav>
<?php else : ?>
<!-- Pagination placeholder: page 2+ would live at /page/2/ with a self-referencing canonical. -->
<nav class="pagination" aria-label="Pagination"><span aria-disabled="true">&larr; Previous</span><span class="current" aria-current="page">1</span><span aria-disabled="true">Next &rarr;</span></nav>
<?php endif; ?>

<?php
if ( $ecodesk_is_cat ) :
	$ecodesk_guide   = ecodesk_guide_page( (string) get_term_meta( $ecodesk_term->term_id, '_ecodesk_guide', true ) );
	$ecodesk_planned = (array) get_term_meta( $ecodesk_term->term_id, '_ecodesk_planned', true );
	?>
<div class="two-col">
<div class="prose">
	<?php
	if ( function_exists( 'ecodesk_sections_html' ) ) {
		echo wp_kses_post( ecodesk_sections_html( (array) get_term_meta( $ecodesk_term->term_id, '_ecodesk_sections', true ) ) );
	}
	if ( array_filter( $ecodesk_planned ) ) {
		echo '<h2>Coming to this collection</h2><p class="muted">Planned products without pages yet (not linked, not in the sitemap):</p><ul>';
		foreach ( $ecodesk_planned as $ecodesk_item ) {
			echo '<li>' . esc_html( $ecodesk_item ) . '</li>';
		}
		echo '</ul>';
	}
	echo ecodesk_faq( (array) get_term_meta( $ecodesk_term->term_id, '_ecodesk_faq', true ) ); // phpcs:ignore
	?>
</div>
<aside class="aside-card">
	<?php if ( $ecodesk_guide ) : ?>
<span class="eyebrow"><?php echo ecodesk_icon( 'book' ); // phpcs:ignore ?> Buying guide</span>
<h2><a href="<?php echo esc_url( get_permalink( $ecodesk_guide ) ); ?>"><?php echo esc_html( get_the_title( $ecodesk_guide ) ); ?></a></h2>
<p class="muted"><?php echo esc_html( get_post_meta( $ecodesk_guide->ID, '_ecodesk_meta', true ) ); ?></p>
	<?php endif; ?>
<h2>Other collections</h2><ul>
	<?php foreach ( ecodesk_categories() as $ecodesk_other ) : ?>
		<?php if ( $ecodesk_other->term_id !== $ecodesk_term->term_id ) : ?>
<li><a href="<?php echo esc_url( get_term_link( $ecodesk_other ) ); ?>"><?php echo esc_html( get_term_meta( $ecodesk_other->term_id, '_ecodesk_h1', true ) ?: $ecodesk_other->name ); ?></a></li>
		<?php endif; ?>
	<?php endforeach; ?>
</ul></aside>
</div>
<?php endif; ?>
</div>
<?php
get_footer();
