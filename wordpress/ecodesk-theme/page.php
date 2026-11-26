<?php
/**
 * Pages: buying guides (article layout), the guides hub (cards of child guides),
 * the About Us page and any other page.
 */

defined( 'ABSPATH' ) || exit;

get_header();

while ( have_posts() ) :
	the_post();
	$ecodesk_id      = get_the_ID();
	$ecodesk_type    = (string) get_post_meta( $ecodesk_id, '_ecodesk_type', true );
	$ecodesk_lead    = (string) get_post_meta( $ecodesk_id, '_ecodesk_lead', true );
	$ecodesk_authors = implode( ', ', array_column( ecodesk_data()['site']['authors'] ?? array(), 'name' ) );
	$ecodesk_eyebrow = array(
		'guide'      => array( 'book', (string) get_post_meta( $ecodesk_id, '_ecodesk_type_label', true ) ?: 'Buying guide' ),
		'guides-hub' => array( 'book', 'Learn before you choose' ),
		'about'      => array( 'leaf', 'About us' ),
	)[ $ecodesk_type ] ?? null;
	$ecodesk_words   = str_word_count( wp_strip_all_tags( (string) get_the_content() ) . ' ' . $ecodesk_lead );
	?>
<div class="wrap">
	<?php echo ecodesk_breadcrumb(); // phpcs:ignore ?>
<article>
<header class="article-head">
	<?php if ( $ecodesk_eyebrow ) : ?><span class="eyebrow"><?php echo ecodesk_icon( $ecodesk_eyebrow[0] ); // phpcs:ignore ?> <?php echo esc_html( $ecodesk_eyebrow[1] ); ?></span><?php endif; ?>
<h1><?php the_title(); ?></h1>
	<?php if ( $ecodesk_lead ) : ?><p class="lead"><?php echo esc_html( $ecodesk_lead ); ?></p><?php endif; ?>
	<?php if ( 'guide' === $ecodesk_type ) : ?>
<p class="byline"><?php if ( $ecodesk_authors ) : ?><span>By <?php echo esc_html( $ecodesk_authors ); ?></span><?php endif; ?><span>Published <time datetime="<?php echo esc_attr( get_the_date( 'Y-m-d' ) ); ?>"><?php echo esc_html( get_the_date( 'Y-m-d' ) ); ?></time></span><span>Updated <time datetime="<?php echo esc_attr( get_the_modified_date( 'Y-m-d' ) ); ?>"><?php echo esc_html( get_the_modified_date( 'Y-m-d' ) ); ?></time></span><span><?php echo esc_html( max( 1, (int) round( $ecodesk_words / 220 ) ) ); ?> min read</span></p>
	<?php endif; ?>
</header>
	<?php if ( in_array( $ecodesk_type, array( 'guide', 'about' ), true ) && has_post_thumbnail() ) : ?>
<div class="article-media"><?php echo ecodesk_attachment_img( (int) get_post_thumbnail_id(), (string) get_post_meta( $ecodesk_id, '_ecodesk_image_alt', true ), true ); // phpcs:ignore ?></div>
	<?php endif; ?>

	<?php
	if ( 'guides-hub' === $ecodesk_type ) :
		$ecodesk_children = get_pages( array( 'child_of' => $ecodesk_id, 'parent' => $ecodesk_id, 'sort_column' => 'menu_order' ) );
		?>
<ul class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr))">
		<?php foreach ( $ecodesk_children as $ecodesk_child ) : ?>
<li class="card"><div class="card-media"><?php echo ecodesk_attachment_img( (int) get_post_thumbnail_id( $ecodesk_child ), (string) get_post_meta( $ecodesk_child->ID, '_ecodesk_image_alt', true ) ); // phpcs:ignore ?></div>
<div class="card-body"><span class="card-cat">Buying guide</span><h2 style="font-size:1.3rem;margin:0"><a href="<?php echo esc_url( get_permalink( $ecodesk_child ) ); ?>" style="color:inherit;text-decoration:none"><?php echo esc_html( get_the_title( $ecodesk_child ) ); ?></a></h2>
<p><?php echo esc_html( get_post_meta( $ecodesk_child->ID, '_ecodesk_meta', true ) ); ?></p></div></li>
		<?php endforeach; ?>
</ul>
<div class="prose section"><?php the_content(); ?>
		<?php
		$ecodesk_cats = ecodesk_categories();
		if ( $ecodesk_cats ) :
			$ecodesk_links = array_map( static fn( $t ) => '<a href="' . esc_url( get_term_link( $t ) ) . '">' . esc_html( strtolower( get_term_meta( $t->term_id, '_ecodesk_h1', true ) ?: $t->name ) ) . '</a>', $ecodesk_cats );
			?>
<p>Looking for something specific? Browse <?php echo implode( ', ', $ecodesk_links ); // phpcs:ignore ?>.</p>
		<?php endif; ?>
</div>
	<?php else : ?>
<div class="article-body"><?php the_content(); ?>
		<?php if ( 'about' === $ecodesk_type ) : ?>
<h2>The team</h2><ul><?php foreach ( ecodesk_data()['site']['authors'] ?? array() as $ecodesk_m ) : ?><li><strong><?php echo esc_html( $ecodesk_m['name'] ); ?></strong>: <?php echo esc_html( $ecodesk_m['role'] ); ?></li><?php endforeach; ?></ul>
<h2>Explore the catalogue</h2><ul><?php foreach ( ecodesk_categories() as $ecodesk_t ) : ?><li><a href="<?php echo esc_url( get_term_link( $ecodesk_t ) ); ?>"><?php echo esc_html( get_term_meta( $ecodesk_t->term_id, '_ecodesk_h1', true ) ?: $ecodesk_t->name ); ?></a></li><?php endforeach; ?></ul>
		<?php endif; ?>
</div>
	<?php endif; ?>
</article>
</div>
	<?php
endwhile;

get_footer();
