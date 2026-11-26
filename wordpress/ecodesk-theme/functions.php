<?php
/**
 * EcoDesk theme setup.
 */

defined( 'ABSPATH' ) || exit;

define( 'ECODESK_THEME_VERSION', '1.1.0' );

require get_template_directory() . '/inc/template-tags.php';

add_action(
	'after_setup_theme',
	static function () {
		add_theme_support( 'title-tag' );
		add_theme_support( 'post-thumbnails' );
		add_theme_support( 'woocommerce' );
		add_theme_support( 'html5', array( 'search-form', 'gallery', 'caption', 'style', 'script' ) );
		add_theme_support( 'responsive-embeds' );
		set_post_thumbnail_size( 800, 600, true );
	}
);

add_action(
	'wp_enqueue_scripts',
	static function () {
		wp_enqueue_style( 'ecodesk-fonts', 'https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&display=swap', array(), null );
		wp_enqueue_style( 'ecodesk', get_stylesheet_uri(), array( 'ecodesk-fonts' ), ECODESK_THEME_VERSION );
		wp_enqueue_script( 'ecodesk', get_template_directory_uri() . '/assets/js/main.js', array(), ECODESK_THEME_VERSION, array( 'strategy' => 'defer', 'in_footer' => false ) );
		// The theme styles everything itself; drop unused core/WooCommerce block CSS.
		foreach ( array( 'wp-block-library', 'wp-block-library-theme', 'classic-theme-styles', 'global-styles', 'wc-blocks-style' ) as $handle ) {
			wp_dequeue_style( $handle );
		}
	},
	20
);

add_filter( 'woocommerce_enqueue_styles', '__return_empty_array' );

// Load the Google Fonts stylesheet without blocking the first paint (same as the static build):
// it is fetched as a preload and applied on load; display=swap shows the fallback serif first.
add_filter(
	'style_loader_tag',
	static function ( $tag, $handle, $href ) {
		if ( 'ecodesk-fonts' !== $handle ) {
			return $tag;
		}
		return sprintf(
			'<link rel="preload" as="style" href="%1$s" onload="this.onload=null;this.rel=\'stylesheet\'">' . "\n" . '<noscript><link rel="stylesheet" href="%1$s"></noscript>' . "\n",
			esc_url( $href )
		);
	},
	10,
	3
);

add_action(
	'wp_head',
	static function () {
		echo '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>' . "\n";
		echo '<meta name="theme-color" content="#1f5c45">' . "\n";
		if ( ! has_site_icon() ) {
			printf( '<link rel="icon" href="%s" type="image/svg+xml">' . "\n", esc_url( get_template_directory_uri() . '/assets/img/favicon.svg' ) );
		}
	},
	2
);

// Leaner <head>: no emoji script, no RSD/WLW/shortlink/generator tags.
remove_action( 'wp_head', 'print_emoji_detection_script', 7 );
remove_action( 'wp_print_styles', 'print_emoji_styles' );
remove_action( 'wp_head', 'rsd_link' );
remove_action( 'wp_head', 'wlwmanifest_link' );
remove_action( 'wp_head', 'wp_shortlink_wp_head' );
remove_action( 'wp_head', 'wp_generator' );

add_filter( 'loop_shop_per_page', static fn() => 12 );
add_filter( 'body_class', static fn( $classes ) => array_merge( $classes, array( 'ecodesk' ) ) );

/** Is this nav target the current section? */
function ecodesk_is_current( string $kind, $target ): bool {
	if ( 'cat' === $kind ) {
		if ( is_tax( 'product_cat', $target->term_id ) ) {
			return true;
		}
		if ( function_exists( 'is_product' ) && is_product() && function_exists( 'ecodesk_primary_category' ) ) {
			$product = wc_get_product( get_queried_object_id() );
			$term    = $product ? ecodesk_primary_category( $product ) : null;
			return $term && $term->term_id === $target->term_id;
		}
		return false;
	}
	if ( 'page' === $kind && $target ) {
		$id = get_queried_object_id();
		return is_page() && ( $id === $target->ID || in_array( $target->ID, get_post_ancestors( $id ), true ) );
	}
	if ( 'shop' === $kind ) {
		return function_exists( 'is_shop' ) && is_shop() && ! is_search();
	}
	return false;
}
