<?php
/**
 * Titles, meta descriptions, canonicals, robots directives, robots.txt and sitemap rules.
 *
 * Works on its own. If Rank Math or Yoast is active, titles and descriptions are left to
 * that plugin (the importer writes its meta keys too) and only the crawl rules are enforced.
 */

defined( 'ABSPATH' ) || exit;

/** Read an EcoDesk meta value for whatever the current request shows. */
function ecodesk_context_meta( string $key ): string {
	if ( is_front_page() ) {
		$id = (int) get_option( 'page_on_front' );
		return $id ? (string) get_post_meta( $id, $key, true ) : '';
	}
	if ( function_exists( 'is_shop' ) && is_shop() && ! is_search() ) {
		return (string) get_post_meta( wc_get_page_id( 'shop' ), $key, true );
	}
	if ( is_singular() ) {
		return (string) get_post_meta( get_queried_object_id(), $key, true );
	}
	if ( is_tax() || is_category() ) {
		return (string) get_term_meta( get_queried_object_id(), $key, true );
	}
	return '';
}

/** Canonical URL: always the clean URL, never the query-string version. */
function ecodesk_canonical_url(): string {
	if ( is_search() || is_404() ) {
		return '';
	}
	if ( is_front_page() ) {
		return home_url( '/' );
	}
	if ( function_exists( 'is_shop' ) && is_shop() ) {
		$url = get_permalink( wc_get_page_id( 'shop' ) );
	} elseif ( is_singular() ) {
		return (string) wp_get_canonical_url();
	} elseif ( is_tax() || is_category() ) {
		$url = get_term_link( get_queried_object() );
	} else {
		return '';
	}
	if ( is_wp_error( $url ) || ! $url ) {
		return '';
	}
	// Paginated listings keep their own canonical: page 2 lists different products.
	$paged = (int) get_query_var( 'paged' );
	if ( $paged > 1 ) {
		$url = trailingslashit( $url ) . user_trailingslashit( 'page/' . $paged, 'paged' );
	}
	return $url;
}

function ecodesk_should_noindex(): bool {
	if ( ecodesk_is_parameter_view() || is_search() || is_404() ) {
		return true;
	}
	if ( function_exists( 'is_shop' ) && is_shop() ) {
		return true; // "All products" is a utility page; categories own the browsing queries.
	}
	return is_singular() && get_post_meta( get_queried_object_id(), '_ecodesk_noindex', true );
}

/* ---------- Titles, descriptions, canonicals, Open Graph (no SEO plugin) ---------- */

add_filter(
	'pre_get_document_title',
	static function ( $title ) {
		if ( ecodesk_has_seo_plugin() ) {
			return $title;
		}
		return ecodesk_context_meta( '_ecodesk_title' ) ?: $title;
	},
	20
);

add_action(
	'wp_head',
	static function () {
		if ( ecodesk_has_seo_plugin() ) {
			return;
		}
		$desc      = ecodesk_context_meta( '_ecodesk_meta' );
		$canonical = ecodesk_canonical_url();
		if ( $desc ) {
			printf( "<meta name=\"description\" content=\"%s\">\n", esc_attr( $desc ) );
		}
		// WordPress prints the canonical for singular pages itself; archives need ours.
		if ( $canonical && ! is_singular() ) {
			printf( "<link rel=\"canonical\" href=\"%s\">\n", esc_url( $canonical ) );
		}
		$title = wp_get_document_title();
		$image = '';
		if ( is_singular() && has_post_thumbnail() ) {
			$image = (string) get_the_post_thumbnail_url( null, 'large' );
		} elseif ( is_tax( 'product_cat' ) ) {
			$thumb = (int) get_term_meta( get_queried_object_id(), 'thumbnail_id', true );
			$image = $thumb ? (string) wp_get_attachment_image_url( $thumb, 'large' ) : '';
		}
		$og = array(
			'og:site_name'   => get_bloginfo( 'name' ),
			'og:locale'      => 'en_IN',
			'og:type'        => function_exists( 'is_product' ) && is_product() ? 'product' : 'website',
			'og:title'       => $title,
			'og:description' => $desc,
			'og:url'         => $canonical,
			'og:image'       => $image,
		);
		foreach ( array_filter( $og ) as $prop => $value ) {
			printf( "<meta property=\"%s\" content=\"%s\">\n", esc_attr( $prop ), esc_attr( $value ) );
		}
		echo "<meta name=\"twitter:card\" content=\"summary_large_image\">\n";
	},
	1
);

/* ---------- Permanent redirects for moved pages (site.redirects, e.g. /sustainability/ -> /about/) ---------- */

