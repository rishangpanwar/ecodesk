<?php
/**
 * Template helpers for the EcoDesk theme. Markup mirrors the static prototype so the same
 * CSS, JavaScript and audit checks apply to both versions.
 */

defined( 'ABSPATH' ) || exit;

// The theme still renders (without catalogue data) if EcoDesk Core is not active.
if ( ! function_exists( 'ecodesk_data' ) ) {
	function ecodesk_data(): array {
		return array();
	}
	function ecodesk_about_slug(): string {
		return 'about';
	}
	function ecodesk_notice(): string {
		return 'Academic SEO prototype: transactions are disabled.';
	}
	function ecodesk_breadcrumb_trail(): array {
		return array( array( 'Home', home_url( '/' ) ), array( wp_get_document_title(), '' ) );
	}
	function ecodesk_categories(): array {
		$terms = get_terms( array( 'taxonomy' => 'product_cat', 'hide_empty' => true ) );
		return is_wp_error( $terms ) ? array() : $terms;
	}
	function ecodesk_product_by_slug( string $slug ): ?WC_Product {
		$post = get_page_by_path( $slug, OBJECT, 'product' );
		return $post && function_exists( 'wc_get_product' ) ? ( wc_get_product( $post ) ?: null ) : null;
	}
	function ecodesk_primary_category( WC_Product $product ): ?WP_Term {
		$terms = get_the_terms( $product->get_id(), 'product_cat' );
		return ( $terms && ! is_wp_error( $terms ) ) ? $terms[0] : null;
	}
	function ecodesk_price_range( WC_Product $product ): array {
		return array( (float) $product->get_price(), (float) $product->get_price() );
	}
	function ecodesk_default_price( WC_Product $product ): float {
		return (float) $product->get_price();
	}
	add_action(
		'admin_notices',
		static function () {
			echo '<div class="notice notice-warning"><p>The <strong>EcoDesk</strong> theme works with the <strong>EcoDesk Core</strong> plugin. Activate it, then run Tools &rarr; EcoDesk &rarr; Import.</p></div>';
		}
	);
}

function ecodesk_icon( string $name ): string {
	$icons = array(
		'leaf'    => '<path d="M5 19c0-8 6-14 15-14-1 9-6 14-13 14"/><path d="M5 20c3-4 6-7 10-9"/>',
		'search'  => '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
		'arrow'   => '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
		'info'    => '<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 8h.01"/>',
		'check'   => '<path d="m5 12 4.5 4.5L19 7"/>',
		'layers'  => '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 13 9 5 9-5"/>',
		'recycle' => '<path d="M7 19H4.5a2 2 0 0 1-1.7-3l2.3-4"/><path d="M11 19h8.5a2 2 0 0 0 1.7-3l-1.6-2.8"/><path d="m14 16-3 3 3 3"/><path d="M8.3 7.6 10.3 4a2 2 0 0 1 3.4 0l2.1 3.6"/><path d="m4.4 9.7 2.9-2.2 1 3.5"/><path d="m16.8 10.9-1-3.5 3.5-.9"/>',
		'truck'   => '<path d="M3 6h11v10H3z"/><path d="M14 10h4l3 3v3h-7"/><circle cx="7" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/>',
		'shield'  => '<path d="M12 3 4.5 6v6c0 4.5 3.2 7.8 7.5 9 4.3-1.2 7.5-4.5 7.5-9V6z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
		'lock'    => '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
		'book'    => '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5"/>',
		'target'  => '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
		'alert'   => '<path d="M12 3 2 20h20z"/><path d="M12 10v4"/><path d="M12 17h.01"/>',
	);
	return '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
		. ( $icons[ $name ] ?? '' ) . '</svg>';
}

function ecodesk_inr( float $amount ): string {
	return '₹' . number_format( $amount, 0 );
}

function ecodesk_logo(): string {
	return sprintf(
		'<a class="logo" href="%s"><img src="%s" alt="" width="34" height="34"><span>%s<small>Sustainable desk goods</small></span></a>',
		esc_url( home_url( '/' ) ),
		esc_url( get_template_directory_uri() . '/assets/img/favicon.svg' ),
		esc_html( get_bloginfo( 'name' ) )
	);
}

function ecodesk_breadcrumb(): string {
	$trail = ecodesk_breadcrumb_trail();
	$items = '';
	foreach ( $trail as $i => $crumb ) {
		$items .= ( $i === count( $trail ) - 1 || ! $crumb[1] )
			? '<li><span aria-current="page">' . esc_html( $crumb[0] ) . '</span></li>'
			: '<li><a href="' . esc_url( $crumb[1] ) . '">' . esc_html( $crumb[0] ) . '</a></li>';
	}
	return '<nav class="breadcrumb" aria-label="Breadcrumb"><ol>' . $items . '</ol></nav>';
}

