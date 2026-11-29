<?php
// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The blog of the z80replacement site: the posts of the project (Markdown
// files in web/blog/, made into pages by web/make_web.py) and the reader
// posts.  A reader post goes into a queue.  The owner gets an e-mail with
// a link to the review page and approves or rejects the post there.  Only
// an approved post shows on the site.
//
// The posts are JSON files in the data folder of the config file
// (Z80R_BLOG_CONFIG), outside the web folder:
//   queue/<id>.json      sent by a reader, not reviewed yet
//   approved/<id>.json   on the site
//   rejected/<id>.json   not on the site (kept as a record)
//   rate.json            the send times of each address (hashed), for the limit
//
// Reader text never goes to the page as HTML: the code escapes the text and
// makes links only from http and https URLs.
declare(strict_types=1);

require_once __DIR__ . '/frame.php';

const Z80B_STATES = ['queue', 'approved', 'rejected'];
const Z80B_LIMITS = ['name' => 80, 'email' => 254, 'title' => 120, 'text' => 8000, 'link' => 300];
const Z80B_MIN = ['name' => 2, 'title' => 5, 'text' => 20];
const Z80B_MAX_QUEUE = 200;      // no new post while the queue has this many
const Z80B_RATE_WINDOW = 3600;   // seconds
const Z80B_RATE_MAX = 3;         // posts from one address in the window

/** The settings of the config file, or [] if the file is not there. */
function z80b_config(): array
{
    static $c = null;
    if ($c === null) {
        $c = is_file(Z80R_BLOG_CONFIG) ? require Z80R_BLOG_CONFIG : [];
        if (!is_array($c)) {
            $c = [];
        }
    }
    return $c;
}

/** True when the data folder exists and the web server can write to it. */
function z80b_ready(): bool
{
    $d = (string) (z80b_config()['data_dir'] ?? '');
    return $d !== '' && is_dir($d) && is_writable($d);
}

function z80b_base(): string
{
    return rtrim((string) (z80b_config()['data_dir'] ?? ''), '/');
}

function z80b_dir(string $state): string
{
    if (!in_array($state, Z80B_STATES, true)) {
        throw new InvalidArgumentException('z80r blog: bad state');
    }
    $d = z80b_base() . '/' . $state;
    if (!is_dir($d) && !@mkdir($d, 0770, true) && !is_dir($d)) {
        throw new RuntimeException('z80r blog: cannot make the folder ' . $state);
    }
    return $d;
}

/** A post id: the UTC send time and 8 random hex digits. */
function z80b_new_id(): string
{
    return gmdate('Ymd-His') . '-' . bin2hex(random_bytes(4));
}

function z80b_valid_id(string $id): bool
{
    return preg_match('/^\d{8}-\d{6}-[0-9a-f]{8}$/D', $id) === 1;
}

function z80b_load(string $state, string $id): ?array
{
    if (!z80b_ready() || !in_array($state, Z80B_STATES, true) || !z80b_valid_id($id)) {
        return null;
    }
    $f = z80b_dir($state) . '/' . $id . '.json';
    if (!is_file($f)) {
        return null;
    }
    $p = json_decode((string) file_get_contents($f), true);
    if (!is_array($p)) {
        return null;
    }
    $p['id'] = $id;
    return $p;
}

/** The posts in one state, newest first. */
function z80b_list(string $state): array
{
    if (!z80b_ready()) {
        return [];
    }
    $out = [];
    foreach (glob(z80b_dir($state) . '/*.json') ?: [] as $f) {
        $p = z80b_load($state, basename($f, '.json'));
        if ($p !== null) {
            $out[] = $p;
        }
    }
    usort($out, fn(array $a, array $b): int =>
        strcmp((string) ($b['approved'] ?? $b['submitted'] ?? ''), (string) ($a['approved'] ?? $a['submitted'] ?? '')));
    return $out;
}

