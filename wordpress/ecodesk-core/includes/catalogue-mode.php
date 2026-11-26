<?php
/**
 * Catalogue mode: products can be browsed but never bought.
 */

defined( 'ABSPATH' ) || exit;

add_filter( 'woocommerce_is_purchasable', '__return_false' );
add_filter( 'woocommerce_variation_is_purchasable', '__return_false' );
add_filter( 'woocommerce_add_to_cart_validation', '__return_false' );

// Cart, checkout and account pages are out of scope: send visitors back to the catalogue.
add_action(
	'template_redirect',
	static function () {
		if ( function_exists( 'is_cart' ) && ( is_cart() || is_checkout() || is_account_page() ) ) {
			wp_safe_redirect( home_url( '/' ), 302 );
			exit;
		}
		// Author archives would duplicate content and expose usernames.
		if ( is_author() ) {
			wp_safe_redirect( home_url( '/' ), 301 );
			exit;
		}
	}
);

// No cart means no cart-fragment AJAX on every page load.
add_action( 'wp_enqueue_scripts', static fn() => wp_dequeue_script( 'wc-cart-fragments' ), 100 );

// Reviews stay off (the importer also sets woocommerce_enable_reviews = no): the prototype
// must not show ratings it has not earned.
add_filter( 'comments_open', static fn( $open, $post_id ) => 'product' === get_post_type( $post_id ) ? false : $open, 10, 2 );
