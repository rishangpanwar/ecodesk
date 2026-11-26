<?php
/**
 * One-click importer: builds the whole EcoDesk catalogue in WooCommerce from data/catalogue.json.
 * Safe to run again: existing items are matched by slug and updated, not duplicated.
 * Run from Tools > EcoDesk in wp-admin, or with WP-CLI: wp ecodesk import
 */

defined( 'ABSPATH' ) || exit;

/**
 * @param callable $log Receives one progress message per step.
 */
function ecodesk_import( callable $log ): void {
	if ( ! class_exists( 'WooCommerce' ) ) {
		throw new RuntimeException( 'WooCommerce must be active before importing.' );
	}
	require_once ABSPATH . 'wp-admin/includes/file.php';
	require_once ABSPATH . 'wp-admin/includes/media.php';
	require_once ABSPATH . 'wp-admin/includes/image.php';
	wp_raise_memory_limit( 'admin' );
	if ( function_exists( 'set_time_limit' ) ) {
		@set_time_limit( 300 ); // phpcs:ignore WordPress.PHP.NoSilencedErrors
	}

	$data = ecodesk_data();
	if ( empty( $data['products'] ) ) {
		throw new RuntimeException( 'data/catalogue.json is missing or empty.' );
	}

	ecodesk_import_settings( $data, $log );
	$media    = ecodesk_import_media( $data, $log );
	$terms    = ecodesk_import_categories( $data, $media, $log );
	$products = ecodesk_import_products( $data, $terms, $media, $log );
	ecodesk_import_pages( $data, $media, $log );

	update_option( 'ecodesk_imported', gmdate( 'c' ) );
	flush_rewrite_rules();
	$log( sprintf( 'Done: %d categories, %d products. Permalinks flushed.', count( $terms ), count( $products ) ) );
}

/* ---------- 1. Store settings ---------- */

function ecodesk_import_settings( array $data, callable $log ): void {
	$options = array(
		'blogname'                           => $data['site']['name'],
		'blogdescription'                    => $data['site']['tagline'],
		'permalink_structure'                => '/%postname%/',
		'blog_public'                        => '1',
		'default_comment_status'             => 'closed',
		'woocommerce_currency'               => $data['site']['currency'],
		'woocommerce_currency_pos'           => 'left',
		'woocommerce_price_num_decimals'     => '0',
		'woocommerce_price_thousand_sep'     => ',',
		'woocommerce_default_country'        => 'IN:UP',
		'woocommerce_enable_reviews'         => 'no',
		'woocommerce_enable_review_rating'   => 'no',
		'woocommerce_hide_out_of_stock_items' => 'no', // out-of-stock pages stay live (HTTP 200)
		'woocommerce_manage_stock'           => 'no',
		'woocommerce_enable_guest_checkout'  => 'no',
		'woocommerce_enable_signup_and_login_from_checkout' => 'no',
		'woocommerce_enable_myaccount_registration' => 'no',
		'woocommerce_coming_soon'            => 'no',
		'woocommerce_store_pages_only'       => 'no',
		'woocommerce_shop_page_display'      => '',
		'woocommerce_category_archive_display' => '',
		'woocommerce_permalinks'             => array(
			'product_base'           => '/products',
			'category_base'          => 'categories',
			'tag_base'               => 'product-tag',
			'attribute_base'         => '',
			'use_verbose_page_rules' => false,
		),
	);
	foreach ( $options as $name => $value ) {
		update_option( $name, $value );
	}
	// Remove WordPress demo content.
	foreach ( array( 'sample-page' => 'page', 'hello-world' => 'post' ) as $slug => $type ) {
		$post = get_page_by_path( $slug, OBJECT, $type );
		if ( $post ) {
			wp_delete_post( $post->ID, true );
		}
	}
	$log( 'Settings: permalinks /products/ and /categories/, INR, reviews off, catalogue mode, demo content removed.' );
}

/* ---------- 2. Images ---------- */

