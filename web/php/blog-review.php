<?php
// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// /z80replacement/blog/review/: the review queue of the reader posts.
// Apache asks for the awohl.com login and accepts only the user wohl (a
// Location block in the virtual host, see docs/website.md).  The page also
// refuses a login that is not in the list 'reviewers' of the settings
// file, so that a missing or changed Apache block does not open the queue.
// web/make_web.py copies this file to blog/review/index.php.
declare(strict_types=1);

require __DIR__ . '/../../_inc/blog.php';

header('X-Robots-Tag: noindex, nofollow');
header('Cache-Control: no-store');

if (z80b_reviewer() === '') {
    http_response_code(403);
    header('Content-Type: text/plain; charset=utf-8');
    echo "The review page needs the login of a reviewer of the blog.\n";
    exit;
}

const Z80B_DONE = [
    'approved'  => 'The post is on the site now.',
    'rejected'  => 'The post is rejected. The post is not on the site.',
    'removed'   => 'The post is not on the site now. The post is in the list of rejected posts.',
    'queued'    => 'The post is in the queue again.',
    'missing'   => 'The post is not in the expected list. Another review moved the post, or the id is wrong.',
    'bad-token' => 'The form is too old. Open the post again and do the action again.',
];

// The actions: from state, to state, field with the time, result.
const Z80B_ACTIONS = [
    'approve' => ['queue', 'approved', 'approved', 'approved'],
    'reject'  => ['queue', 'rejected', 'rejected', 'rejected'],
    'remove'  => ['approved', 'rejected', 'removed', 'removed'],
    'requeue' => ['rejected', 'queue', 'requeued', 'queued'],
];

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $id = is_string($_POST['id'] ?? null) ? $_POST['id'] : '';
    $action = is_string($_POST['action'] ?? null) ? $_POST['action'] : '';
    if (!z80b_csrf_ok($_POST['csrf'] ?? null)) {
        $done = 'bad-token';
    } elseif (isset(Z80B_ACTIONS[$action])) {
        [$from, $to, $field, $result] = Z80B_ACTIONS[$action];
        $ok = z80b_move($id, $from, $to, [$field => z80b_now(), 'reviewer' => z80b_reviewer()]);
        $done = $ok ? $result : 'missing';
    } else {
        $done = 'missing';
    }
    header('Location: ' . z80r_url('blog/review') . '?done=' . rawurlencode($done), true, 303);
    exit;
}

$csrf = z80b_csrf_token();

/** The post with this id, and its state, from any list. */
function z80b_find(string $id): array
{
    foreach (Z80B_STATES as $state) {
        $p = z80b_load($state, $id);
        if ($p !== null) {
            return [$state, $p];
        }
    }
    return ['', null];
}

function z80b_action_button(string $id, string $action, string $label, string $csrf, string $class = 'btn'): string
{
    return '<form method="post" action="' . h(z80r_url('blog/review')) . '" class="z80r-inline-form">'
         . '<input type="hidden" name="csrf" value="' . h($csrf) . '">'
         . '<input type="hidden" name="id" value="' . h($id) . '">'
         . '<input type="hidden" name="action" value="' . h($action) . '">'
         . '<button type="submit" class="' . h($class) . '">' . h($label) . '</button></form>';
}

function z80b_rows(array $posts, string $empty): void
{
    if ($posts === []) {
        echo '<p class="muted">', h($empty), "</p>\n";
        return;
    }
    echo "<div class=\"table-scroll\">\n<table>\n<thead><tr><th>Sent</th><th>Title</th><th>Name</th><th>E-mail</th></tr></thead>\n<tbody>\n";
    foreach ($posts as $p) {
        echo '<tr><td>', h(substr((string) $p['submitted'], 0, 16)), '</td>',
             '<td><a href="', h(z80r_url('blog/review') . '?id=' . $p['id']), '">', h((string) $p['title']), '</a></td>',
             '<td>', h((string) $p['name']), '</td>',
             '<td>', h((string) ($p['email'] ?? '')), "</td></tr>\n";
    }
    echo "</tbody>\n</table>\n</div>\n";
}

