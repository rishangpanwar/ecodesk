<?php
/**
 * Plugin Name:       EcoDesk Core
 * Description:       Catalogue mode, crawl controls, structured data and a one-click content importer for the EcoDesk e-commerce SEO prototype (CSET489 SEO031).
 * Version:           1.1.0
 * Requires at least: 6.4
 * Requires PHP:      8.0
 * Requires Plugins:  woocommerce
 * Author:            Rishang Panwar, Jenish Mandaliya (Vibgyor Tech, Bennett University)
 * License:           GPL-2.0-or-later
 * Text Domain:       ecodesk
 */

defined( 'ABSPATH' ) || exit;

define( 'ECODESK_CORE_VERSION', '1.1.0' );
define( 'ECODESK_CORE_FILE', __FILE__ );
define( 'ECODESK_CORE_DIR', plugin_dir_path( __FILE__ ) );
define( 'ECODESK_CORE_URL', plugin_dir_url( __FILE__ ) );

require ECODESK_CORE_DIR . 'includes/helpers.php';
require ECODESK_CORE_DIR . 'includes/catalogue-mode.php';
require ECODESK_CORE_DIR . 'includes/seo.php';
require ECODESK_CORE_DIR . 'includes/schema.php';
require ECODESK_CORE_DIR . 'includes/analytics.php';
require ECODESK_CORE_DIR . 'includes/importer.php';
require ECODESK_CORE_DIR . 'includes/admin.php';

if ( defined( 'WP_CLI' ) && WP_CLI ) {
	require ECODESK_CORE_DIR . 'includes/cli.php';
}
