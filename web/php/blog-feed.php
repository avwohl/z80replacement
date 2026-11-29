<?php
// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// /z80replacement/blog/feed/: the RSS feed of the blog (project posts and
// approved reader posts).  web/make_web.py copies this file to
// blog/feed/index.php.
declare(strict_types=1);

require __DIR__ . '/../../_inc/blog.php';

header('Content-Type: application/rss+xml; charset=utf-8');

// XML text.  ENT_DISALLOWED replaces the characters that XML 1.0 does not
// permit, so one bad character cannot break the whole feed.
$x = fn(string $s): string => htmlspecialchars($s, ENT_XML1 | ENT_QUOTES | ENT_SUBSTITUTE | ENT_DISALLOWED, 'UTF-8');
// A feed reader shows <description> as HTML after one XML decode.  Thus
// the description is escaped HTML, escaped again for XML.  The title is
// plain text, with no < and >.
$html = fn(string $s): string => htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE | ENT_DISALLOWED, 'UTF-8');
$plain = fn(string $s): string => str_replace(['<', '>'], ['(', ')'], $s);
$posts = array_slice(z80b_all_posts(), 0, 30);

echo '<?xml version="1.0" encoding="UTF-8"?>', "\n";
?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
  <title>z80replacement blog</title>
  <link><?= $x(SITE_ORIGIN . z80r_url('blog')) ?></link>
  <atom:link href="<?= $x(SITE_ORIGIN . z80r_url('blog/feed')) ?>" rel="self" type="application/rss+xml"/>
  <description>News of the z80replacement project, an FPGA module that replaces the Z80 CPU, and posts of readers.</description>
  <language>en</language>
<?php foreach ($posts as $p): ?>
  <item>
    <title><?= $x($plain($p['title'])) ?></title>
    <link><?= $x(SITE_ORIGIN . $p['url']) ?></link>
    <guid isPermaLink="true"><?= $x(SITE_ORIGIN . $p['url']) ?></guid>
    <pubDate><?= $x(gmdate(DATE_RSS, strtotime($p['date'] . 'T12:00:00Z') ?: 0)) ?></pubDate>
    <description><?= $x($html($p['author'] . ': ' . $p['summary'])) ?></description>
  </item>
<?php endforeach; ?>
</channel>
</rss>