add_action(
	'template_redirect',
	static function () {
		if ( ! is_404() ) {
			return;
		}
		$base = rtrim( (string) wp_parse_url( home_url(), PHP_URL_PATH ), '/' );
		$path = (string) wp_parse_url( wp_unslash( $_SERVER['REQUEST_URI'] ?? '' ), PHP_URL_PATH ); // phpcs:ignore WordPress.Security.ValidatedSanitizedInput
		if ( $base && str_starts_with( $path, $base ) ) {
			$path = substr( $path, strlen( $base ) );
		}
		$path = '/' . trim( $path, '/' ) . '/';
		$map  = ecodesk_data()['site']['redirects'] ?? array();
		if ( isset( $map[ $path ] ) ) {
			wp_safe_redirect( home_url( $map[ $path ] ), 301 );
			exit;
		}
	},
	1 // before redirect_canonical() guesses a different page
);

/* ---------- Meta robots ---------- */

add_filter(
	'wp_robots',
	static function ( array $robots ) {
		if ( ecodesk_should_noindex() ) {
			unset( $robots['index'], $robots['nofollow'], $robots['max-image-preview'] );
			$robots['noindex'] = true;
			$robots['follow']  = true;
		}
		return $robots;
	},
	20
);

// Keep the same rules when an SEO plugin owns the head.
add_filter(
	'rank_math/frontend/robots',
	static function ( $robots ) {
		if ( ecodesk_should_noindex() ) {
			$robots['index']  = 'noindex';
			$robots['follow'] = 'follow';
		}
		return $robots;
	}
);
add_filter( 'rank_math/frontend/canonical', static fn( $c ) => ecodesk_canonical_url() ?: $c );
add_filter( 'wpseo_robots', static fn( $r ) => ecodesk_should_noindex() ? 'noindex, follow' : $r );
add_filter( 'wpseo_canonical', static fn( $c ) => ecodesk_canonical_url() ?: $c );

/* ---------- robots.txt ---------- */

add_filter(
	'robots_txt',
	static function ( $output, $public ) {
		if ( ! $public ) {
			return $output; // "Discourage search engines" is on: keep WordPress's Disallow: /.
		}
		$base    = rtrim( (string) wp_parse_url( home_url(), PHP_URL_PATH ), '/' );
		$sitemap = ecodesk_has_seo_plugin() ? home_url( '/sitemap_index.xml' ) : home_url( '/wp-sitemap.xml' );
		$lines   = array(
			'# robots.txt for ' . home_url() . ' - EcoDesk e-commerce SEO prototype (SEO031)',
			'User-agent: *',
			"Allow: {$base}/",
			"Disallow: {$base}/wp-admin/",
			"Allow: {$base}/wp-admin/admin-ajax.php",
			'',
			'# Faceted navigation, sorting and internal search (crawl-budget containment)',
			"Disallow: {$base}/*?*sort=",
			"Disallow: {$base}/*?*orderby=",
			"Disallow: {$base}/*?*filter_",
			"Disallow: {$base}/*?*min_price=",
			"Disallow: {$base}/*?*max_price=",
			"Disallow: {$base}/*?*add-to-cart=",
			"Disallow: {$base}/*?s=",
			"Disallow: {$base}/*&s=",
			'',
			'# Transactional pages are disabled in this catalogue-only prototype',
			"Disallow: {$base}/cart/",
			"Disallow: {$base}/checkout/",
			"Disallow: {$base}/my-account/",
			'',
			'Sitemap: ' . $sitemap,
		);
		return implode( "\n", $lines ) . "\n";
	},
	99,
	2
);

/* ---------- XML sitemap (WordPress core sitemap) ---------- */

add_filter( 'wp_sitemaps_add_provider', static fn( $provider, $name ) => 'users' === $name ? false : $provider, 10, 2 );
add_filter( 'wp_sitemaps_post_types', static fn( $types ) => array_intersect_key( $types, array_flip( array( 'page', 'product' ) ) ) );
add_filter( 'wp_sitemaps_taxonomies', static fn( $taxes ) => array_intersect_key( $taxes, array_flip( array( 'product_cat' ) ) ) );
add_filter(
	'wp_sitemaps_posts_query_args',
	static function ( $args, $post_type ) {
		if ( 'page' !== $post_type ) {
			return $args;
		}
		$exclude = get_posts(
			array(
				'post_type'      => 'page',
				'fields'         => 'ids',
				'posts_per_page' => -1,
				'meta_key'       => '_ecodesk_noindex',
				'meta_value'     => '1',
			)
		);
		if ( function_exists( 'wc_get_page_id' ) ) {
			foreach ( array( 'cart', 'checkout', 'myaccount', 'shop' ) as $page ) {
				$exclude[] = wc_get_page_id( $page );
			}
		}
		$args['post__not_in'] = array_values( array_filter( array_merge( $args['post__not_in'] ?? array(), $exclude ), static fn( $id ) => $id > 0 ) );
		return $args;
	},
	10,
	2
);
