# The project web site

The project web site is <https://www.awohl.com/z80replacement/>. This
file tells how the site is made and how to change the site when the
project changes. The work on the site started on 29 November 2026
([publish.md](publish.md) is the request).

## Where the parts are

| Part | Place |
|---|---|
| Page text | `web/pages/*.md` in this repository |
| Project posts of the blog | `web/blog/YYYY-MM-DD-name.md` |
| Page frame and the PHP pages of the blog | `web/php/*.php` |
| Static files (the block diagram, the GitHub social preview image) | `web/files/` |
| Style sheet of the project pages | `web/z80r.css` |
| Build script | `web/make_web.py` |
| Design documents shown on the site | `docs/*.md`, except `todo.md`, `pcbway_contest.md`, `publish.md` and `website.md` (`DOCS_EXCLUDE` in `web/make_web.py`) |
| Output (served by Apache) | `~/www/z80replacement/` on the web server |
| Page frame, menu and theme of awohl.com | `~/www/inc/site.php`, `~/www/assets/site.css` |
| Pointer on the awohl.com home page | the first `notice` block in `~/www/index.php` |
| Sitemap entries | `~/www/sitemap.php` |
| Catalog entry (Retro page, group "Hardware") | `~/www/inc/projects.php` |
| Settings of the blog (data folder, e-mail, hCaptcha keys) | `~/etc/z80r-blog.php` on the web server, not in git of this repository |
| Reader posts (queue, approved, rejected) | `~/var/z80r-blog/` on the web server |

The web server is the Linux machine that has the `~/www` checkout. The
Apache files in `/etc/apache2/sites-enabled` are symbolic links to
`~/etc/apache2`. The virtual host `httpx-awohl.conf` serves `~/www` and
runs each `.php`, `.html` and `.htm` file through PHP. The project site
needs three blocks in `httpx-awohl.conf` (added on 29 November 2026):

- `<Location /z80replacement/blog/review>`: the login of awohl.com
  (`~/etc/apache2/htpasswd`) for the review queue of the blog. Only the
  user wohl can log in (`Require user wohl`).
- `<Directory /home/wohl/www/z80replacement/_inc>`: `Require all
  denied`. The folder holds the PHP code and the settings of the pages.
- `<Directory /home/wohl/www/z80replacement>`: `Options -Indexes` (no
  folder lists).

The build script gives www-data only read access to the site that it
makes. The web server writes only to the data folder of the blog.

`~/www` is a git repository (the awohl.com site). Its `.gitignore` has
`z80replacement/`, because the build script makes that folder. The
source of the site is in this repository only.

## Tools

Install these Ubuntu packages on the web server. Use the KiCad PPA of
the current KiCad release, version 10 or later (in November 2026 the
PPA was `kicad-10.0-releases`):

```
sudo add-apt-repository -y ppa:kicad/kicad-10.0-releases
sudo apt-get update
sudo apt-get install --no-install-recommends kicad kicad-packages3d \
    python3-markdown python3-markdown-it python3-mdit-py-plugins \
    python3-matplotlib fonts-noto-cjk librsvg2-bin php-cli
```

KiCad 10 is necessary, because the board file has the KiCad 10 format.
`kicad-packages3d` gives the 3D models of the standard parts. The renders
show only the pads of 21 of the 159 parts (check of 29 November 2026 with
`kicad-packages3d` 10.0.8):

- The footprints in `hardware/schematic/z80r.pretty` have no 3D models.
  The parts with these footprints are U1 (FPGA), U5 (SRAM), U10 to U15
  (transceivers), U22 (eFuse) and L4 (inductor of the RP2354A). P1
  (socket pins), JP1 and JP2 (solder jumpers) and TP1 to TP4 (test pads)
  also use these footprints.
- The KiCad footprints of U2 (RP2354A), X1 and X2 (oscillators) and SW1
  (button) give a 3D model file that `kicad-packages3d` does not have.

## Build the site

1. Change the page text or the documents.
2. Run the build script:

   ```
   python3 web/make_web.py --verify https://www.awohl.com/z80replacement/
   ```

