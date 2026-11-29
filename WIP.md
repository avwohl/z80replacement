# Work in progress

State of 29 November 2026. The owner stops this session and starts a
new session on a computer with Chrome. Read this file first. When an
item is done, remove the item from this file.

## Next task: the Chinese PCBWay message texts

The owner asked: "add the Chinese PCBWay message texts to the PCBWay
page".

Goal: the PCBWay page (`web/pages/pcbway.md`, section "The full texts
of the Chinese messages") shows each Chinese message of the owner with
an English translation.

Facts:

- The full Chinese texts are only in the PCBWay Message Center. The
  Linux web server has no copy. A search of `~/src`, `~/.claude` and
  the git histories of this repository and of `awohl-claude` found only
  the factory terms (memory note `pcbway-messages-short-bilingual`) and
  the labels of the panel drawing (`hardware/pcb/make_panel_drawing.py`).
  The page already shows these terms and labels.
- The messages (PCBWay date, GMT+8). Each time, the owner sent one
  English message and one Chinese message with the same items:

  | PCBWay date | Items | Length (English, Chinese) |
  |---|---|---|
  | 25 November 2026, 03:32 and 03:33 | 8: the short panel text, with the panel drawing | not in the record |
  | 25 November 2026, 22:04 | 6: Gerber question, X-out, depanel, board type, X-ray test, parts quote | 784, 558 characters |
  | 27 November 2026, 23:30 | 6: purchase of U1 and U5, U5 conditions, copper, fiducials, X-ray test, panel working file | 789, 446 characters |

Steps:

1. Start Claude Code in this repository on the computer with Chrome.
   Type `/chrome`.
2. Open the Message Center thread with the sales rep. The memory note
   `pcbway-message-center` gives the URL and how to read the page. The
   owner must be logged in. Never type the password.
3. Copy only the messages of the owner (the messages that show "Me"):
   the 3 Chinese messages and the 3 English messages. Do not copy a
   message of the sales rep. PCBWay did not give permission for a copy.
4. In each copied text, replace each PCBWay item number (`W1107905...`,
   `T-...W1107905...`) with "[PCB item]" or "[assembly item]". Remove a
   name of a PCBWay person. Show each change as "[...]".
5. In `web/pages/pcbway.md`, replace the section "The full texts of the
   Chinese messages". For each of the 3 times, give:
   - the Chinese text, unchanged except the changes of step 4, in a
     fenced code block with the language `text`
   - an English translation of the Chinese text. Make the translation
     word for word where possible. Check the translation with a Google
     Translate round trip (memory note `pcbway-messages-short-bilingual`).
   - the English message of the owner, for comparison
6. Run the checks:
   - `python3 ~/src/claude-skills/tools/ste_check.py --tier B web/pages/pcbway.md`
     (the Chinese blocks and the copied English messages are Tier E:
     do not change them)
   - `grep -n "W1107905\|T-5C" web/pages/pcbway.md` gives nothing
   - the Markdown lint of `web/make_web.py`:
     `python3 -c "import sys; sys.path.insert(0, 'web'); import make_web as m; t = open('web/pages/pcbway.md').read(); meta, b = m.front_matter(t, 'pcbway.md'); print(m.lint_page(b, 'pcbway.md') or 'lint ok')"`
7. Commit and push.
8. Build the site on the Linux web server (only that machine has KiCad
   10, `kicad-cli` and the awohl.com files):

   ```
   cd ~/src/z80replacement
   git pull
   python3 web/make_web.py --verify https://www.awohl.com/z80replacement/
   ```

## Second task with Chrome: the GitHub social preview

The GitHub API cannot set the social preview image.

1. Open https://github.com/avwohl/z80replacement/settings in Chrome.
2. In "Social preview", click "Edit", then "Upload an image...".
3. Select `web/files/social-preview.png` (1280 x 640 pixels). The image
   is also at https://www.awohl.com/z80replacement/files/social-preview.png.
4. Open https://github.com/avwohl/z80replacement and check the image in
   a link preview.

## Decisions of the owner that are open

- The public git history has the first name of the sales rep: the
  message of commit `83ed6a2` and old versions of `docs/todo.md`. Only a
  history rewrite and a force push remove the name. The commit hashes in
  the documents then change.
- `docs/todo.md` (HEAD) still has the PCBWay item numbers. The site does
  not publish `docs/todo.md`, but the repository is public.
- The repository became public before the board test. The KiCad files
  are in the repository.
- The 3 logins of `~/etc/apache2/htpasswd`: only `wohl` can open the
  blog review page now.

## Small items that are open

- Documents that disagree (the site publishes these documents):
  - `docs/requirements.md` R2 says that the module has the width of a
    DIP-40 Z80. The board is 8 mm wider (25.34 mm).
  - `docs/board_pins.md` still says "STATUS: IN THE DRAFT SCHEMATIC".
  - `docs/recovery.md` and `docs/usb_power.md` disagree about JP1 and
    JP2.
  - `docs/todo.md` (lines 202 and 851) says that `docs/cost.md` gives
    $113.39 a board. `docs/cost.md` now gives $113.28 (the inductor L3
    left the board with the DDR3L).
- `web/pages/build.md` uses the commands of `docs/todo.md`, "First load
  of a new board". Move these commands into a published document, for
  example `docs/recovery.md`.
- The 3D renders show only the pads of the parts with no 3D model: U1,
  U5, U10 to U15, U22, L4, P1, U2, X1, X2 and SW1 (`docs/website.md`).
- On the Linux web server, `install.sh` of `awohl-claude` replaced
  `~/.claude/settings.json` with the shared settings. The old file is
  `~/.claude/settings.json.pre-awohl-claude.20261129-090207` (model
  `opus[1m]`, mode `bypassPermissions`).

## State of the site

- Live at https://www.awohl.com/z80replacement/. Source: `web/`. Notes:
  `docs/website.md`.
- The blog queue is empty. The test post is deleted. Only the user
  `wohl` can open the review page.
- The contest research of 29 November 2026 is on the AI page ("The AI
  setup") and in the summary of the session: the module fits the PCBWay
  9th Project Design Contest (Open Theme, deadline 24 January 2027).
  The PCBWay x Tindie AI Hardware Design Contest needs an AI function in
  the hardware and a working board.
- The next steps of the order are in `docs/todo.md`, "Before the order
  of the boards": the answers of PCBWay, a new stock check of each BOM
  line, and the payment.
