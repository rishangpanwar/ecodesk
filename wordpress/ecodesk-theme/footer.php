<?php
/**
 * Footer.
 */

defined( 'ABSPATH' ) || exit;

$ecodesk_site    = ecodesk_data()['site'] ?? array();
$ecodesk_authors = implode( ', ', array_column( $ecodesk_site['authors'] ?? array(), 'name' ) );
$ecodesk_guides  = get_page_by_path( 'guides' );
$ecodesk_about   = get_page_by_path( ecodesk_about_slug() );
$ecodesk_project = get_page_by_path( 'project' );
$ecodesk_sitemap = function_exists( 'ecodesk_has_seo_plugin' ) && ecodesk_has_seo_plugin() ? '/sitemap_index.xml' : '/wp-sitemap.xml';
?>
</main>
<footer class="site-footer"><div class="wrap">
<div class="footer-grid">
<div class="footer-brand"><?php echo ecodesk_logo(); // phpcs:ignore ?><p><?php echo esc_html( ecodesk_notice() ); ?></p></div>
<div><h2>Shop</h2><ul>
<?php foreach ( ecodesk_categories() as $ecodesk_term ) : ?>
<li><a href="<?php echo esc_url( get_term_link( $ecodesk_term ) ); ?>"><?php echo esc_html( get_term_meta( $ecodesk_term->term_id, '_ecodesk_h1', true ) ?: $ecodesk_term->name ); ?></a></li>
<?php endforeach; ?>
<?php if ( function_exists( 'wc_get_page_permalink' ) ) : ?><li><a href="<?php echo esc_url( wc_get_page_permalink( 'shop' ) ); ?>">All products</a></li><?php endif; ?>
</ul></div>
<div><h2>Learn</h2><ul>
<?php if ( $ecodesk_guides ) : ?>
	<?php foreach ( get_pages( array( 'child_of' => $ecodesk_guides->ID, 'sort_column' => 'menu_order' ) ) as $ecodesk_guide ) : ?>
<li><a href="<?php echo esc_url( get_permalink( $ecodesk_guide ) ); ?>"><?php echo esc_html( get_the_title( $ecodesk_guide ) ); ?></a></li>
	<?php endforeach; ?>
<?php endif; ?>
<?php if ( $ecodesk_about ) : ?><li><a href="<?php echo esc_url( get_permalink( $ecodesk_about ) ); ?>">About us &amp; our standards</a></li><?php endif; ?>
</ul></div>
<div><h2>Prototype</h2><ul>
<?php if ( $ecodesk_project ) : ?><li><a href="<?php echo esc_url( get_permalink( $ecodesk_project ) ); ?>">Project overview (SEO031)</a></li><?php endif; ?>
<li><a href="<?php echo esc_url( home_url( $ecodesk_sitemap ) ); ?>">XML sitemap</a></li>
<li><a href="<?php echo esc_url( home_url( '/robots.txt' ) ); ?>">robots.txt</a></li>
</ul></div>
</div>
<div class="fine"><span>&copy; <?php echo esc_html( gmdate( 'Y' ) ); ?> EcoDesk prototype<?php echo $ecodesk_authors ? ' &middot; Built by ' . esc_html( $ecodesk_authors ) : ''; ?><?php echo ! empty( $ecodesk_site['organisation'] ) ? ' &middot; ' . esc_html( $ecodesk_site['organisation'] ) : ''; ?></span><span>WordPress + WooCommerce (catalogue mode)</span></div>
</div></footer>
<?php wp_footer(); ?>
</body>
</html>