3. Open the changed pages in a browser. Look at the light and the dark
   theme (the button at the top right of the page).
4. Do a check of the text with the STE checker:

   ```
   python3 ~/src/claude-skills/tools/ste_check.py --tier B web/pages/*.md
   ```

5. Commit the changes in this repository.

The build script makes the site in `~/www/z80replacement.new`. Then the
script does a check of each link that starts with `/z80replacement/`.
If a link has no target, the script stops and the live site does not change.
If all links are good, the script puts the new folder in the place of the
live folder.

The 3D renders take about one minute each. The script keeps the renders
in `~/.cache/z80r-web` and makes new renders only when
`hardware/pcb/z80r.kicad_pcb` changes. `--no-renders` uses the last
renders, also when the board changed.

## What the build script makes

- One page for each file in `web/pages/`. The front matter gives the
  title, the lede (the text under the title) and the meta description.
- One page for each published document in `docs/`, and a list of the
  documents. Relative links to a published document go to its page.
  Other relative links go to the file on GitHub.
- `files/z80r-schematic.pdf` and `files/sch/<sheet>.svg` and `.png`
  from `hardware/schematic/z80r.kicad_sch` (`kicad-cli`).
- `files/board-top.png`, `board-bottom.png` and `board-iso.png` from the
  board (`kicad-cli pcb render`).
- `files/z80r-bom.csv` and the BOM table on the BOM page, from
  `make_fab.bom()` in `hardware/pcb/make_fab.py`. The table goes in the
  place of the line `<!-- BOM_TABLE -->` in `web/pages/bom.md`.
- `files/z80r-panel-1x2.png` from `hardware/pcb/make_panel_drawing.py`.

## The blog

The blog is at <https://www.awohl.com/z80replacement/blog/>. The blog
has two kinds of post:

- Project posts: Markdown files in this repository. The build script
  makes a page for each file.
- Reader posts: a reader sends a post with the form at
  `/z80replacement/blog/submit/`. The post goes into a queue. Only an
  approved post shows on the site.

To add a project post:

1. Make the file `web/blog/YYYY-MM-DD-name.md`. Use lower-case letters,
   digits and hyphens in the name.
2. Start the file with the front matter `title`, `date`, `summary` and
   `desc`. The date must be the date of the file name.
3. Write the text in Markdown, in STE.
4. Build the site and commit the file.

To review the reader posts:

1. Read the e-mail "[z80replacement blog] Post for review". The e-mail
   goes to the `notify_to` address of `~/etc/z80r-blog.php` (the address
   of the awohl.com contact form).
2. Open the link in the e-mail. The review page asks for the login of
   awohl.com. Only the user wohl can open the page: Apache has
   `Require user wohl`, and the PHP page accepts only the logins in the
   list `reviewers` of `~/etc/z80r-blog.php`. To add a reviewer, add the
   name in both places.
3. Click "Approve: show on the site" or "Reject". The review page also
   lists the posts on the site and the rejected posts. "Remove from the
   site" moves an approved post to the rejected posts.

The PHP code is in `web/php/`: `frame.php` (the page frame of all
project pages), `blog.php` (the queue, the checks and the e-mail) and one
file for each blog page. The build copies `frame.php` and `blog.php` to
`_inc/`, and writes `_inc/site_config.php` (the menu, the status line
and the path of the settings file) and `_inc/blog_posts.php` (the list
of the project posts).

Each reader post is a JSON file in `~/var/z80r-blog/queue/`,
`approved/` or `rejected/`. A build of the site does not change these
files. The folder has the ACL of `~/bin/xsetfacl_wohl.bash` (wohl and
www-data can write, other users cannot read), plus a default entry for
wohl. Without the default entry for wohl, wohl cannot read a folder that
the web server makes:

```
sudo setfacl -R -d -m u:wohl:rwX ~/var/z80r-blog
```

Make a backup of the folder with the other server data.

The JSON files have the e-mail address of the reader. The site never
shows the address.

The checks of a reader post:

