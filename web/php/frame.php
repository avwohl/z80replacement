<?php
// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The frame of each page of the z80replacement site on awohl.com: the head
// of the page, the project menu, the status line and the foot.  The pages
// that web/make_web.py writes and the PHP pages of the blog use this file.
// web/make_web.py copies this file to _inc/frame.php and writes the
// settings in _inc/site_config.php.
declare(strict_types=1);

require_once __DIR__ . '/site_config.php';
require_once __DIR__ . '/../../inc/site.php';

/** The URL of a project page: '' is the home page, 'blog/review' a subpage. */
function z80r_url(string $path = ''): string
{
    $path = trim($path, '/');
    return Z80R_BASE . '/' . ($path === '' ? '' : $path . '/');
}

/**
 * Open a project page.
 *
 * $o keys: title, lede, desc, path (the part of the URL after
 * /z80replacement/, '' for the home page), menu (the menu entry to mark,
 * default: the first part of path), canonical (a path with a query string),
 * head (more HTML for the head of the page).
 */
function z80r_start(array $o): void
{
    $path  = trim((string) ($o['path'] ?? ''), '/');
    $title = (string) $o['title'];
    $lede  = (string) ($o['lede'] ?? '');
    $menu  = (string) ($o['menu'] ?? explode('/', $path)[0]);
    page_start([
        'title' => $path === '' ? 'z80replacement: ' . $title : $title . ' - z80replacement',
        'desc'  => (string) ($o['desc'] ?? ''),
        'nav'   => 'retro',
        'path'  => (string) ($o['canonical'] ?? z80r_url($path)),
        'head'  => '<link rel="stylesheet" href="' . h(Z80R_CSS) . '">' . "\n"
                 . '<link rel="alternate" type="application/rss+xml" title="z80replacement blog" href="'
                 . h(z80r_url('blog/feed')) . '">' . "\n"
                 . '<meta property="og:image" content="' . h(SITE_ORIGIN . Z80R_BASE . '/files/social-preview.png') . '">'
                 . ($o['head'] ?? ''),
    ]);
    ?>
<section class="page-head z80r-head">
  <div class="wrap">
    <p class="kicker"><a href="<?= h(z80r_url()) ?>">z80replacement</a> &middot; a Z80 CPU replacement with an FPGA</p>
    <h1><?= h($title) ?></h1>
<?php if ($lede !== ''): ?>
    <p class="lede"><?= h($lede) ?></p>
<?php endif; ?>
    <nav class="z80r-menu" aria-label="Project">
<?php foreach (Z80R_MENU as [$p, $label]): ?>
      <a href="<?= h(z80r_url($p)) ?>"<?= $p === $menu ? ' aria-current="page"' : '' ?>><?= h($label) ?></a>
<?php endforeach; ?>
    </nav>
  </div>
</section>

<section class="section z80r-body">
  <div class="wrap">
<?php if ($path !== ''): /* The home page has its own WARNING block. */ ?>
    <p class="notice notice-bad z80r-status"><?= h(Z80R_STATUS) ?></p>
<?php endif; ?>
    <div class="prose z80r-prose">
<?php
}

/** Close a project page. */
function z80r_end(): void
{
    ?>
    </div>
    <p class="z80r-foot muted">Source of this page: <code>web/</code> and <code>docs/</code> in the
    <a href="<?= h(Z80R_GITHUB) ?>">z80replacement repository</a>.<?= Z80R_REPO_PUBLIC ? '' : ' The repository is not public yet.' ?>
    Hardware: CERN-OHL-S-2.0. Other files: GPL-3.0-or-later.</p>
  </div>
</section>
<?php
    page_end();
}