function ecodesk_import_media( array $data, callable $log ): array {
	$alts = array( $data['home']['image']['file'] => $data['home']['image']['alt'] );
	foreach ( array_merge( $data['categories'], $data['guides'] ) as $item ) {
		$alts[ $item['image']['file'] ] = $alts[ $item['image']['file'] ] ?? $item['image']['alt'];
	}
	foreach ( $data['products'] as $p ) {
		$alts[ $p['image']['file'] ] = $p['image']['alt']; // product alt text wins for shared images
	}
	$map = get_option( 'ecodesk_media', array() );
	foreach ( $alts as $svg => $alt ) {
		$file = preg_replace( '/\.svg$/', '.webp', $svg );
		$src  = ECODESK_CORE_DIR . 'assets/images/' . $file;
		if ( ! empty( $map[ $svg ] ) && get_post( (int) $map[ $svg ] ) ) {
			update_post_meta( (int) $map[ $svg ], '_wp_attachment_image_alt', $alt );
			continue;
		}
		if ( ! is_readable( $src ) ) {
			$log( "Image missing, skipped: {$file}" );
			continue;
		}
		$tmp = wp_tempnam( $file );
		copy( $src, $tmp );
		$id = media_handle_sideload( array( 'name' => $file, 'tmp_name' => $tmp ), 0, ucwords( str_replace( '-', ' ', pathinfo( $file, PATHINFO_FILENAME ) ) ) );
		if ( is_wp_error( $id ) ) {
			wp_delete_file( $tmp );
			$log( "Image upload failed for {$file}: " . $id->get_error_message() );
			continue;
		}
		update_post_meta( $id, '_wp_attachment_image_alt', $alt );
		$map[ $svg ] = $id;
	}
	update_option( 'ecodesk_media', $map, false );
	$log( sprintf( 'Images: %d in the media library (original illustrations, WebP).', count( $map ) ) );
	return $map;
}

/* ---------- 3. Categories and attributes ---------- */

function ecodesk_ensure_attribute( string $slug, string $label ): string {
	$taxonomy = wc_attribute_taxonomy_name( $slug );
	if ( ! wc_attribute_taxonomy_id_by_name( $slug ) ) {
		$result = wc_create_attribute(
			array(
				'name'         => $label,
				'slug'         => $slug,
				'type'         => 'select',
				'order_by'     => 'menu_order',
				'has_archives' => false,
			)
		);
		if ( is_wp_error( $result ) ) {
			throw new RuntimeException( "Could not create attribute {$slug}: " . $result->get_error_message() );
		}
	}
	// WooCommerce registers attribute taxonomies on init; register a new one for this request.
	if ( ! taxonomy_exists( $taxonomy ) ) {
		register_taxonomy( $taxonomy, array( 'product', 'product_variation' ), array( 'hierarchical' => false, 'show_ui' => false, 'query_var' => true, 'rewrite' => false ) );
	}
	return $taxonomy;
}

function ecodesk_ensure_term( string $taxonomy, string $slug, string $name ): int {
	$term = get_term_by( 'slug', $slug, $taxonomy );
	if ( $term ) {
		if ( $term->name !== $name ) {
			wp_update_term( $term->term_id, $taxonomy, array( 'name' => $name ) );
		}
		return (int) $term->term_id;
	}
	$result = wp_insert_term( $name, $taxonomy, array( 'slug' => $slug ) );
	if ( is_wp_error( $result ) ) {
		throw new RuntimeException( "Could not create term {$slug} in {$taxonomy}: " . $result->get_error_message() );
	}
	return (int) $result['term_id'];
}

function ecodesk_seo_meta( string $type, int $id, array $item ): void {
	$fields = array(
		'_ecodesk_title'           => $item['title'] ?? '',
		'_ecodesk_meta'            => $item['meta'] ?? '',
		'_ecodesk_keyword'         => $item['keyword'] ?? '',
		// Same values for Rank Math, so switching it on keeps the keyword-to-page map.
		'rank_math_title'          => $item['title'] ?? '',
		'rank_math_description'    => $item['meta'] ?? '',
		'rank_math_focus_keyword'  => $item['keyword'] ?? '',
	);
	if ( 'post' === $type ) {
		$fields += array(
			'_yoast_wpseo_title'    => $item['title'] ?? '',
			'_yoast_wpseo_metadesc' => $item['meta'] ?? '',
			'_yoast_wpseo_focuskw'  => $item['keyword'] ?? '',
		);
	}
	foreach ( $fields as $key => $value ) {
		if ( '' === $value ) {
			continue;
		}
		'term' === $type ? update_term_meta( $id, $key, $value ) : update_post_meta( $id, $key, $value );
	}
}

