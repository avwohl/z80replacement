# Work in progress

State of 29 November 2026, second session (on the Mac with Chrome).
Read this file first. When an item is done, remove the item from this
file.

Done in the second session: the Chinese PCBWay message texts are on the
PCBWay page (`web/pages/pcbway.md`), the GitHub social preview image is
set, and the small document items (R2 width, `board_pins.md` status,
JP1 and JP2, the cost totals, the first-load procedure in
`docs/recovery.md`) are fixed.

## Next task: build the site on the Linux web server

The site does not show the changes of the second session yet. Only the
Linux web server has KiCad 10, `kicad-cli` and the awohl.com files:

```
cd ~/src/z80replacement
git pull
python3 web/make_web.py --verify https://www.awohl.com/z80replacement/
```

A scratch build on the Mac (pages and documents only, no KiCad) found
no broken link in the changed files.

## PCBWay answered on 28 and 29 November 2026

`docs/todo.md`, "Before the order of the boards", has the 2 answers and
the cart of 29 November 2026. Open:

- The owner answers the copper question: the sales rep wrote that the
  online order selected 1 oz finished copper, and asked if PCBWay must
  change the value to 0.5 oz. The owner wrote "0.5 oz finished is
  correct" on 27 November.
- Check the updated quoted BOM
  (`Updated-...-2units-z80r-bom(2026-11-29).xls`, attachment of the
  message of 29 November in the Message Center thread) line by line
  against `hardware/pcb/fab/z80r-bom.csv`. On 29 November 2026 Chrome
  on the Mac did not save the file: a script save and a click on the
  link both gave no file in `~/temp/in` (the Chrome download folder).
  The page fetch of the file worked (121,344 bytes).
- Add log entries for the messages of 28 and 29 November and the cart of
  29 November to `web/pages/pcbway.md`. Then change the dates in the
  lede and the desc of the page ("6 to 27 November 2026") and the
  section "Open items on 27 November 2026".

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
