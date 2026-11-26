<?php
/**
 * Product page. Overrides woocommerce/templates/single-product.php.
 *
 * Variants are chosen with radio buttons on this one URL; the price updates in place and
 * the canonical tag never changes. There is no add-to-cart form (catalogue mode).
 */

defined( 'ABSPATH' ) || exit;

get_header();

while ( have_posts() ) :
	the_post();
	$ecodesk_product = wc_get_product( get_the_ID() );
	if ( ! $ecodesk_product ) {
		continue;
	}
	$ecodesk_id        = $ecodesk_product->get_id();
	$ecodesk_term      = ecodesk_primary_category( $ecodesk_product );
	$ecodesk_specs     = (array) get_post_meta( $ecodesk_id, '_ecodesk_specs', true );
	$ecodesk_uses      = (array) get_post_meta( $ecodesk_id, '_ecodesk_use_cases', true );
	$ecodesk_life      = (array) get_post_meta( $ecodesk_id, '_ecodesk_lifecycle', true );
	$ecodesk_faq       = array_filter( (array) get_post_meta( $ecodesk_id, '_ecodesk_faq', true ) );
	$ecodesk_related   = (array) get_post_meta( $ecodesk_id, '_ecodesk_related', true );
	$ecodesk_material  = (string) get_post_meta( $ecodesk_id, '_ecodesk_material', true );
	$ecodesk_param     = (string) get_post_meta( $ecodesk_id, '_ecodesk_variant', true );
	$ecodesk_guide     = $ecodesk_term ? ecodesk_guide_page( (string) get_term_meta( $ecodesk_term->term_id, '_ecodesk_guide', true ) ) : null;
	$ecodesk_notice    = ecodesk_notice();

	// Key facts: material + up to two size-type specifications.
	$ecodesk_facts = array( array( 'Material', trim( explode( ',', $ecodesk_material )[0] ) ) );
	foreach ( array_filter( $ecodesk_specs ) as $ecodesk_spec ) {
		if ( count( $ecodesk_facts ) < 3 && preg_match( '/^(Dimensions|Size|Outer size|Pages|Pack|Contents|Lengths|Shapes|Diameter)/', $ecodesk_spec[0] ) ) {
			$ecodesk_facts[] = array( preg_replace( '/ \(.*$/', '', $ecodesk_spec[0] ), $ecodesk_spec[1] );
		}
	}
	$ecodesk_jump = array( 'overview' => 'Overview', 'specifications' => 'Specifications', 'care' => 'Care & lifecycle', 'shipping' => 'Shipping' );
	if ( $ecodesk_faq ) {
		$ecodesk_jump['faq'] = 'FAQ';
	}
	?>
<div class="wrap">
	<?php echo ecodesk_breadcrumb(); // phpcs:ignore ?>
<div class="pdp">
<figure class="gallery" style="margin:0"><div class="gallery-main"><?php echo ecodesk_attachment_img( (int) $ecodesk_product->get_image_id(), '', true ); // phpcs:ignore ?></div>
<figcaption>Product illustration. Colours and grain of natural materials vary.</figcaption></figure>
<div class="pdp-info">
	<?php if ( $ecodesk_term ) : ?><a class="pdp-cat" href="<?php echo esc_url( get_term_link( $ecodesk_term ) ); ?>"><?php echo esc_html( $ecodesk_term->name ); ?></a><?php endif; ?>
<h1><?php echo esc_html( $ecodesk_product->get_name() ); ?></h1>
<p class="lead"><?php echo esc_html( wp_strip_all_tags( $ecodesk_product->get_short_description() ) ); ?></p>
<ul class="facts"><?php foreach ( $ecodesk_facts as $ecodesk_f ) : ?><li><strong><?php echo esc_html( $ecodesk_f[1] ); ?></strong><?php echo esc_html( $ecodesk_f[0] ); ?></li><?php endforeach; ?></ul>
<div class="buybox">
<div class="buybox-row"><span class="price" data-price><?php echo esc_html( ecodesk_inr( ecodesk_default_price( $ecodesk_product ) ) ); ?></span><span class="price-note">Indicative prototype price</span></div>
<div class="buybox-row"><?php echo ecodesk_availability_badge( $ecodesk_product ); // phpcs:ignore ?><span class="sku">SKU <?php echo esc_html( $ecodesk_product->get_sku() ); ?></span></div>
	<?php
	if ( $ecodesk_product->is_type( 'variable' ) && $ecodesk_param ) :
		$ecodesk_tax   = wc_attribute_taxonomy_name( $ecodesk_param );
		$ecodesk_query = 'attribute_' . $ecodesk_tax;
		?>
<fieldset class="variants" data-variants="<?php echo esc_attr( $ecodesk_query ); ?>"><legend><?php echo esc_html( wc_attribute_label( $ecodesk_tax ) ); ?></legend><div class="variant-options">
		<?php
		foreach ( $ecodesk_product->get_children() as $ecodesk_i => $ecodesk_child_id ) :
			$ecodesk_child = wc_get_product( $ecodesk_child_id );
			if ( ! $ecodesk_child ) {
				continue;
			}
			$ecodesk_value = (string) $ecodesk_child->get_attribute( $ecodesk_tax );
			$ecodesk_slug  = (string) ( $ecodesk_child->get_attributes()[ $ecodesk_tax ] ?? '' );
			?>
<label><input type="radio" name="<?php echo esc_attr( $ecodesk_query ); ?>" value="<?php echo esc_attr( $ecodesk_slug ); ?>" data-price="<?php echo esc_attr( (string) (float) $ecodesk_child->get_price() ); ?>" data-default="<?php echo 0 === $ecodesk_i ? 'true' : 'false'; ?>"<?php checked( 0, $ecodesk_i ); ?>><?php echo esc_html( $ecodesk_value ); ?></label>
		<?php endforeach; ?>
