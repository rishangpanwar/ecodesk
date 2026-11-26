<?php
/**
 * Google Analytics 4 tag and Google Search Console HTML-tag verification.
 *
 * Set both in Tools > EcoDesk > Analytics (or site.ga4_id / site.gsc_verification in catalogue.json).
 * The GA4 custom events (filter_apply, variant_select, outbound_link_click, faq_open, article_read,
 * search) are sent by the theme's main.js whenever gtag() is on the page.
 *
 * Use this OR Site Kit / Rank Math Analytics to add the GA4 tag, never two of them, or every page
 * view is counted twice.
 */

defined( 'ABSPATH' ) || exit;

function ecodesk_ga4_id(): string {
	$id = (string) get_option( 'ecodesk_ga4_id', '' );
	if ( '' === $id ) {
		$id = (string) ( ecodesk_data()['site']['ga4_id'] ?? '' );
	}
	$id = strtoupper( trim( $id ) );
	return preg_match( '/^G-[A-Z0-9]{4,20}$/', $id ) ? $id : '';
}

function ecodesk_gsc_token(): string {
	$token = (string) get_option( 'ecodesk_gsc_token', '' );
	if ( '' === $token ) {
		$token = (string) ( ecodesk_data()['site']['gsc_verification'] ?? '' );
	}
	return preg_match( '/^[A-Za-z0-9_\-]{10,100}$/', $token ) ? $token : '';
}

add_action(
	'wp_head',
	static function () {
		$token = ecodesk_gsc_token();
		if ( $token ) {
			printf( "<meta name=\"google-site-verification\" content=\"%s\">\n", esc_attr( $token ) );
		}
		$id = ecodesk_ga4_id();
		if ( ! $id || is_preview() || is_customize_preview() ) {
			return;
		}
		// phpcs:disable WordPress.WP.EnqueuedResources.NonEnqueuedScript -- Google's tag must load as written.
		printf( "<script async src=\"https://www.googletagmanager.com/gtag/js?id=%s\"></script>\n", esc_attr( $id ) );
		printf( "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','%s');</script>\n", esc_js( $id ) );
		// phpcs:enable
	},
	1
);