function ecodesk_import_categories( array $data, array $media, callable $log ): array {
	$terms = array();
	ecodesk_ensure_attribute( 'material', 'Material' );
	foreach ( $data['categories'] as $order => $c ) {
		$id = ecodesk_ensure_term( 'product_cat', $c['slug'], $c['name'] );
		wp_update_term( $id, 'product_cat', array( 'description' => implode( "\n\n", $c['intro'] ) ) );
		ecodesk_seo_meta( 'term', $id, $c );
		$meta = array(
			'order'              => $order + 1,
			'_ecodesk_h1'        => $c['h1'],
			'_ecodesk_intro'     => $c['intro'],
			'_ecodesk_sections'  => $c['sections'],
			'_ecodesk_faq'       => $c['faq'],
			'_ecodesk_filters'   => $c['filters']['material'],
			'_ecodesk_guide'     => $c['guide'],
			'_ecodesk_planned'   => $c['planned'],
			'_ecodesk_image_alt' => $c['image']['alt'],
		);
		if ( ! empty( $media[ $c['image']['file'] ] ) ) {
			$meta['thumbnail_id'] = (int) $media[ $c['image']['file'] ];
		}
		foreach ( $meta as $key => $value ) {
			update_term_meta( $id, $key, $value );
		}
		foreach ( $c['filters']['material'] as $m ) {
			ecodesk_ensure_term( 'pa_material', $m[0], $m[1] );
		}
		$terms[ $c['slug'] ] = $id;
	}
	$log( sprintf( 'Categories: %s.', implode( ', ', array_keys( $terms ) ) ) );
	return $terms;
}

/* ---------- 4. Products ---------- */

function ecodesk_import_products( array $data, array $terms, array $media, callable $log ): array {
	$ids      = array();
	$position = array();
	foreach ( $data['products'] as $p ) {
		$variants = $p['variants'] ?? null;
		$existing = ecodesk_product_by_slug( $p['slug'] );
		$wanted   = $variants ? 'variable' : 'simple';
		if ( $existing && $existing->get_type() !== $wanted ) {
			$existing->delete( true );
			$existing = null;
		}
		$product = $existing ?: ( $variants ? new WC_Product_Variable() : new WC_Product_Simple() );

		$cat               = $p['category'];
		$position[ $cat ]  = ( $position[ $cat ] ?? 0 ) + 1;
		$stock             = 'InStock' === $p['availability'] ? 'instock' : 'outofstock';
		$product->set_name( $p['h1'] );
		$product->set_slug( $p['slug'] );
		$product->set_status( 'publish' );
		$product->set_catalog_visibility( 'visible' );
		$product->set_description( implode( "\n\n", $p['description'] ) );
		$product->set_short_description( $p['summary'] );
		$product->set_sku( $p['sku'] );
		$product->set_menu_order( $position[ $cat ] );
		$product->set_category_ids( array( $terms[ $cat ] ) );
		$product->set_reviews_allowed( false );
		$product->set_stock_status( $stock );
		if ( ! empty( $media[ $p['image']['file'] ] ) ) {
			$product->set_image_id( (int) $media[ $p['image']['file'] ] );
		}

		$material_term = ecodesk_ensure_term( 'pa_material', $p['material_key'], ecodesk_material_label( $data, $p ) );
		$attr          = new WC_Product_Attribute();
		$attr->set_id( wc_attribute_taxonomy_id_by_name( 'material' ) );
		$attr->set_name( 'pa_material' );
		$attr->set_options( array( $material_term ) );
		$attr->set_visible( true );
		$attr->set_variation( false );
		$attributes = array( 'pa_material' => $attr );

		if ( $variants ) {
			$tax      = ecodesk_ensure_attribute( $variants['param'], $variants['name'] );
			$term_ids = array();
			// Term slug comes from the label, so "Medium 60 × 30 cm" (cork) and
			// "Medium 70 × 30 cm" (felt) never overwrite each other.
			$slugs = array();
			foreach ( $variants['options'] as $opt ) {
				$slugs[]    = sanitize_title( $opt[1] );
				$term_ids[] = ecodesk_ensure_term( $tax, end( $slugs ), $opt[1] );
			}
			$vattr = new WC_Product_Attribute();
			$vattr->set_id( wc_attribute_taxonomy_id_by_name( $variants['param'] ) );
			$vattr->set_name( $tax );
			$vattr->set_options( $term_ids );
			$vattr->set_visible( true );
			$vattr->set_variation( true );
			$attributes[ $tax ] = $vattr;
			$product->set_default_attributes( array( $tax => $slugs[0] ) );
		} else {
			$product->set_regular_price( (string) $p['price'] );
		}
		$product->set_attributes( $attributes );
		$id = $product->save();

		wp_set_object_terms( $id, array( $material_term ), 'pa_material' );
		if ( $variants ) {
			wp_set_object_terms( $id, $term_ids, $tax );
			foreach ( $product->get_children() as $child ) {
				wp_delete_post( $child, true );
			}
			foreach ( $variants['options'] as $i => $opt ) {
				$variation = new WC_Product_Variation();
				$variation->set_parent_id( $id );
				$variation->set_attributes( array( $tax => $slugs[ $i ] ) );
				$variation->set_regular_price( (string) ( $opt[2] ?? $p['price'] ) );
				$variation->set_sku( $p['sku'] . '-' . strtoupper( $opt[0] ) );
				$variation->set_stock_status( $stock );
				$variation->set_menu_order( $i );
				$variation->save();
			}
			WC_Product_Variable::sync( $id );
			wc_delete_product_transients( $id );
		}

		ecodesk_seo_meta( 'post', $id, $p );
		$meta = array(
			'_ecodesk_material'   => $p['material'],
			'_ecodesk_specs'      => $p['specs'],
			'_ecodesk_use_cases'  => $p['use_cases'],
			'_ecodesk_lifecycle'  => $p['lifecycle'],
			'_ecodesk_faq'        => $p['faq'] ?? array(),
			'_ecodesk_related'    => $p['related'],
			'_ecodesk_variant'    => $variants ? $variants['param'] : '',
		);
		foreach ( $meta as $key => $value ) {
			update_post_meta( $id, $key, $value );
		}
		$ids[ $p['slug'] ] = $id;
	}
	$log( sprintf( 'Products: %d created or updated (variants on one URL each, reviews disabled).', count( $ids ) ) );
	return $ids;
}

