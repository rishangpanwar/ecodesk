<?php
/**
 * Homepage: hero, collections, shop-by-need (personas), product picks, guide feature, values.
 */

defined( 'ABSPATH' ) || exit;

get_header();

$ecodesk_home   = ecodesk_data()['home'] ?? array();
$ecodesk_cats   = ecodesk_categories();
$ecodesk_count  = (int) ( wp_count_posts( 'product' )->publish ?? 0 );
$ecodesk_shop   = function_exists( 'wc_get_page_permalink' ) ? wc_get_page_permalink( 'shop' ) : home_url( '/' );
$ecodesk_guides = get_page_by_path( 'guides' );
$ecodesk_about  = get_page_by_path( ecodesk_about_slug() );
$ecodesk_first  = $ecodesk_cats ? get_term_link( $ecodesk_cats[0] ) : $ecodesk_shop;
$ecodesk_picks  = array( 'bamboo-multi-tier-organizer', 'natural-cork-desk-mat', 'recycled-paper-a5-notebook', 'bamboo-cable-management-box', 'cork-wrist-rest', 'recycled-wool-felt-desk-pad', 'plantable-seed-ink-pens', 'coconut-shell-desk-bowl' );
?>
<div class="wrap">
<section class="hero">
<div><span class="eyebrow"><?php echo ecodesk_icon( 'leaf' ); // phpcs:ignore ?> For students &amp; home offices in India</span>
<h1>Sustainable desk accessories, made from <em>honest</em> materials</h1>
<?php foreach ( $ecodesk_home['intro'] ?? array() as $ecodesk_p ) : ?><p class="lead"><?php echo esc_html( $ecodesk_p ); ?></p><?php endforeach; ?>
<div class="actions"><a class="btn" href="<?php echo esc_url( is_wp_error( $ecodesk_first ) ? $ecodesk_shop : $ecodesk_first ); ?>">Shop desk organizers <?php echo ecodesk_icon( 'arrow' ); // phpcs:ignore ?></a>
<?php if ( $ecodesk_guides ) : ?><a class="btn btn-ghost" href="<?php echo esc_url( get_permalink( $ecodesk_guides ) ); ?>">Read the buying guides</a><?php endif; ?></div></div>
<div class="hero-media"><?php echo ecodesk_media_img( $ecodesk_home['image']['file'] ?? '', $ecodesk_home['image']['alt'] ?? '', true ); // phpcs:ignore ?>
<div class="hero-tag"><strong><?php echo esc_html( $ecodesk_count ); ?> products, <?php echo count( $ecodesk_cats ); ?> collections</strong>Every page lists materials, care and end-of-life.</div></div>
</section>
<?php echo ecodesk_trust_strip(); // phpcs:ignore ?>

<section class="section"><div class="section-head"><div><span class="eyebrow">Collections</span><h2>Shop by collection</h2></div><a class="link-arrow" href="<?php echo esc_url( $ecodesk_shop ); ?>">View all products <?php echo ecodesk_icon( 'arrow' ); // phpcs:ignore ?></a></div>
<ul class="tiles">
<?php
foreach ( $ecodesk_cats as $ecodesk_term ) :
	$ecodesk_materials = array_column( (array) get_term_meta( $ecodesk_term->term_id, '_ecodesk_filters', true ), 1 );
	?>
<li class="tile"><?php echo ecodesk_attachment_img( (int) get_term_meta( $ecodesk_term->term_id, 'thumbnail_id', true ), (string) get_term_meta( $ecodesk_term->term_id, '_ecodesk_image_alt', true ) ); // phpcs:ignore ?>
<div class="tile-body"><h3><a href="<?php echo esc_url( get_term_link( $ecodesk_term ) ); ?>"><?php echo esc_html( get_term_meta( $ecodesk_term->term_id, '_ecodesk_h1', true ) ?: $ecodesk_term->name ); ?></a></h3>
<p><?php echo esc_html( $ecodesk_term->count ); ?> products<?php echo $ecodesk_materials ? ' &middot; ' . esc_html( implode( ', ', $ecodesk_materials ) ) : ''; ?></p></div></li>
<?php endforeach; ?>
</ul></section>

<?php if ( ! empty( $ecodesk_home['needs'] ) ) : ?>
<section class="section"><div class="section-head"><div><span class="eyebrow">Shop by need</span><h2>Start with what you are setting up</h2></div></div>
<div class="needs">
	<?php foreach ( $ecodesk_home['needs'] as $ecodesk_need ) : ?>
