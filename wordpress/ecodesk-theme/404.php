<?php
/**
 * 404: real 404 status (WordPress sends it), helpful links back into the catalogue.
 */

defined( 'ABSPATH' ) || exit;

get_header();
?>
<div class="wrap">
<header class="article-head" style="padding-top:48px"><span class="eyebrow">Error 404</span><h1>Page not found</h1>
<p class="lead">The page you were looking for does not exist or has moved.</p>
<div class="actions" style="justify-content:center"><a class="btn" href="<?php echo esc_url( home_url( '/' ) ); ?>">Go to the homepage</a>
<?php if ( function_exists( 'wc_get_page_permalink' ) ) : ?><a class="btn btn-ghost" href="<?php echo esc_url( wc_get_page_permalink( 'shop' ) ); ?>">Browse all products</a><?php endif; ?></div></header>
<ul class="tiles">
<?php foreach ( ecodesk_categories() as $ecodesk_term ) : ?>
<li class="tile"><?php echo ecodesk_attachment_img( (int) get_term_meta( $ecodesk_term->term_id, 'thumbnail_id', true ), (string) get_term_meta( $ecodesk_term->term_id, '_ecodesk_image_alt', true ) ); // phpcs:ignore ?>
<div class="tile-body"><h3><a href="<?php echo esc_url( get_term_link( $ecodesk_term ) ); ?>"><?php echo esc_html( get_term_meta( $ecodesk_term->term_id, '_ecodesk_h1', true ) ?: $ecodesk_term->name ); ?></a></h3></div></li>
<?php endforeach; ?>
</ul>
</div>
<?php
get_footer();
