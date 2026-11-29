<?php
// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// /z80replacement/blog/: the list of the project posts and of the approved
// reader posts.  web/make_web.py copies this file to blog/index.php.
declare(strict_types=1);

require __DIR__ . '/../_inc/blog.php';

$posts = z80b_all_posts();

z80r_start([
    'title' => 'Blog',
    'lede'  => 'News of the project, and posts of readers. The owner reads each reader post before the post goes on the site.',
    'desc'  => 'The blog of the z80replacement project: project news and reader posts about the FPGA module that replaces the Z80 CPU.',
    'path'  => 'blog',
]);
?>
<p>
  <a class="btn btn-primary" href="<?= h(z80r_url('blog/submit')) ?>">Send a post</a>
  <a class="btn" href="<?= h(z80r_url('blog/feed')) ?>">RSS feed</a>
</p>

<?php if ($posts === []): ?>
<p>The blog has no posts yet.</p>
<?php else: ?>
<div class="post-list z80r-posts">
<?php foreach ($posts as $p): ?>
  <article class="post-item">
    <p class="post-date"><time datetime="<?= h($p['date']) ?>"><?= h(z80b_date($p['date'])) ?></time></p>
    <div>
      <h2><a href="<?= h($p['url']) ?>"><?= h($p['title']) ?></a></h2>
      <p class="muted z80r-byline"><?= h($p['author']) ?></p>
      <p><?= h($p['summary']) ?></p>
    </div>
  </article>
<?php endforeach; ?>
</div>
<?php endif; ?>
<?php z80r_end(); ?>