function ecodesk_material_label( array $data, array $p ): string {
	foreach ( $data['categories'] as $c ) {
		foreach ( $c['filters']['material'] as $m ) {
			if ( $m[0] === $p['material_key'] ) {
				return $m[1];
			}
		}
	}
	return ucwords( str_replace( '-', ' ', $p['material_key'] ) );
}

/* ---------- 5. Pages ---------- */

function ecodesk_upsert_page( string $slug, string $title, string $content, int $parent = 0, array $meta = array(), string $template = '' ): int {
	$path     = $parent ? get_page_uri( $parent ) . '/' . $slug : $slug;
	$existing = get_page_by_path( $path, OBJECT, 'page' );
	$postarr  = array(
		'post_type'      => 'page',
		'post_status'    => 'publish',
		'post_title'     => $title,
		'post_name'      => $slug,
		'post_content'   => $content,
		'post_parent'    => $parent,
		'comment_status' => 'closed',
		'ping_status'    => 'closed',
	);
	if ( $existing ) {
		$postarr['ID'] = $existing->ID;
	}
	$id = wp_insert_post( wp_slash( $postarr ), true );
	if ( is_wp_error( $id ) ) {
		throw new RuntimeException( "Could not save page {$slug}: " . $id->get_error_message() );
	}
	update_post_meta( $id, '_wp_page_template', $template ?: 'default' );
	foreach ( $meta as $key => $value ) {
		update_post_meta( $id, $key, $value );
	}
	return (int) $id;
}

function ecodesk_link( string $kind, string $slug ): string {
	return ecodesk_target_url( $kind, $slug );
}

/** One heading block: heading (H2 or H3), paragraphs, bullets and paragraphs after the list. */
function ecodesk_block_html( array $s, int $level ): string {
	$out = ! empty( $s[ 'h' . $level ] ) ? "<h{$level}>" . esc_html( $s[ 'h' . $level ] ) . "</h{$level}>\n" : '';
	foreach ( $s['paragraphs'] ?? array() as $para ) {
		$out .= '<p>' . ecodesk_inline( $para ) . "</p>\n";
	}
	if ( ! empty( $s['bullets'] ) ) {
		$out .= '<ul>' . implode( '', array_map( static fn( $b ) => '<li>' . ecodesk_inline( $b ) . '</li>', $s['bullets'] ) ) . "</ul>\n";
	}
	foreach ( $s['after'] ?? array() as $para ) {
		$out .= '<p>' . ecodesk_inline( $para ) . "</p>\n";
	}
	return $out;
}

