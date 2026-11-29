<?php
// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// /z80replacement/blog/reader/?id=...: one approved reader post.
// web/make_web.py copies this file to blog/reader/index.php.
declare(strict_types=1);

require __DIR__ . '/../../_inc/blog.php';

$id = is_string($_GET['id'] ?? null) ? $_GET['id'] : '';
$p = z80b_load('approved', $id);

if ($p === null) {
    http_response_code(404);
    z80r_start([
        'title' => 'The post is not on the site',
        'desc'  => 'The z80replacement blog has no post with this address.',
        'path'  => 'blog/reader',
        'menu'  => 'blog',
        'head'  => '<meta name="robots" content="noindex">',
    ]);
    ?>
<p>The blog has no post with this address. The owner did not approve the post yet, or the
owner removed the post.</p>
<p><a href="<?= h(z80r_url('blog')) ?>">All posts</a></p>
<?php
    z80r_end();
    exit;
}

z80r_start([
    'title'     => (string) $p['title'],
    'lede'      => 'A reader post by ' . $p['name'] . ', ' . z80b_date((string) ($p['approved'] ?? $p['submitted'])) . '.',
    'desc'      => z80b_excerpt((string) $p['text'], 150),
    'path'      => 'blog/reader',
    'menu'      => 'blog',
    'canonical' => z80r_url('blog/reader') . '?id=' . $p['id'],
]);
?>
<p class="muted">A reader wrote this post. The owner of the project read the post before the
post went on the site. The text is the text of the reader.</p>

<?= z80b_text_html((string) $p['text']) ?>

<?php if (($p['link'] ?? '') !== ''): ?>
<p>Link from the reader: <?= z80b_link((string) $p['link']) ?></p>
<?php endif; ?>

<p><a href="<?= h(z80r_url('blog')) ?>">All posts</a> &middot;
<a href="<?= h(z80r_url('blog/submit')) ?>">Send a post</a></p>
<?php z80r_end(); ?>
