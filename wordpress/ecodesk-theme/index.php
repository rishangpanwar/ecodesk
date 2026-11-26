<?php
/**
 * Fallback template (blog posts, archives and site search outside the catalogue).
 */

defined( 'ABSPATH' ) || exit;

get_header();
?>
<div class="wrap">
<?php echo ecodesk_breadcrumb(); // phpcs:ignore ?>
<header class="article-head"><h1><?php echo is_search() ? 'Search results' : esc_html( wp_get_document_title() ); ?></h1></header>
<div class="article-body">
<?php if ( have_posts() ) : ?>
	<?php
	while ( have_posts() ) :
		the_post();
		?>
<article><h2><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h2><?php the_excerpt(); ?></article>
	<?php endwhile; ?>
	<?php the_posts_pagination(); ?>
<?php else : ?>
<p>Nothing found. Try the product search above.</p>
<?php endif; ?>
</div>
</div>
<?php
get_footer();
