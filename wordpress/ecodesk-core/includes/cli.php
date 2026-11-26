<?php
/**
 * WP-CLI: wp ecodesk import
 */

defined( 'ABSPATH' ) || exit;

WP_CLI::add_command(
	'ecodesk import',
	static function () {
		try {
			ecodesk_import( static fn( $m ) => WP_CLI::log( $m ) );
			WP_CLI::success( 'EcoDesk catalogue imported.' );
		} catch ( Throwable $e ) {
			WP_CLI::error( $e->getMessage() );
		}
	},
	array( 'shortdesc' => 'Create or update the EcoDesk categories, products, images and pages from data/catalogue.json.' )
);
