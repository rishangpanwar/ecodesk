<?php
/**
 * Tools > EcoDesk: run the importer and upload a fresh crawl audit without WP-CLI.
 */

defined( 'ABSPATH' ) || exit;

add_action(
	'admin_menu',
	static function () {
		add_management_page( 'EcoDesk', 'EcoDesk', 'manage_options', 'ecodesk', 'ecodesk_admin_page' );
	}
);

add_action(
	'admin_notices',
	static function () {
		if ( ! class_exists( 'WooCommerce' ) ) {
			echo '<div class="notice notice-error"><p><strong>EcoDesk Core</strong> needs WooCommerce. Install and activate WooCommerce, then run Tools &rarr; EcoDesk &rarr; Import.</p></div>';
		} elseif ( ! get_option( 'ecodesk_imported' ) && current_user_can( 'manage_options' ) ) {
			printf(
				'<div class="notice notice-info"><p><strong>EcoDesk:</strong> the catalogue has not been imported yet. <a href="%s">Import it now</a>.</p></div>',
				esc_url( admin_url( 'tools.php?page=ecodesk' ) )
			);
		}
	}
);

function ecodesk_admin_page(): void {
	if ( ! current_user_can( 'manage_options' ) ) {
		return;
	}
	$messages = array();
	$error    = '';
	if ( isset( $_POST['ecodesk_action'] ) && check_admin_referer( 'ecodesk_admin' ) ) {
		$action = sanitize_key( wp_unslash( $_POST['ecodesk_action'] ) );
		try {
			if ( 'import' === $action ) {
				ecodesk_import( static function ( $m ) use ( &$messages ) { $messages[] = $m; } );
			} elseif ( 'analytics' === $action ) {
				$ga4   = strtoupper( sanitize_text_field( wp_unslash( $_POST['ga4_id'] ?? '' ) ) );
				$token = sanitize_text_field( wp_unslash( $_POST['gsc_token'] ?? '' ) );
				if ( '' !== $ga4 && ! preg_match( '/^G-[A-Z0-9]{4,20}$/', $ga4 ) ) {
					throw new RuntimeException( 'The GA4 Measurement ID must look like G-XXXXXXXXXX (Admin > Data streams > Web).' );
				}
				// Accept either the bare token or the whole <meta name="google-site-verification" ...> tag.
				if ( preg_match( '/content=["\']([^"\']+)["\']/', $token, $m ) ) {
					$token = $m[1];
				}
				update_option( 'ecodesk_ga4_id', $ga4 );
				update_option( 'ecodesk_gsc_token', $token );
				$messages[] = $ga4 ? "GA4 tag active on every page ({$ga4})." : 'GA4 tag removed.';
				$messages[] = $token ? 'Search Console verification meta tag added.' : 'No Search Console meta tag (DNS verification is recommended anyway).';
			} elseif ( 'audit' === $action && ! empty( $_FILES['audit']['tmp_name'] ) ) {
				$raw  = (string) file_get_contents( $_FILES['audit']['tmp_name'] ); // phpcs:ignore WordPress.Security.ValidatedSanitizedInput
				$json = json_decode( $raw, true );
				if ( ! is_array( $json ) || ! isset( $json['before'], $json['after'] ) ) {
					throw new RuntimeException( 'That file is not an audit-results.json produced by tools/audit.py.' );
				}
				$dir = trailingslashit( wp_upload_dir()['basedir'] ) . 'ecodesk';
				wp_mkdir_p( $dir );
				file_put_contents( $dir . '/audit-results.json', wp_json_encode( $json ) );
				$messages[] = 'Audit results saved. The project overview page now shows them.';
			}
		} catch ( Throwable $e ) {
			$error = $e->getMessage();
		}
	}
	$imported = get_option( 'ecodesk_imported' );
	$project  = ecodesk_page_by_slug( 'project' );
	?>
	<div class="wrap">
		<h1>EcoDesk prototype</h1>
		<?php if ( $error ) : ?>
			<div class="notice notice-error"><p><?php echo esc_html( $error ); ?></p></div>
		<?php endif; ?>
		<?php if ( $messages ) : ?>
			<div class="notice notice-success"><ul><?php foreach ( $messages as $m ) : ?><li><?php echo esc_html( $m ); ?></li><?php endforeach; ?></ul></div>
		<?php endif; ?>

		<h2>1. Import the catalogue</h2>
		<p>Creates or updates 3 categories, <?php echo count( ecodesk_data()['products'] ?? array() ); ?> products (with variants), images, the guides hub and guides, the About Us and project pages, and sets permalinks, currency and catalogue mode. Running it again updates items in place.</p>
		<p>Last import: <strong><?php echo $imported ? esc_html( $imported ) : 'never'; ?></strong></p>
		<form method="post">
			<?php wp_nonce_field( 'ecodesk_admin' ); ?>
			<input type="hidden" name="ecodesk_action" value="import">
			<?php submit_button( $imported ? 'Re-import / update catalogue' : 'Import catalogue', 'primary', 'submit', false ); ?>
		</form>

		<h2>2. Analytics and Search Console</h2>
		<p>Paste the Measurement ID of your GA4 web data stream. Leave it empty if you add GA4 with Site Kit or Rank Math instead (never use two tags). The theme sends six custom events: <code>filter_apply</code>, <code>variant_select</code>, <code>outbound_link_click</code>, <code>faq_open</code>, <code>article_read</code> and <code>search</code>.</p>
		<form method="post">
			<?php wp_nonce_field( 'ecodesk_admin' ); ?>
			<input type="hidden" name="ecodesk_action" value="analytics">
			<table class="form-table" role="presentation">
				<tr><th scope="row"><label for="ga4_id">GA4 Measurement ID</label></th>
					<td><input name="ga4_id" id="ga4_id" type="text" class="regular-text" placeholder="G-XXXXXXXXXX" value="<?php echo esc_attr( get_option( 'ecodesk_ga4_id', '' ) ); ?>"></td></tr>
				<tr><th scope="row"><label for="gsc_token">Search Console HTML tag (optional)</label></th>
					<td><input name="gsc_token" id="gsc_token" type="text" class="regular-text" value="<?php echo esc_attr( get_option( 'ecodesk_gsc_token', '' ) ); ?>">
					<p class="description">Only for the URL-prefix property with the "HTML tag" method. A Domain property verified by a DNS TXT record in Cloudflare needs nothing here.</p></td></tr>
			</table>
			<?php submit_button( 'Save analytics settings', 'secondary', 'submit', false ); ?>
		</form>

		<h2>3. Upload crawl audit results (optional)</h2>
		<p>Run <code>python tools/audit.py --live <?php echo esc_html( home_url() ); ?></code> on your computer, then upload <code>reports/audit-results.json</code> here to show the live crawl comparison on the project page.</p>
		<form method="post" enctype="multipart/form-data">
			<?php wp_nonce_field( 'ecodesk_admin' ); ?>
			<input type="hidden" name="ecodesk_action" value="audit">
			<input type="file" name="audit" accept="application/json,.json" required>
			<?php submit_button( 'Upload audit', 'secondary', 'submit', false ); ?>
		</form>

		<h2>4. Check</h2>
		<ul style="list-style:disc;padding-left:20px">
			<li><a href="<?php echo esc_url( home_url( '/' ) ); ?>" target="_blank">Store homepage</a></li>
			<?php if ( $project ) : ?><li><a href="<?php echo esc_url( get_permalink( $project ) ); ?>" target="_blank">Project overview (opening page)</a></li><?php endif; ?>
			<li><a href="<?php echo esc_url( home_url( '/robots.txt' ) ); ?>" target="_blank">robots.txt</a> &middot; <a href="<?php echo esc_url( home_url( ecodesk_has_seo_plugin() ? '/sitemap_index.xml' : '/wp-sitemap.xml' ) ); ?>" target="_blank">XML sitemap</a></li>
		</ul>
	</div>
	<?php
}
