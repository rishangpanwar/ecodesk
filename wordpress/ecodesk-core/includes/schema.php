<?php
/**
 * JSON-LD structured data built only from information that is visible on the page.
 * Replaces WooCommerce's own product markup so each page has exactly one Product entity.
 */

defined( 'ABSPATH' ) || exit;

add_action(
	'wp',
	static function () {
		if ( function_exists( 'WC' ) && isset( WC()->structured_data ) ) {
			remove_action( 'wp_footer', array( WC()->structured_data, 'output_structured_data' ), 10 );
		}
	}
);

// One structured-data graph per page. EcoDesk Core builds it from what is visible on the page and
// tools/audit.py validates it, so the SEO plugin's own JSON-LD is switched off to avoid duplicate
// Organization / WebSite / Product / Article entities. Rank Math still handles titles, meta
// descriptions, Open Graph, robots meta and the XML sitemap.
add_filter( 'rank_math/json_ld', static fn( $data, $jsonld = null ) => array(), 99, 2 );
add_filter( 'wpseo_json_ld_output', '__return_false' );

function ecodesk_schema_org(): array {
	return array(
		'@type'       => 'Organization',
		'@id'         => home_url( '/#organization' ),
		'name'        => ecodesk_plain( get_bloginfo( 'name' ) ),
		'url'         => home_url( '/' ),
		'logo'        => get_template_directory_uri() . '/assets/img/favicon.svg',
		'description' => ecodesk_notice(),
	);
}

function ecodesk_schema_breadcrumb(): ?array {
	$items = array();
	foreach ( ecodesk_breadcrumb_trail() as $i => $crumb ) {
		if ( ! $crumb[1] ) {
			continue;
		}
		$items[] = array(
			'@type'    => 'ListItem',
			'position' => count( $items ) + 1,
			'name'     => $crumb[0],
			'item'     => $crumb[1],
		);
	}
	return count( $items ) > 1 ? array( '@type' => 'BreadcrumbList', 'itemListElement' => $items ) : null;
}

function ecodesk_schema_product( WC_Product $product ): array {
	$url               = get_permalink( $product->get_id() );
	list( $min, $max ) = ecodesk_price_range( $product );
	$availability      = 'https://schema.org/' . ( $product->is_in_stock() ? 'InStock' : 'OutOfStock' );
	$currency          = get_woocommerce_currency();
	if ( $min !== $max ) {
		$offers = array(
			'@type'         => 'AggregateOffer',
			'priceCurrency' => $currency,
			'lowPrice'      => wc_format_decimal( $min ),
			'highPrice'     => wc_format_decimal( $max ),
			'offerCount'    => count( $product->get_children() ),
			'availability'  => $availability,
			'url'           => $url,
		);
	} else {
		$offers = array(
			'@type'           => 'Offer',
			'url'             => $url,
			'priceCurrency'   => $currency,
			'price'           => wc_format_decimal( $min ),
			'priceValidUntil' => ( (int) gmdate( 'Y' ) + 1 ) . '-12-31',
			'availability'    => $availability,
			'itemCondition'   => 'https://schema.org/NewCondition',
			'seller'          => array( '@id' => home_url( '/#organization' ) ),
		);
	}
	$term = ecodesk_primary_category( $product );
	return array_filter(
		array(
			'@type'       => 'Product',
			'@id'         => $url . '#product',
			'name'        => ecodesk_plain( $product->get_name() ),
			'description' => wp_strip_all_tags( $product->get_short_description() ),
			'sku'         => $product->get_sku(),
			'image'       => array_values( array_filter( array( wp_get_attachment_image_url( $product->get_image_id(), 'full' ) ) ) ),
			'brand'       => array( '@type' => 'Brand', 'name' => get_bloginfo( 'name' ) ),
			'material'    => (string) get_post_meta( $product->get_id(), '_ecodesk_material', true ),
			'category'    => $term ? ecodesk_plain( $term->name ) : '',
			'url'         => $url,
			'offers'      => $offers,
		)
	);
}

