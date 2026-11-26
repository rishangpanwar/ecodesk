<?php
/**
 * Shared helpers used by the plugin and the EcoDesk theme.
 */

defined( 'ABSPATH' ) || exit;

/** Catalogue data shipped with the plugin (same file the static build uses). */
function ecodesk_data(): array {
	static $data = null;
	if ( null === $data ) {
		$file = ECODESK_CORE_DIR . 'data/catalogue.json';
		$data = is_readable( $file ) ? json_decode( (string) file_get_contents( $file ), true ) : array();
		$data = is_array( $data ) ? $data : array();
	}
	return $data;
}

/** Latest crawl audit: an uploaded copy wins over the one bundled with the plugin. */
function ecodesk_audit_results(): ?array {
	$uploads = wp_upload_dir( null, false );
	$files   = array(
		trailingslashit( $uploads['basedir'] ) . 'ecodesk/audit-results.json',
		ECODESK_CORE_DIR . 'data/audit-results.json',
	);
	foreach ( $files as $file ) {
		if ( is_readable( $file ) ) {
			$json = json_decode( (string) file_get_contents( $file ), true );
			if ( is_array( $json ) ) {
				return $json;
			}
		}
	}
	return null;
}

/** Slug of the About Us page (it moved from /sustainability/ to /about/ in Milestone II). */
function ecodesk_about_slug(): string {
	return (string) ( ecodesk_data()['about']['slug'] ?? 'about' );
}

/**
 * Escape text and turn [anchor](target) into links. Targets: product:slug, category:slug,
 * guide:slug, page:/path/ or an absolute https:// URL (editorial links, no rel="nofollow").
 */
function ecodesk_inline( string $text ): string {
	$out = '';
	$pos = 0;
	if ( preg_match_all( '/\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)/', $text, $matches, PREG_SET_ORDER | PREG_OFFSET_CAPTURE ) ) {
		foreach ( $matches as $m ) {
			$out   .= esc_html( substr( $text, $pos, $m[0][1] - $pos ) );
			$label  = $m[1][0];
			$target = $m[2][0];
			if ( preg_match( '#^https?://#', $target ) ) {
				$url = $target;
			} else {
				list( $kind, $slug ) = array_pad( explode( ':', $target, 2 ), 2, '' );
				$url = ecodesk_target_url( $kind, $slug );
			}
			$out .= '<a href="' . esc_url( $url ) . '">' . esc_html( $label ) . '</a>';
			$pos  = $m[0][1] + strlen( $m[0][0] );
		}
	}
	return $out . esc_html( substr( $text, $pos ) );
}

/** Text with link markup removed. */
function ecodesk_plain_links( string $text ): string {
	return (string) preg_replace( '/\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)/', '$1', $text );
}

/** Permalink for an internal link target (product, category, guide or a site path). */
function ecodesk_target_url( string $kind, string $slug ): string {
	if ( 'product' === $kind ) {
		$product = ecodesk_product_by_slug( $slug );
		return $product ? get_permalink( $product->get_id() ) : home_url( '/' );
	}
	if ( 'category' === $kind ) {
		$term = get_term_by( 'slug', $slug, 'product_cat' );
		$link = $term ? get_term_link( $term ) : home_url( '/' );
		return is_wp_error( $link ) ? home_url( '/' ) : $link;
	}
	if ( 'guide' === $kind ) {
		$page = get_page_by_path( 'guides/' . $slug, OBJECT, 'page' );
		return $page ? get_permalink( $page ) : home_url( '/guides/' );
	}
	return home_url( '/' . ltrim( $slug, '/' ) );
}

function ecodesk_notice(): string {
	return ecodesk_data()['site']['notice'] ?? 'Academic SEO prototype: transactions are disabled.';
}

function ecodesk_has_seo_plugin(): bool {
	return defined( 'RANK_MATH_VERSION' ) || defined( 'WPSEO_VERSION' );
}

function ecodesk_product_by_slug( string $slug ): ?WC_Product {
	$post = get_page_by_path( $slug, OBJECT, 'product' );
	$product = $post ? wc_get_product( $post ) : false;
	return $product ?: null;
}

function ecodesk_page_by_slug( string $path ): ?WP_Post {
	return get_page_by_path( $path, OBJECT, 'page' ) ?: null;
}

/** URL of an imported image, falling back to the copy inside the plugin. */
function ecodesk_media_url( string $file, string $size = 'large' ): string {
	$map = get_option( 'ecodesk_media', array() );
	if ( ! empty( $map[ $file ] ) ) {
		$url = wp_get_attachment_image_url( (int) $map[ $file ], $size );
		if ( $url ) {
			return $url;
		}
	}
	return ECODESK_CORE_URL . 'assets/images/' . preg_replace( '/\.svg$/', '.webp', $file );
}