/** HTML for sections shared by guides, the guides hub and categories (H2/H3, inline links, "see also" links). */
function ecodesk_sections_html( array $sections ): string {
	$out = '';
	foreach ( $sections as $s ) {
		$out .= ecodesk_block_html( $s, 2 );
		foreach ( $s['subsections'] ?? array() as $sub ) {
			$out .= ecodesk_block_html( $sub, 3 );
		}
		if ( ! empty( $s['links'] ) ) {
			$links = array_map( static fn( $l ) => '<a href="' . esc_url( ecodesk_link( $l[0], $l[1] ) ) . '">' . esc_html( $l[2] ) . '</a>', $s['links'] );
			$out  .= '<p class="callout">See also: ' . implode( ' &middot; ', $links ) . "</p>\n";
		}
	}
	return $out;
}

function ecodesk_faq_html( array $faq, string $heading ): string {
	if ( ! $faq ) {
		return '';
	}
	$out = '<h2>' . esc_html( $heading ) . "</h2>\n";
	foreach ( $faq as $qa ) {
		$out .= '<details><summary>' . esc_html( $qa[0] ) . '</summary><p>' . ecodesk_inline( $qa[1] ) . "</p></details>\n";
	}
	return $out;
}

/** Numbered list of cited sources (outbound citations) at the end of a guide. */
function ecodesk_sources_html( array $sources ): string {
	if ( ! $sources ) {
		return '';
	}
	$items = array_map( static fn( $s ) => '<li><a href="' . esc_url( $s[1] ) . '">' . esc_html( $s[0] ) . '</a>: ' . esc_html( $s[2] ) . '</li>', $sources );
	return "<h2>Sources and further reading</h2>\n<ol class=\"sources\">" . implode( '', $items ) . "</ol>\n";
}