<div class="need"><h3><?php echo esc_html( $ecodesk_need['title'] ); ?></h3><p class="persona"><?php echo esc_html( $ecodesk_need['text'] ); ?></p><ul>
		<?php
		foreach ( $ecodesk_need['products'] as $ecodesk_slug ) :
			$ecodesk_product = function_exists( 'ecodesk_product_by_slug' ) ? ecodesk_product_by_slug( $ecodesk_slug ) : null;
			if ( ! $ecodesk_product ) {
				continue;
			}
			$ecodesk_range = ecodesk_price_range( $ecodesk_product );
			?>
<li><a href="<?php echo esc_url( get_permalink( $ecodesk_product->get_id() ) ); ?>"><?php echo wp_get_attachment_image( $ecodesk_product->get_image_id(), 'thumbnail', false, array( 'alt' => '', 'loading' => 'lazy', 'width' => 64, 'height' => 48 ) ); ?>
<span><?php echo esc_html( $ecodesk_product->get_name() ); ?></span><small><?php echo esc_html( ecodesk_inr( $ecodesk_range[0] ) ); ?></small></a></li>
		<?php endforeach; ?>
</ul></div>
	<?php endforeach; ?>
</div></section>
<?php endif; ?>

<section class="section"><div class="section-head"><div><span class="eyebrow">Desk essentials</span><h2>Popular starting points</h2><p>Chosen to cover each collection, not ranked by sales.</p></div></div>
<ul class="grid">
<?php
foreach ( $ecodesk_picks as $ecodesk_slug ) {
	$ecodesk_product = function_exists( 'ecodesk_product_by_slug' ) ? ecodesk_product_by_slug( $ecodesk_slug ) : null;
	if ( $ecodesk_product ) {
		echo ecodesk_product_card( $ecodesk_product ); // phpcs:ignore
	}
}
?>
</ul></section>

<?php
$ecodesk_guide = ecodesk_guide_page( 'bamboo-vs-cork-desk-materials' );
if ( $ecodesk_guide ) :
	?>
<section class="section feature">
<div><?php echo ecodesk_attachment_img( (int) get_post_thumbnail_id( $ecodesk_guide ), (string) get_post_meta( $ecodesk_guide->ID, '_ecodesk_image_alt', true ) ); // phpcs:ignore ?></div>
<div><span class="eyebrow"><?php echo ecodesk_icon( 'book' ); // phpcs:ignore ?> Buying guide</span><h2><?php echo esc_html( get_the_title( $ecodesk_guide ) ); ?></h2>
<p class="lead"><?php echo esc_html( get_post_meta( $ecodesk_guide->ID, '_ecodesk_meta', true ) ); ?></p>
<a class="btn" href="<?php echo esc_url( get_permalink( $ecodesk_guide ) ); ?>">Compare materials <?php echo ecodesk_icon( 'arrow' ); // phpcs:ignore ?></a></div>
</section>
<?php endif; ?>

<section class="section"><div class="section-head"><div><span class="eyebrow">Why EcoDesk</span><h2>Sustainability you can check</h2></div>
<?php if ( $ecodesk_about ) : ?><a class="link-arrow" href="<?php echo esc_url( get_permalink( $ecodesk_about ) ); ?>">About EcoDesk <?php echo ecodesk_icon( 'arrow' ); // phpcs:ignore ?></a><?php endif; ?></div>
<div class="values">
<?php foreach ( array_map( null, array( 'layers', 'target', 'recycle' ), $ecodesk_home['why'] ?? array() ) as $ecodesk_v ) : ?>
	<?php if ( ! empty( $ecodesk_v[1] ) ) : ?>
<div class="value"><?php echo ecodesk_icon( $ecodesk_v[0] ); // phpcs:ignore ?><h3><?php echo esc_html( $ecodesk_v[1][0] ); ?></h3><p><?php echo esc_html( $ecodesk_v[1][1] ); ?></p></div>
	<?php endif; ?>
<?php endforeach; ?>
</div></section>

<?php if ( ! empty( $ecodesk_home['planned_collection'] ) ) : ?>
<section class="section planned-band"><span class="eyebrow">Coming next</span><h2><?php echo esc_html( $ecodesk_home['planned_collection']['name'] ); ?></h2>
<p class="muted">A fourth collection is planned. These products do not have pages yet, so they are not linked or listed in the sitemap.</p>
<ul><?php foreach ( $ecodesk_home['planned_collection']['items'] as $ecodesk_item ) : ?><li><?php echo esc_html( $ecodesk_item ); ?></li><?php endforeach; ?></ul></section>
<?php endif; ?>
</div>
<?php
get_footer();