/** Product categories in catalogue order, without WooCommerce's default "Uncategorized". */
function ecodesk_categories(): array {
	$terms = get_terms(
		array(
			'taxonomy'   => 'product_cat',
			'hide_empty' => false,
			'exclude'    => array( (int) get_option( 'default_product_cat' ) ),
			'meta_key'   => 'order',
			'orderby'    => 'meta_value_num',
			'order'      => 'ASC',
		)
	);
	return is_wp_error( $terms ) ? array() : $terms;
}

function ecodesk_primary_category( WC_Product $product ): ?WP_Term {
	$id    = $product->get_parent_id() ?: $product->get_id();
	$terms = get_the_terms( $id, 'product_cat' );
	return ( $terms && ! is_wp_error( $terms ) ) ? $terms[0] : null;
}

/** [min, max] price across variations, or [price, price] for simple products. */
function ecodesk_price_range( WC_Product $product ): array {
	if ( $product->is_type( 'variable' ) ) {
		$prices = $product->get_variation_prices( true )['price'] ?? array();
		if ( $prices ) {
			return array( (float) min( $prices ), (float) max( $prices ) );
		}
	}
	$price = (float) $product->get_price();
	return array( $price, $price );
}

/** Price of the first (default) variation, which is the one shown when the page loads. */
function ecodesk_default_price( WC_Product $product ): float {
	if ( $product->is_type( 'variable' ) ) {
		$children = $product->get_children();
		if ( $children ) {
			$first = wc_get_product( $children[0] );
			if ( $first ) {
				return (float) $first->get_price();
			}
		}
	}
	return (float) $product->get_price();
}

/** Query parameters that only re-sort or subset a listing (never indexable). */
function ecodesk_is_parameter_view(): bool {
	foreach ( array_keys( $_GET ) as $key ) { // phpcs:ignore WordPress.Security.NonceVerification
		$key = (string) $key;
		if ( in_array( $key, array( 'orderby', 'sort', 's', 'min_price', 'max_price', 'add-to-cart', 'rating_filter' ), true )
			|| str_starts_with( $key, 'filter_' ) || str_starts_with( $key, 'query_type_' ) ) {
			return true;
		}
	}
	return false;
}

function ecodesk_crumb_name( int $post_id ): string {
	$name = (string) get_post_meta( $post_id, '_ecodesk_crumb', true );
	return $name ?: get_the_title( $post_id );
}

/**
 * Breadcrumb trail for the current request as [name, url] pairs. The theme prints it and
 * the schema module turns the same array into BreadcrumbList, so the two always match.
 */
function ecodesk_breadcrumb_trail(): array {
	$trail = array( array( 'Home', home_url( '/' ) ) );
	if ( is_front_page() ) {
		return $trail;
	}
	if ( is_search() ) {
		$trail[] = array( 'Search results', '' );
	} elseif ( function_exists( 'is_product' ) && is_product() ) {
		$product = wc_get_product( get_queried_object_id() );
		$term    = $product ? ecodesk_primary_category( $product ) : null;
		if ( $term ) {
			$trail[] = array( $term->name, get_term_link( $term ) );
		}
		$trail[] = array( get_the_title( get_queried_object_id() ), get_permalink( get_queried_object_id() ) );
	} elseif ( function_exists( 'is_product_category' ) && is_product_category() ) {
		$term    = get_queried_object();
		$trail[] = array( $term->name, get_term_link( $term ) );
	} elseif ( function_exists( 'is_shop' ) && is_shop() ) {
		$trail[] = array( 'All products', get_permalink( wc_get_page_id( 'shop' ) ) );
	} elseif ( is_page() ) {
		$id = get_queried_object_id();
		foreach ( array_reverse( get_post_ancestors( $id ) ) as $ancestor ) {
			$trail[] = array( ecodesk_crumb_name( (int) $ancestor ), get_permalink( $ancestor ) );
		}
		$trail[] = array( ecodesk_crumb_name( $id ), get_permalink( $id ) );
	} elseif ( is_404() ) {
		$trail[] = array( 'Page not found', '' );
	}
	return array_map(
		static fn( $c ) => array( ecodesk_plain( (string) $c[0] ), is_wp_error( $c[1] ) ? '' : (string) $c[1] ),
		$trail
	);
}

/** Plain text for names WordPress stores with HTML entities (e.g. "Mats &amp; Pads"). */
function ecodesk_plain( string $text ): string {
	return html_entity_decode( wp_strip_all_tags( $text ), ENT_QUOTES | ENT_HTML5, 'UTF-8' );
}
