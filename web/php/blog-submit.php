<?php
// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// /z80replacement/blog/submit/: the form for a reader post.  The post goes
// into the review queue, and the owner gets an e-mail.  The form works with
// no JavaScript, except the hCaptcha widget.
// web/make_web.py copies this file to blog/submit/index.php.
declare(strict_types=1);

require __DIR__ . '/../../_inc/blog.php';

$result = null;
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $result = z80b_submit($_POST);
}
$v = $result['values'] ?? [];
$val = fn(string $k): string => h((string) ($v[$k] ?? ''));
$sitekey = (string) (z80b_config()['hcaptcha_sitekey'] ?? '');

z80r_start([
    'title' => 'Send a post',
    'lede'  => 'Send a post for the blog. The owner reads each post before the post goes on the site.',
    'desc'  => 'Send a reader post to the z80replacement blog. The owner reviews each post before it goes on the site.',
    'path'  => 'blog/submit',
    'menu'  => 'blog',
    'head'  => '<script src="https://js.hcaptcha.com/1/api.js" async defer></script>',
]);
?>
<?php if ($result !== null && $result['ok']): ?>
<p class="notice notice-ok" role="status">Thank you. Your post is in the queue. The owner reads
the post before the post goes on the site. If the owner approves the post, the post shows on the
<a href="<?= h(z80r_url('blog')) ?>">blog</a>.</p>
<?php else: ?>

<?php if ($result !== null): ?>
<div class="notice notice-bad" role="alert">
  <p>The site did not accept the post:</p>
  <ul>
<?php foreach ($result['errors'] as $e): ?>
    <li><?= h($e) ?></li>
<?php endforeach; ?>
  </ul>
</div>
<?php endif; ?>

<p>Posts about the module, a Z80 system, an RC2014, a build or a test are welcome.</p>
<ul>
  <li>The owner reads each post before the post goes on the site. The owner can reject a post
  and does not give a reason.</li>
  <li>The site shows your name, the title, the text and the link. The site does not show your
  e-mail address. The owner uses the address only to reply to you.</li>
  <li>Write plain text. The site does not show HTML or Markdown. A blank line starts a new
  paragraph. A URL that starts with http:// or https:// becomes a link.</li>
  <li>Do not write personal information about other persons.</li>
</ul>

<div class="form-box">
  <form method="post" action="<?= h(z80r_url('blog/submit')) ?>">
    <div class="form-group">
      <label for="name" class="required">Name</label>
      <input type="text" id="name" name="name" maxlength="<?= Z80B_LIMITS['name'] ?>" autocomplete="name"
             required value="<?= $val('name') ?>">
      <p class="hint">The site shows this name with the post.</p>
    </div>

    <div class="form-group">
      <label for="email">E-mail</label>
      <input type="email" id="email" name="email" maxlength="<?= Z80B_LIMITS['email'] ?>" autocomplete="email"
             value="<?= $val('email') ?>">
      <p class="hint">Optional. The site does not show the address.</p>
    </div>

    <div class="form-group">
      <label for="title" class="required">Title</label>
      <input type="text" id="title" name="title" maxlength="<?= Z80B_LIMITS['title'] ?>" required
             value="<?= $val('title') ?>">
    </div>

    <div class="form-group">
      <label for="text" class="required">Text</label>
      <textarea id="text" name="text" maxlength="<?= Z80B_LIMITS['text'] ?>" rows="12" required><?= $val('text') ?></textarea>
      <p class="hint">At most <?= Z80B_LIMITS['text'] ?> characters.</p>
    </div>

    <div class="form-group">
      <label for="link">Link</label>
      <input type="text" inputmode="url" id="link" name="link" maxlength="<?= Z80B_LIMITS['link'] ?>"
             placeholder="https://" autocomplete="url" value="<?= $val('link') ?>">
      <p class="hint">Optional. For example a page about your build.</p>
    </div>

    <div class="z80r-trap" aria-hidden="true">
      <label for="website">Do not fill in this field</label>
      <input type="text" id="website" name="website" tabindex="-1" autocomplete="off">
    </div>

    <div class="form-group">
      <label class="z80r-check"><input type="checkbox" name="agree" value="yes" required>
      <span>The site can show my name, the title, the text and the link after the review.</span></label>
    </div>

<?php if ($sitekey !== ''): ?>
    <div class="captcha-wrapper">
      <div class="h-captcha" data-sitekey="<?= h($sitekey) ?>"></div>
    </div>
<?php endif; ?>

    <button type="submit" class="btn btn-primary">Send the post for review</button>
  </form>
</div>
<?php endif; ?>

<p><a href="<?= h(z80r_url('blog')) ?>">All posts</a></p>
<?php z80r_end(); ?>