function ecodesk_import_pages( array $data, array $media, callable $log ): void {
	$set_thumb = static function ( int $id, string $file ) use ( $media ) {
		if ( ! empty( $media[ $file ] ) ) {
			set_post_thumbnail( $id, (int) $media[ $file ] );
		}
	};

	// Home (static front page; the theme's front-page.php renders the layout).
	$home = ecodesk_upsert_page( 'home', 'Home', '<p>' . esc_html( implode( ' ', $data['home']['intro'] ) ) . '</p>' );
	ecodesk_seo_meta( 'post', $home, $data['home'] );
	update_option( 'show_on_front', 'page' );
	update_option( 'page_on_front', $home );

	// "All products" = the WooCommerce shop page at /catalogue/ (noindex utility page).
	$shop_id = wc_get_page_id( 'shop' );
	$shop    = $shop_id > 0 ? get_post( $shop_id ) : null;
	$shop_id = ecodesk_upsert_page( 'catalogue', 'All Products', '', 0, array( '_ecodesk_crumb' => 'All products', '_ecodesk_noindex' => '1' ) );
	if ( $shop && $shop->ID !== $shop_id && 'catalogue' !== $shop->post_name ) {
		wp_delete_post( $shop->ID, true );
	}
	update_option( 'woocommerce_shop_page_id', $shop_id );
	ecodesk_seo_meta( 'post', $shop_id, array( 'title' => 'Search All Products | EcoDesk Catalogue', 'meta' => 'Search every product in the EcoDesk sustainable desk accessories prototype catalogue by name or material.' ) );
	update_post_meta( $shop_id, 'rank_math_robots', array( 'noindex', 'follow' ) );

	// Buying guides: a hub page and one child page per guide. The guide pages are created first
	// (with empty content) so that guide:slug links inside the hub and the guides resolve.
	$hub_data = $data['guides_hub'] ?? array();
	$hub      = ecodesk_upsert_page(
		'guides',
		$hub_data['h1'] ?? 'Sustainable Desk Buying Guides',
		'',
		0,
		array( '_ecodesk_type' => 'guides-hub', '_ecodesk_crumb' => 'Guides', '_ecodesk_lead' => $hub_data['lead'] ?? '' )
	);
	foreach ( $data['guides'] as $g ) {
		if ( ! get_page_by_path( 'guides/' . $g['slug'], OBJECT, 'page' ) ) {
			ecodesk_upsert_page( $g['slug'], $g['h1'], '', $hub );
		}
	}
	wp_update_post( array( 'ID' => $hub, 'post_content' => wp_slash( ecodesk_sections_html( $hub_data['sections'] ?? array() ) ) ) );
	ecodesk_seo_meta( 'post', $hub, $hub_data + array( 'title' => 'Sustainable Desk Buying Guides | EcoDesk', 'meta' => 'Material comparisons and buying checklists for sustainable desk accessories, eco-friendly notebooks and natural cork desk mats.' ) );
	if ( ! empty( $hub_data['image']['file'] ) ) {
		$set_thumb( $hub, $hub_data['image']['file'] );
	}

	foreach ( $data['guides'] as $order => $g ) {
		$html = '';
		if ( ! empty( $g['table'] ) ) {
			$head  = implode( '', array_map( static fn( $h ) => '<th scope="col">' . esc_html( $h ) . '</th>', $g['table']['head'] ) );
			$rows  = implode(
				'',
				array_map(
					static fn( $r ) => '<tr><th scope="row">' . esc_html( $r[0] ) . '</th>' . implode( '', array_map( static fn( $c ) => '<td>' . esc_html( $c ) . '</td>', array_slice( $r, 1 ) ) ) . '</tr>',
					$g['table']['rows']
				)
			);
			$html .= "<h2>Quick comparison</h2>\n<div class=\"table-scroll\"><table><thead><tr>{$head}</tr></thead><tbody>{$rows}</tbody></table></div>\n";
		}
		$html .= ecodesk_sections_html( $g['sections'] );
		$html .= ecodesk_faq_html( $g['faq'] ?? array(), 'Common questions' );
		$html .= ecodesk_sources_html( $g['sources'] ?? array() );
		$meta  = array(
			'_ecodesk_type'       => 'guide',
			'_ecodesk_type_label' => $g['type'] ?? 'Buying guide',
			'_ecodesk_lead'       => ecodesk_plain_links( implode( ' ', $g['intro'] ) ),
			'_ecodesk_image_alt'  => $g['image']['alt'],
			'_ecodesk_sources'    => $g['sources'] ?? array(),
			'_ecodesk_keywords'   => implode( ', ', array_merge( array( $g['keyword'] ), $g['secondary_keywords'] ?? array() ) ),
		);
		$id    = ecodesk_upsert_page( $g['slug'], $g['h1'], $html, $hub, $meta );
		$dates = array( 'ID' => $id, 'menu_order' => $order );
		if ( ! empty( $g['published'] ) ) {
			$dates['post_date']     = $g['published'] . ' 09:00:00';
			$dates['post_date_gmt'] = get_gmt_from_date( $dates['post_date'] );
		}
		wp_update_post( $dates );
		ecodesk_seo_meta( 'post', $id, $g );
		$set_thumb( $id, $g['image']['file'] );
	}

	// About Us (moved from /sustainability/ to /about/; the old URL 301-redirects, see seo.php).
	$a     = $data['about'];
	$slug  = ecodesk_about_slug();
	$html  = '';
	foreach ( $a['sections'] as $section ) {
		$html .= '<h2>' . esc_html( $section[0] ) . "</h2>\n" . implode( '', array_map( static fn( $p ) => '<p>' . ecodesk_inline( $p ) . "</p>\n", $section[1] ) );
	}
	$legacy = get_page_by_path( 'sustainability', OBJECT, 'page' );
	if ( 'sustainability' !== $slug && $legacy && ! get_page_by_path( $slug, OBJECT, 'page' ) ) {
		wp_update_post( array( 'ID' => $legacy->ID, 'post_name' => $slug ) ); // keep the same page, new slug
	}
	$about = ecodesk_upsert_page( $slug, $a['h1'], $html, 0, array( '_ecodesk_type' => 'about', '_ecodesk_crumb' => $a['crumb'] ?? 'About us', '_ecodesk_lead' => $a['lead'] ?? $a['meta'] ) );
	ecodesk_seo_meta( 'post', $about, $a );
	$set_thumb( $about, $data['home']['image']['file'] );

	// Project overview: the opening page for evaluators (noindex, not in the sitemap).
	$pr      = $data['project'];
	$project = ecodesk_upsert_page( 'project', 'Project Overview', '', 0, array( '_ecodesk_type' => 'project', '_ecodesk_crumb' => 'Project overview', '_ecodesk_noindex' => '1' ), 'page-templates/project.php' );
	ecodesk_seo_meta( 'post', $project, array( 'title' => $pr['title'], 'meta' => $pr['meta'] ) );
	update_post_meta( $project, 'rank_math_robots', array( 'noindex', 'follow' ) );

	$log( sprintf( 'Pages: home, /catalogue/, /guides/ + %d guides, /%s/ (About Us), /project/.', count( $data['guides'] ), $slug ) );
}