</div></fieldset>
	<?php endif; ?>
<button class="btn" type="button" disabled><?php echo ecodesk_icon( 'lock' ); // phpcs:ignore ?> Checkout disabled in this prototype</button>
<p class="disabled-note"><?php echo ecodesk_icon( 'info' ); // phpcs:ignore ?><span><?php echo esc_html( $ecodesk_notice ); ?></span></p>
<ul class="assurances"><li><?php echo ecodesk_icon( 'truck' ); // phpcs:ignore ?>Assumed dispatch within India in 3–5 working days</li><li><?php echo ecodesk_icon( 'recycle' ); // phpcs:ignore ?>Assumed plastic-free recycled cardboard packaging</li></ul>
</div>
	<?php
	if ( ! $ecodesk_product->is_in_stock() ) :
		$ecodesk_alts = array();
		foreach ( array_slice( $ecodesk_related, 0, 2 ) as $ecodesk_r ) {
			$ecodesk_alt = ecodesk_product_by_slug( $ecodesk_r[0] );
			if ( $ecodesk_alt ) {
				$ecodesk_alts[] = '<a href="' . esc_url( get_permalink( $ecodesk_alt->get_id() ) ) . '">' . esc_html( $ecodesk_alt->get_name() ) . '</a>';
			}
		}
		?>
<p class="callout warn">This product is currently out of stock. The page stays live so you can still read the details<?php echo $ecodesk_alts ? '; you may also like ' . implode( ' or ', $ecodesk_alts ) : ''; // phpcs:ignore ?>.</p>
	<?php endif; ?>
</div>
</div>

<nav class="jump" aria-label="On this page"><?php foreach ( $ecodesk_jump as $ecodesk_anchor => $ecodesk_label ) : ?><a href="#<?php echo esc_attr( $ecodesk_anchor ); ?>"><?php echo esc_html( $ecodesk_label ); ?></a><?php endforeach; ?></nav>
<div class="two-col" style="margin-top:16px">
<div class="prose">
<h2 id="overview" class="pdp-section">Product overview</h2>
	<?php echo wp_kses_post( wpautop( $ecodesk_product->get_description() ) ); ?>
	<?php if ( $ecodesk_uses ) : ?>
<h3>Best for</h3><ul><?php foreach ( $ecodesk_uses as $ecodesk_u ) : ?><li><?php echo esc_html( $ecodesk_u ); ?></li><?php endforeach; ?></ul>
	<?php endif; ?>
<h2 id="specifications" class="pdp-section">Specifications</h2>
<div class="spec"><table><tbody><?php foreach ( array_filter( $ecodesk_specs ) as $ecodesk_spec ) : ?><tr><th scope="row"><?php echo esc_html( $ecodesk_spec[0] ); ?></th><td><?php echo esc_html( $ecodesk_spec[1] ); ?></td></tr><?php endforeach; ?></tbody></table></div>
<h2 id="care" class="pdp-section">Materials, lifecycle &amp; care</h2>
<details open><summary>Circular lifecycle &amp; care guide</summary><ul><?php foreach ( $ecodesk_life as $ecodesk_l ) : ?><li><?php echo esc_html( $ecodesk_l ); ?></li><?php endforeach; ?></ul></details>
<h2 id="shipping" class="pdp-section">Shipping &amp; availability</h2>
<p>Prototype assumption: in-stock items would ship within India in 3 to 5 working days in recycled cardboard packaging without plastic fillers. No orders are taken on this site, and stock levels shown are illustrative.</p>
	<?php echo ecodesk_faq( $ecodesk_faq, 'Frequently asked questions', 'faq' ); // phpcs:ignore ?>
</div>
<aside class="aside-card"><span class="eyebrow"><?php echo ecodesk_icon( 'leaf' ); // phpcs:ignore ?> Material note</span><h2><?php echo esc_html( $ecodesk_material ); ?></h2>
	<?php if ( $ecodesk_life ) : ?><p class="muted"><?php echo esc_html( $ecodesk_life[0] ); ?></p><?php endif; ?>
	<?php if ( $ecodesk_guide ) : ?><p><a class="link-arrow" href="<?php echo esc_url( get_permalink( $ecodesk_guide ) ); ?>"><?php echo esc_html( get_the_title( $ecodesk_guide ) ); ?> <?php echo ecodesk_icon( 'arrow' ); // phpcs:ignore ?></a></p><?php endif; ?>
</aside>
</div>

	<?php if ( $ecodesk_related ) : ?>
<section class="section"><div class="section-head"><div><span class="eyebrow">Pairs well with</span><h2>Related products</h2></div>
		<?php if ( $ecodesk_term ) : ?><a class="link-arrow" href="<?php echo esc_url( get_term_link( $ecodesk_term ) ); ?>">Back to <?php echo esc_html( get_term_meta( $ecodesk_term->term_id, '_ecodesk_h1', true ) ?: $ecodesk_term->name ); ?> <?php echo ecodesk_icon( 'arrow' ); // phpcs:ignore ?></a><?php endif; ?></div>
<ul class="grid">
		<?php
		foreach ( $ecodesk_related as $ecodesk_r ) {
			$ecodesk_rp = ecodesk_product_by_slug( $ecodesk_r[0] );
			if ( $ecodesk_rp ) {
				echo ecodesk_product_card( $ecodesk_rp, $ecodesk_r[1] ); // phpcs:ignore
			}
		}
		?>
</ul></section>
	<?php endif; ?>
</div>
	<?php
endwhile;

get_footer();