function z80b_write(string $state, array $p): void
{
    $f = z80b_dir($state) . '/' . $p['id'] . '.json';
    $tmp = $f . '.tmp';
    $json = json_encode($p, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    if ($json === false || file_put_contents($tmp, $json . "\n", LOCK_EX) === false || !rename($tmp, $f)) {
        throw new RuntimeException('z80r blog: cannot write a post');
    }
}

/** Move a post from one state to another, and add the fields of $set. */
function z80b_move(string $id, string $from, string $to, array $set = []): bool
{
    $p = z80b_load($from, $id);
    if ($p === null || $from === $to) {
        return false;
    }
    z80b_write($to, array_merge($p, $set, ['id' => $id]));
    return @unlink(z80b_dir($from) . '/' . $id . '.json');
}

/** The UTC time in ISO 8601 form. */
function z80b_now(): string
{
    return gmdate('Y-m-d\TH:i:s\Z');
}

/** "29 November 2026" from an ISO date or time. */
function z80b_date(string $iso): string
{
    $t = strtotime(substr($iso, 0, 10) . 'T00:00:00Z');
    return $t === false ? $iso : gmdate('j F Y', $t);
}

// --- Text to HTML -----------------------------------------------------------

function z80b_valid_url(string $url): bool
{
    if ($url === '' || strlen($url) > Z80B_LIMITS['link'] || filter_var($url, FILTER_VALIDATE_URL) === false) {
        return false;
    }
    $scheme = strtolower((string) parse_url($url, PHP_URL_SCHEME));
    // No user part: https://www.awohl.com@other.example/ goes to other.example.
    return in_array($scheme, ['http', 'https'], true) && (string) parse_url($url, PHP_URL_HOST) !== ''
        && parse_url($url, PHP_URL_USER) === null;
}

/** A link to a page outside the site, or plain text if the URL is not valid. */
function z80b_link(string $url, ?string $text = null): string
{
    $text ??= $url;
    if (!z80b_valid_url($url)) {
        return h($text);
    }
    return '<a href="' . h($url) . '" rel="nofollow ugc noopener noreferrer">' . h($text) . '</a>';
}

/** One paragraph: escaped text, line breaks, and links from URLs. */
function z80b_inline(string $s): string
{
    $html = '';
    $parts = preg_split('~(https?://[^\s<>"]+)~i', $s, -1, PREG_SPLIT_DELIM_CAPTURE) ?: [$s];
    foreach ($parts as $i => $part) {
        if ($i % 2 === 0) {
            $html .= nl2br(h($part), false);
            continue;
        }
        // Punctuation at the end of a URL is part of the sentence.
        $trail = '';
        while ($part !== '' && str_contains('.,;:!?)\'', substr($part, -1))) {
            $trail = substr($part, -1) . $trail;
            $part = substr($part, 0, -1);
        }
        $html .= z80b_link($part) . h($trail);
    }
    return $html;
}

/** The text of a reader post as HTML paragraphs. */
function z80b_text_html(string $text): string
{
    $text = str_replace(["\r\n", "\r"], "\n", trim($text));
    $out = '';
    foreach (preg_split('/\n[ \t]*\n+/', $text) ?: [] as $para) {
        $para = trim($para);
        if ($para !== '') {
            $out .= '<p>' . z80b_inline($para) . "</p>\n";
        }
    }
    return $out;
}

/** The first words of a text, as plain text (escape it at output). */
function z80b_excerpt(string $text, int $n = 220): string
{
    $t = trim((string) preg_replace('/\s+/u', ' ', $text));
    return mb_strlen($t) > $n ? rtrim(mb_substr($t, 0, $n)) . '...' : $t;
}

// --- All posts --------------------------------------------------------------

/**
 * The project posts and the approved reader posts, newest first.  Each item:
 * kind (project or reader), date (YYYY-MM-DD), title, summary, url, author.
 */
function z80b_all_posts(): array
{
    $posts = [];
    foreach ((require __DIR__ . '/blog_posts.php') as $p) {
        $posts[] = [
            'kind' => 'project', 'date' => $p['date'], 'title' => $p['title'],
            'summary' => $p['summary'], 'url' => z80r_url('blog/' . $p['slug']),
            'author' => 'Project news',
        ];
    }
    foreach (z80b_list('approved') as $p) {
        $posts[] = [
            'kind' => 'reader', 'date' => substr((string) ($p['approved'] ?? $p['submitted']), 0, 10),
            'title' => (string) $p['title'], 'summary' => z80b_excerpt((string) $p['text']),
            'url' => z80r_url('blog/reader') . '?id=' . $p['id'],
            'author' => 'Reader post by ' . $p['name'],
        ];
    }
    usort($posts, fn(array $a, array $b): int => [$b['date'], $a['title']] <=> [$a['date'], $b['title']]);
    return $posts;
}

// --- A new reader post ------------------------------------------------------

/**
 * A plain e-mail address only: letters, digits and . _ + - before the @.
 * FILTER_VALIDATE_EMAIL alone accepts ? & = and quoted parts, which make
 * extra fields in a mailto link.
 */
function z80b_valid_email(string $e): bool
{
    return strlen($e) <= Z80B_LIMITS['email']
        && filter_var($e, FILTER_VALIDATE_EMAIL) !== false
        && preg_match('/^[A-Za-z0-9._+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$/D', $e) === 1;
}

/** Remove control characters and spaces at the ends.  Keep one character
 *  more than the limit, so that a text that is too long fails the check. */
function z80b_clean(mixed $s, int $max): string
{
    if (!is_string($s)) {
        return '';
    }
    if (!mb_check_encoding($s, 'UTF-8')) {
        $s = mb_convert_encoding($s, 'UTF-8', 'UTF-8');
    }
    // Control characters, Unicode noncharacters (XML does not permit
    // U+FFFE and U+FFFF, and one of them breaks the RSS feed), bidi
    // controls (they can show the text in a different order) and invisible
    // characters.
    $s = (string) preg_replace('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F]'
        . '|[\x{FDD0}-\x{FDEF}\x{FFFE}\x{FFFF}]'
        . '|[\x{061C}\x{200B}-\x{200F}\x{202A}-\x{202E}\x{2060}-\x{2069}\x{FEFF}]/u', '', $s);
    $s = str_replace(["\u{2028}", "\u{2029}"], "\n", $s);
    return trim(mb_substr($s, 0, $max + 1, 'UTF-8'));
}

/**
 * The hash of the address of the client, for the rate limit only.  For an
 * IPv6 address the key is the /64 network, because one client can use
 * many addresses of its /64 network.
 */
function z80b_client_key(): string
{
    $addr = (string) ($_SERVER['REMOTE_ADDR'] ?? '');
    $bin = @inet_pton($addr);
    if ($bin !== false && strlen($bin) === 16) {
        $addr = bin2hex(substr($bin, 0, 8)) . '::/64';
    }
    $salt = (string) (z80b_config()['hcaptcha_secret'] ?? 'z80r');
    return hash('sha256', $salt . '|' . $addr);
}

/** True if the client can send one more post.  Records the send if $record. */
function z80b_rate_ok(bool $record): bool
{
    $fh = fopen(z80b_base() . '/rate.json', 'c+');
    if ($fh === false) {
        return false;
    }
    flock($fh, LOCK_EX);
    $data = json_decode((string) stream_get_contents($fh), true);
    $data = is_array($data) ? $data : [];
    $now = time();
    foreach ($data as $k => $times) {
        $data[$k] = array_values(array_filter((array) $times, fn($t): bool => $now - (int) $t < Z80B_RATE_WINDOW));
        if ($data[$k] === []) {
            unset($data[$k]);
        }
    }
    $key = z80b_client_key();
    $ok = count($data[$key] ?? []) < Z80B_RATE_MAX;
    if ($ok && $record) {
        $data[$key][] = $now;
    }
    ftruncate($fh, 0);
    rewind($fh);
    fwrite($fh, (string) json_encode($data));
    fflush($fh);
    flock($fh, LOCK_UN);
    fclose($fh);
    return $ok;
}

function z80b_hcaptcha_ok(string $response): bool
{
    $secret = (string) (z80b_config()['hcaptcha_secret'] ?? '');
    if ($response === '' || $secret === '') {
        return false;
    }
    $context = stream_context_create(['http' => [
        'method'  => 'POST',
        'header'  => "Content-Type: application/x-www-form-urlencoded\r\n",
        'content' => http_build_query(['secret' => $secret, 'response' => $response,
                                       'remoteip' => $_SERVER['REMOTE_ADDR'] ?? '']),
        'timeout' => 10,
    ]]);
    $result = @file_get_contents('https://api.hcaptcha.com/siteverify', false, $context);
    if ($result === false) {
        error_log('z80r blog: hCaptcha check failed: no connection');
        return false;
    }
    $r = json_decode($result, true);
    return is_array($r) && ($r['success'] ?? false) === true;
}

/**
 * Check a new reader post, put the post in the queue and send the e-mail.
 * Returns ['ok' => bool, 'errors' => [sentences], 'values' => [field => text]].
 */
function z80b_submit(array $in): array
{
    $v = [];
    foreach (Z80B_LIMITS as $k => $max) {
        $v[$k] = z80b_clean($in[$k] ?? '', $max);
    }
    $errors = [];
    $fail = fn(string $e): array => ['ok' => false, 'errors' => [$e], 'values' => $v];

    if (!z80b_ready()) {
        return $fail('The blog cannot accept posts now. Try again later.');
    }
    // A field that a person does not see. Programs that fill in each field fill in this one.
    if (z80b_clean($in['website'] ?? '', 200) !== '') {
        return ['ok' => true, 'errors' => [], 'values' => []];
    }
    foreach (['name' => 'name', 'title' => 'title', 'text' => 'text'] as $k => $label) {
        $n = mb_strlen($v[$k]);
        if ($n < Z80B_MIN[$k]) {
            $errors[] = "Write a $label of at least " . Z80B_MIN[$k] . ' characters.';
        } elseif ($n > Z80B_LIMITS[$k]) {
            $errors[] = "Make the $label shorter: at most " . Z80B_LIMITS[$k] . ' characters.';
        }
    }
    if ($v['email'] !== '' && !z80b_valid_email($v['email'])) {
        $errors[] = 'Write a correct e-mail address, or leave the field empty.';
    }
    if ($v['link'] !== '' && !z80b_valid_url($v['link'])) {
        $errors[] = 'Write a link that starts with http:// or https://, or leave the field empty.';
    }
    if (($in['agree'] ?? '') !== 'yes') {
        $errors[] = 'Select the box that lets the site show your name and your text.';
    }
    if ($errors !== []) {
        return ['ok' => false, 'errors' => $errors, 'values' => $v];
    }
    if (!z80b_hcaptcha_ok(is_string($in['h-captcha-response'] ?? null) ? $in['h-captcha-response'] : '')) {
        return $fail('The captcha check failed. Do the captcha again.');
    }
    if (count(glob(z80b_dir('queue') . '/*.json') ?: []) >= Z80B_MAX_QUEUE) {
        return $fail('The queue of posts is full. Try again later.');
    }
    if (!z80b_rate_ok(true)) {
        return $fail('You sent too many posts. Wait one hour.');
    }
    $p = [
        'id' => z80b_new_id(), 'submitted' => z80b_now(),
        'name' => $v['name'], 'email' => $v['email'], 'title' => $v['title'],
        'text' => $v['text'], 'link' => $v['link'],
    ];
    z80b_write('queue', $p);
    if (!z80b_notify($p)) {
        error_log('z80r blog: mail() failed for post ' . $p['id']);
    }
    return ['ok' => true, 'errors' => [], 'values' => []];
}

/** The e-mail to the owner for a new post in the queue. */
function z80b_notify(array $p): bool
{
    $c = z80b_config();
    $to = (string) ($c['notify_to'] ?? '');
    if ($to === '') {
        return false;
    }
    $one_line = fn(string $s): string => trim((string) preg_replace('/[\r\n\t]+/', ' ', $s));
    $site = rtrim((string) ($c['site'] ?? 'https://www.awohl.com'), '/');
    $queue_url = $site . z80r_url('blog/review');
    $review_url = $queue_url . '?id=' . $p['id'];
    $waiting = count(glob(z80b_dir('queue') . '/*.json') ?: []);

    $body = "A reader sent a post to the z80replacement blog.\n"
          . "The post is in the queue. The post is not on the site.\n\n"
          . "Approve or reject the post:\n$review_url\n\n"
          . "Posts in the queue now: $waiting\n$queue_url\n\n"
          . 'Name:   ' . $one_line($p['name']) . "\n"
          . 'E-mail: ' . ($p['email'] !== '' ? $one_line($p['email']) : '(none)') . "\n"
          . 'Title:  ' . $one_line($p['title']) . "\n"
          . 'Link:   ' . ($p['link'] !== '' ? $one_line($p['link']) : '(none)') . "\n"
          . 'Sent:   ' . $p['submitted'] . "\n\n"
          . "--- Text ---\n\n" . $p['text'] . "\n\n--- End of the text ---\n";

    $headers = [
        'From: ' . $one_line((string) ($c['notify_from'] ?? 'noreply@awohl.com')),
        'MIME-Version: 1.0',
        'Content-Type: text/plain; charset=UTF-8',
        'Content-Transfer-Encoding: 8bit',
    ];
    if ($p['email'] !== '' && z80b_valid_email($p['email'])) {
        $headers[] = 'Reply-To: ' . $one_line($p['email']);
    }
    $subject = '[z80replacement blog] Post for review: ' . $one_line(mb_substr($p['title'], 0, 80));
    return mail($to, mb_encode_mimeheader($subject, 'UTF-8', 'Q'), $body, implode("\r\n", $headers));
}

// --- The review page --------------------------------------------------------

function z80b_session(): void
{
    if (session_status() !== PHP_SESSION_ACTIVE) {
        session_start(['cookie_httponly' => true, 'cookie_secure' => true, 'cookie_samesite' => 'Strict']);
    }
}

function z80b_csrf_token(): string
{
    z80b_session();
    if (!is_string($_SESSION['z80b_csrf'] ?? null)) {
        $_SESSION['z80b_csrf'] = bin2hex(random_bytes(16));
    }
    return $_SESSION['z80b_csrf'];
}

function z80b_csrf_ok(mixed $token): bool
{
    z80b_session();
    return is_string($token) && is_string($_SESSION['z80b_csrf'] ?? null)
        && hash_equals($_SESSION['z80b_csrf'], $token);
}

/**
 * The name of the person who logged in to the review page, or '' if that
 * person cannot review.  Only REMOTE_USER counts: Apache sets REMOTE_USER
 * after a correct login.  PHP_AUTH_USER does not count, because PHP fills
 * in PHP_AUTH_USER from any Authorization header, also when Apache did no
 * login check.  The login must also be in the list 'reviewers' of the
 * settings file.  With no list, nobody can review.
 */
function z80b_reviewer(): string
{
    $user = (string) ($_SERVER['REMOTE_USER'] ?? '');
    $reviewers = z80b_config()['reviewers'] ?? [];
    return $user !== '' && is_array($reviewers) && in_array($user, $reviewers, true) ? $user : '';
}
