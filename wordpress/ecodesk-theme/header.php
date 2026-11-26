<?php
/**
 * Header: prototype notice, logo, product search and main navigation.
 */

defined( 'ABSPATH' ) || exit;

$ecodesk_notice  = ecodesk_notice();
$ecodesk_rest    = str_contains( $ecodesk_notice, '. ' ) ? explode( '. ', $ecodesk_notice, 2 )[1] : $ecodesk_notice;
$ecodesk_project = get_page_by_path( 'project' );
$ecodesk_guides  = get_page_by_path( 'guides' );
$ecodesk_about   = get_page_by_path( ecodesk_about_slug() );
$ecodesk_shop    = function_exists( 'wc_get_page_permalink' ) ? wc_get_page_permalink( 'shop' ) : home_url( '/' );
?><!doctype html>
<html <?php language_attributes(); ?>>
<head>
<meta charset="<?php bloginfo( 'charset' ); ?>">
<meta name="viewport" content="width=device-width, initial-scale=1">
<?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>
<?php wp_body_open(); ?>
<a class="skip" href="#main">Skip to content</a>
<div class="notice" role="note"><div class="wrap"><span><strong>Transactions are disabled.</strong> This is an academic SEO prototype. <?php echo esc_html( $ecodesk_rest ); ?></span>
<?php if ( $ecodesk_project ) : ?> <a href="<?php echo esc_url( get_permalink( $ecodesk_project ) ); ?>">About this project &rarr;</a><?php endif; ?></div></div>
<header class="site-header">
<div class="wrap header-main">
<?php echo ecodesk_logo(); // phpcs:ignore WordPress.Security.EscapeOutput -- escaped inside. ?>
<form class="header-search" action="<?php echo esc_url( home_url( '/' ) ); ?>" method="get" role="search">
<label class="sr" for="site-search">Search products</label>
<input id="site-search" type="search" name="s" value="<?php echo esc_attr( get_search_query() ); ?>" placeholder="Search bamboo, cork, notebooks…" autocomplete="off">
<input type="hidden" name="post_type" value="product">
<button type="submit" aria-label="Search"><?php echo ecodesk_icon( 'search' ); // phpcs:ignore ?></button>
</form>
<nav class="header-links" aria-label="Secondary">
<?php if ( $ecodesk_guides ) : ?><a href="<?php echo esc_url( get_permalink( $ecodesk_guides ) ); ?>"><?php echo ecodesk_icon( 'book' ); // phpcs:ignore ?>Guides</a><?php endif; ?>
<?php if ( $ecodesk_project ) : ?><a href="<?php echo esc_url( get_permalink( $ecodesk_project ) ); ?>"><?php echo ecodesk_icon( 'layers' ); // phpcs:ignore ?>Project</a><?php endif; ?>
</nav>
</div>
<nav class="wrap nav-row" aria-label="Main">
<?php foreach ( ecodesk_categories() as $ecodesk_term ) : ?>
<a href="<?php echo esc_url( get_term_link( $ecodesk_term ) ); ?>"<?php echo ecodesk_is_current( 'cat', $ecodesk_term ) ? ' aria-current="page"' : ''; ?>><?php echo esc_html( $ecodesk_term->name ); ?></a>
<?php endforeach; ?>
<?php if ( $ecodesk_guides ) : ?><a href="<?php echo esc_url( get_permalink( $ecodesk_guides ) ); ?>"<?php echo ecodesk_is_current( 'page', $ecodesk_guides ) ? ' aria-current="page"' : ''; ?>>Buying guides</a><?php endif; ?>
<?php if ( $ecodesk_about ) : ?><a href="<?php echo esc_url( get_permalink( $ecodesk_about ) ); ?>"<?php echo ecodesk_is_current( 'page', $ecodesk_about ) ? ' aria-current="page"' : ''; ?>>About us</a><?php endif; ?>
<a href="<?php echo esc_url( $ecodesk_shop ); ?>"<?php echo ecodesk_is_current( 'shop', null ) ? ' aria-current="page"' : ''; ?>>All products</a>
</nav>
</header>
<main id="main">