/** <img> for an attachment with explicit width/height (prevents layout shift). */
function ecodesk_attachment_img( int $id, string $alt = '', bool $eager = false, string $size = 'large' ): string {
	if ( ! $id ) {
		return '';
	}
	$attrs = array(
		'alt'      => $alt ?: (string) get_post_meta( $id, '_wp_attachment_image_alt', true ),
		'decoding' => 'async',
	);
	if ( $eager ) {
		$attrs['fetchpriority'] = 'high';
		$attrs['loading']       = 'eager';
	} else {
		$attrs['loading'] = 'lazy';
	}
	return wp_get_attachment_image( $id, $size, false, $attrs );
}

function ecodesk_media_img( string $file, string $alt, bool $eager = false ): string {
	$map = get_option( 'ecodesk_media', array() );
	return empty( $map[ $file ] ) ? '' : ecodesk_attachment_img( (int) $map[ $file ], $alt, $eager );
}

function ecodesk_product_material( WC_Product $product ): string {
	$terms = wc_get_product_terms( $product->get_id(), 'pa_material', array( 'fields' => 'names' ) );
	return $terms ? (string) $terms[0] : '';
}

function ecodesk_availability_badge( WC_Product $product ): string {
	return $product->is_in_stock() ? '<span class="badge">In stock</span>' : '<span class="badge out">Out of stock</span>';
}

function ecodesk_product_card( WC_Product $product, string $reason = '', string $heading = 'h3' ): string {
	list( $min, $max ) = function_exists( 'ecodesk_price_range' ) ? ecodesk_price_range( $product ) : array( (float) $product->get_price(), (float) $product->get_price() );
	$term     = function_exists( 'ecodesk_primary_category' ) ? ecodesk_primary_category( $product ) : null;
	$material = ecodesk_product_material( $product );
	$text     = $reason ? '<p class="reason">' . esc_html( $reason ) . '</p>' : '<p>' . esc_html( wp_strip_all_tags( $product->get_short_description() ) ) . '</p>';
	return sprintf(
		'<li class="card"><div class="card-media">%1$s%2$s</div><div class="card-body"><span class="card-cat">%3$s</span><%4$s><a href="%5$s">%6$s</a></%4$s>%7$s<p class="price-row"><span class="price">%8$s%9$s</span>%10$s</p></div></li>',
		ecodesk_attachment_img( (int) $product->get_image_id(), '', false, 'medium_large' ),
		$material ? '<span class="card-tag">' . esc_html( $material ) . '</span>' : '',
		esc_html( $term ? $term->name : '' ),
		tag_escape( $heading ),
		esc_url( get_permalink( $product->get_id() ) ),
		esc_html( $product->get_name() ),
		$text,
		$min !== $max ? 'From ' : '',
		esc_html( ecodesk_inr( $min ) ),
		ecodesk_availability_badge( $product )
	);
}

function ecodesk_faq( array $faq, string $heading = 'Frequently asked questions', string $id = '' ): string {
	if ( ! $faq ) {
		return '';
	}
	$out = '<h2' . ( $id ? ' id="' . esc_attr( $id ) . '" class="pdp-section"' : '' ) . '>' . esc_html( $heading ) . '</h2>';
	foreach ( $faq as $qa ) {
		$out .= '<details><summary>' . esc_html( $qa[0] ) . '</summary><p>' . esc_html( $qa[1] ) . '</p></details>';
	}
	return $out;
}

function ecodesk_trust_strip(): string {
	$items = array(
		array( 'layers', 'Materials disclosed', 'Binders, blends and finishes listed' ),
		array( 'recycle', 'End-of-life guidance', 'Care and disposal on every product' ),
		array( 'shield', 'No fake reviews', 'No ratings until real ones exist' ),
		array( 'lock', 'Checkout disabled', 'Prototype: nothing can be bought' ),
	);
	$out = '<div class="trust">';
	foreach ( $items as $i ) {
		$out .= '<div>' . ecodesk_icon( $i[0] ) . '<span><strong>' . esc_html( $i[1] ) . '</strong>' . esc_html( $i[2] ) . '</span></div>';
	}
	return $out . '</div>';
}

function ecodesk_guide_page( string $slug ): ?WP_Post {
	return get_page_by_path( 'guides/' . $slug, OBJECT, 'page' ) ?: null;
}