- hCaptcha, with the keys of the awohl.com contact form.
- A hidden field that only programs fill in.
- At most 3 posts from one address in one hour (`rate.json` keeps a hash
  of the address, not the address).
- At most 200 posts in the queue.
- Lengths: name 2 to 80 characters, title 5 to 120, text 20 to 8000,
  link up to 300 (http or https only).

The site shows a reader post as plain text: the code escapes all HTML,
makes a paragraph from each block of lines, and makes links only from
http and https URLs, with `rel="nofollow ugc noopener noreferrer"`.

To do a test of the form with no real post and no e-mail:

1. Make a copy of the settings file with a test data folder and an empty
   `notify_to`.
2. Put the hCaptcha test keys in the copy: the site key
   `10000000-ffff-ffff-ffff-000000000001` and the secret
   `0x0000000000000000000000000000000000000000`.
3. Build a test site with `--blog-config` and `--out` (a folder next to
   a copy of `~/www/inc`).
4. Send the form with the response `10000000-aaaa-bbbb-cccc-000000000001`.

## Rules for the text

- Write all text in Simplified Technical English
  (`~/src/claude-skills/skills/simplified-technical-english.md`). Use
  Tier B for description and Tier A for procedures. The two request
  texts on the AI page are the words of the owner. Do not change them.
- Give no personal information: no name of a PCBWay person (write "the
  sales rep"), no e-mail address, no postal address, no phone number, no
  picture of an account page, no parcel label.
- Do not copy the words of the PCBWay sales rep. Write the facts in your
  own words.
- Do not say that the hardware works until a board passed the test.
  Call a simulation result a simulation result.
- Do not put the Gerber files or the placement file on the site before
  the first boards pass the board test
  ([pcbway_contest.md](pcbway_contest.md), "The board test"). The
  repository is public from 29 November 2026 and has the KiCad files.
- Before you add a photo, remove the location and the camera data:
  `exiftool -all= photo.jpg`.

## Changes when the project changes

Do these changes when the event occurs. Then build the site again.

| Event | Change |
|---|---|
| Each change of status | `STATUS` in `web/make_web.py`, the status section of `web/pages/index.md`, the README warning, the "Status" section of the README and the pointer in `~/www/index.php` |
| A new PCBWay message or cart change | Add a dated line to `web/pages/pcbway.md`. Use the facts of `docs/todo.md`, in your own words. |
| The Chinese text of a message | Add the original and an English translation to `web/pages/pcbway.md`. The full texts of the messages are only in the PCBWay Message Center now. |
| A new quote, a payment or a shipping cost | `web/pages/pricing.md` |
| A BOM change | The table changes when you build. Change the text of `web/pages/bom.md` (stock check date, changed parts). |
| A schematic or board change | The PDF, the sheets and the renders change when you build. Change `web/pages/design.md` if the text is old. |
| New commits | Add the events to the design log in `web/pages/ai.md`, and count the `Co-Authored-By` lines again. |
| The boards arrive | Add photos to `web/files/`, the result of each test step to `web/pages/index.md` and `web/pages/design.md`. |
| The repository became public (done on 29 November 2026) | `REPO_PUBLIC = True` in `web/make_web.py`, no "not public yet" on the pages, the catalog entry in `~/www/inc/projects.php`. Upload `web/files/social-preview.png` in the GitHub settings of the repository ("Social preview"): the GitHub API cannot set the image. |
| A new project post | See "The blog". |
| A new document in `docs/` | Add its line to the README list. The build script gives the document a page. If the document must stay private, add it to `DOCS_EXCLUDE` in `web/make_web.py`. |
| The contest entry | Add the URL of the PCBWay project page to `web/pages/index.md`. |

## Changes to awohl.com

The pointer to the project is the first `notice` block in
`~/www/index.php`. The block shows only when
`~/www/z80replacement/index.php` exists. The sitemap entries are in `~/www/sitemap.php`. Commit
these files in the `~/www` repository. The awohl.com files follow
`~/www/inc/GLOSSARY.md`.