z80r_start([
    'title' => 'Review of the reader posts',
    'lede'  => 'Approve or reject each post in the queue. Only an approved post shows on the site.',
    'desc'  => 'The review queue of the z80replacement blog.',
    'path'  => 'blog/review',
    'menu'  => 'blog',
    'head'  => '<meta name="robots" content="noindex, nofollow">',
]);

$done = is_string($_GET['done'] ?? null) ? $_GET['done'] : '';
if (isset(Z80B_DONE[$done])) {
    echo '<p class="notice ', in_array($done, ['missing', 'bad-token'], true) ? 'notice-bad' : 'notice-ok',
         '" role="status">', h(Z80B_DONE[$done]), "</p>\n";
}

if (!z80b_ready()) {
    echo '<p class="notice notice-bad">The data folder of the blog is not there, or the web server cannot write to the folder. Read docs/website.md.</p>';
    z80r_end();
    exit;
}

$id = is_string($_GET['id'] ?? null) ? $_GET['id'] : '';
if ($id !== '') {
    [$state, $p] = z80b_find($id);
    if ($p === null) {
        echo '<p class="notice notice-bad">No post has this id.</p>';
    } else {
        $where = ['queue' => 'In the queue', 'approved' => 'On the site', 'rejected' => 'Rejected'][$state];
        ?>
<p><a href="<?= h(z80r_url('blog/review')) ?>">All posts in the review</a></p>
<h2><?= h((string) $p['title']) ?></h2>
<ul>
  <li>State: <strong><?= h($where) ?></strong></li>
  <li>Name: <?= h((string) $p['name']) ?></li>
  <li>E-mail (not on the site): <?= ($p['email'] ?? '') !== '' && z80b_valid_email((string) $p['email'])
      ? '<a href="mailto:' . h(str_replace('%40', '@', rawurlencode((string) $p['email']))) . '">' . h((string) $p['email']) . '</a>'
      : h(($p['email'] ?? '') !== '' ? (string) $p['email'] : '(none)') ?></li>
  <li>Link: <?= ($p['link'] ?? '') !== '' ? z80b_link((string) $p['link']) : '(none)' ?></li>
  <li>Sent: <?= h((string) $p['submitted']) ?></li>
<?php foreach (['approved' => 'Approved', 'rejected' => 'Rejected', 'removed' => 'Removed', 'requeued' => 'Back in the queue'] as $k => $label): ?>
<?php if (isset($p[$k])): ?>
  <li><?= h($label) ?>: <?= h((string) $p[$k]) ?> (<?= h((string) ($p['reviewer'] ?? '')) ?>)</li>
<?php endif; ?>
<?php endforeach; ?>
</ul>

<p class="muted">The text as the site shows the text:</p>
<blockquote class="z80r-preview">
<?= z80b_text_html((string) $p['text']) ?>
</blockquote>

<p class="z80r-actions">
<?php
        if ($state === 'queue') {
            echo z80b_action_button($id, 'approve', 'Approve: show on the site', $csrf, 'btn btn-primary'), "\n";
            echo z80b_action_button($id, 'reject', 'Reject', $csrf), "\n";
        } elseif ($state === 'approved') {
            echo '<a class="btn" href="', h(z80r_url('blog/reader') . '?id=' . $id), '">Open the post on the site</a>', "\n";
            echo z80b_action_button($id, 'remove', 'Remove from the site', $csrf), "\n";
        } else {
            echo z80b_action_button($id, 'requeue', 'Put back in the queue', $csrf), "\n";
        }
        ?>
</p>
<?php
    }
    z80r_end();
    exit;
}

$queue = z80b_list('queue');
$approved = z80b_list('approved');
$rejected = z80b_list('rejected');
?>
<p>Logged in as <?= h(z80b_reviewer()) ?>. Open a post to approve or reject the post.</p>

<h2>In the queue (<?= count($queue) ?>)</h2>
<?php z80b_rows($queue, 'The queue is empty.'); ?>

<h2>On the site (<?= count($approved) ?>)</h2>
<?php z80b_rows($approved, 'No reader post is on the site.'); ?>

<h2>Rejected (<?= count($rejected) ?>)</h2>
<?php z80b_rows(array_slice($rejected, 0, 50), 'No post is rejected.'); ?>
<?php z80r_end(); ?>