function ecodesk_schema_graph(): array {
	$graph = array();
	$crumb = ecodesk_schema_breadcrumb();
	if ( is_front_page() ) {
		$graph[] = array(
			'@type'      => 'WebSite',
			'@id'        => home_url( '/#website' ),
			'name'       => get_bloginfo( 'name' ),
			'url'        => home_url( '/' ),
			'inLanguage' => 'en-IN',
			'publisher'  => array( '@id' => home_url( '/#organization' ) ),
		);
		$graph[] = ecodesk_schema_org();
	} elseif ( function_exists( 'is_product' ) && is_product() ) {
		$product = wc_get_product( get_queried_object_id() );
		if ( $product ) {
			$graph = array( $crumb, ecodesk_schema_product( $product ), ecodesk_schema_org() );
		}
	} elseif ( function_exists( 'is_product_category' ) && is_product_category() ) {
		$term     = get_queried_object();
		$products = wc_get_products(
			array(
				'category' => array( $term->slug ),
				'limit'    => -1,
				'status'   => 'publish',
				'orderby'  => 'menu_order',
				'order'    => 'ASC',
			)
		);
		$graph    = array(
			$crumb,
			array(
				'@type'       => 'CollectionPage',
				'@id'         => get_term_link( $term ) . '#webpage',
				'name'        => ecodesk_plain( (string) get_term_meta( $term->term_id, '_ecodesk_h1', true ) ?: $term->name ),
				'description' => (string) get_term_meta( $term->term_id, '_ecodesk_meta', true ),
				'url'         => get_term_link( $term ),
				'isPartOf'    => array( '@id' => home_url( '/#website' ) ),
				'mainEntity'  => array(
					'@type'           => 'ItemList',
					'numberOfItems'   => count( $products ),
					'itemListElement' => array_map(
						static fn( $p, $i ) => array(
							'@type'    => 'ListItem',
							'position' => $i + 1,
							'url'      => get_permalink( $p->get_id() ),
							'name'     => ecodesk_plain( $p->get_name() ),
						),
						$products,
						array_keys( $products )
					),
				),
			),
		);
	} elseif ( is_page() ) {
		$id      = get_queried_object_id();
		$type    = (string) get_post_meta( $id, '_ecodesk_type', true );
		$graph[] = $crumb;
		$people = ecodesk_data()['site']['authors'] ?? array();
		if ( 'guide' === $type ) {
			$sources = (array) get_post_meta( $id, '_ecodesk_sources', true );
			$article = array(
				'@type'            => 'Article',
				'@id'              => get_permalink( $id ) . '#article',
				'headline'         => ecodesk_plain( get_the_title( $id ) ),
				'description'      => (string) get_post_meta( $id, '_ecodesk_meta', true ),
				'image'            => array_values( array_filter( array( get_the_post_thumbnail_url( $id, 'full' ) ) ) ),
				'datePublished'    => get_the_date( 'Y-m-d', $id ),
				'dateModified'     => get_the_modified_date( 'Y-m-d', $id ),
				'inLanguage'       => 'en-IN',
				'wordCount'        => str_word_count( wp_strip_all_tags( (string) get_post_field( 'post_content', $id ) . ' ' . get_post_meta( $id, '_ecodesk_lead', true ) ) ),
				'articleSection'   => (string) get_post_meta( $id, '_ecodesk_type_label', true ) ?: 'Buying guide',
				'keywords'         => (string) get_post_meta( $id, '_ecodesk_keywords', true ),
				'author'           => array_map( static fn( $a ) => array( '@type' => 'Person', 'name' => $a['name'] ), $people ),
				'publisher'        => array( '@id' => home_url( '/#organization' ) ),
				'isPartOf'         => array( '@id' => home_url( '/#website' ) ),
				'mainEntityOfPage' => get_permalink( $id ),
			);
			$sources = array_filter( $sources, static fn( $s ) => is_array( $s ) && ! empty( $s[1] ) );
			if ( $sources ) {
				$article['citation'] = array_values( array_map( static fn( $s ) => array( '@type' => 'CreativeWork', 'name' => $s[0], 'url' => $s[1] ), $sources ) );
			}
			$graph[] = array_filter( $article );
			$graph[] = ecodesk_schema_org();
		} elseif ( 'guides-hub' === $type ) {
			$graph[] = array(
				'@type'    => 'CollectionPage',
				'@id'      => get_permalink( $id ) . '#webpage',
				'name'     => ecodesk_plain( get_the_title( $id ) ),
				'url'      => get_permalink( $id ),
				'isPartOf' => array( '@id' => home_url( '/#website' ) ),
				'hasPart'  => array_map( static fn( $p ) => array( '@id' => get_permalink( $p ) . '#article' ), get_pages( array( 'parent' => $id, 'child_of' => $id ) ) ),
			);
		} elseif ( 'about' === $type ) {
			$graph[] = array(
				'@type'       => 'AboutPage',
				'@id'         => get_permalink( $id ) . '#webpage',
				'name'        => ecodesk_plain( get_the_title( $id ) ),
				'description' => (string) get_post_meta( $id, '_ecodesk_meta', true ),
				'url'         => get_permalink( $id ),
				'isPartOf'    => array( '@id' => home_url( '/#website' ) ),
				'about'       => array( '@id' => home_url( '/#organization' ) ),
			);
			$graph[] = ecodesk_schema_org() + array(
				'member' => array_map( static fn( $a ) => array( '@type' => 'Person', 'name' => $a['name'], 'jobTitle' => $a['role'] ), $people ),
			);
		}
	} elseif ( $crumb ) {
		$graph[] = $crumb;
	}
	return array_values( array_filter( $graph ) );
}

add_action(
	'wp_head',
	static function () {
		$graph = ecodesk_schema_graph();
		if ( ! $graph ) {
			return;
		}
		$json = wp_json_encode( array( '@context' => 'https://schema.org', '@graph' => $graph ), JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT );
		// "</" is escaped so text inside the JSON can never close the script element.
		echo '<script type="application/ld+json">' . str_replace( '</', '<\/', (string) $json ) . "</script>\n";
	},
	5
);
