# Work in progress

State of 29 November 2026, second session (on the Mac with Chrome).
Read this file first. When an item is done, remove the item from this
file.

Done in the second session: the Chinese PCBWay message texts are on the
PCBWay page (`web/pages/pcbway.md`), the GitHub social preview image is
set, and the small document items (R2 width, `board_pins.md` status,
JP1 and JP2, the cost totals, the first-load procedure in
`docs/recovery.md`) are fixed.

The site build of 29 November 2026 (commit `abd3c9a`, over ssh from the
Mac) published these changes. `--verify` gave "ok" for all 11 pages.

## PCBWay answered on 28 and 29 November 2026

`docs/todo.md`, "Before the order of the boards", has the 2 answers and
the cart of 29 November 2026. Open:

- The owner answered on 30 November 2026 (01:54 PCBWay date): yes to
  0.5 oz finished outer copper, and a list of the 4 questions of 24 to
  27 November that are still open (V1 via fill, the U5 conditions, the
  fiducials, the stack-up and the panel working file).
- The sales rep answered on 30 November 2026 (14:16) only about the
  contest. The owner leaves the contest question open for now.
- The owner asked again on 3 December 2026 (18:41 PCBWay date). The
  sales rep answered all 5 items on 4 December 2026 (17:59). PCBWay
  confirmed the copper and the V1 via fill. The rail fiducials are
  sufficient. U5 comes from local stock with no sealed bag. The
  stack-up and the panel working file come after the order.
- The owner answered on 5 December 2026 (01:08 and 01:09 PCBWay date),
  in English and Chinese (`docs/todo.md`):
    - U5 from local stock is OK with conditions: date code 2020 or
      newer, not used or reballed, a bake per J-STD-033 (U5 is MSL 3),
      and the label photo and the price before the purchase.
    - No production before the owner approves the stack-up and the
      panel working file.
    - The cart still shows the old copper remark.
- Messages of 6 to 10 December 2026 (`docs/todo.md`). PCBWay confirmed
  the copper. PCBWay also confirmed: no production before the owner
  approves the stack-up and the working files. The supplier sends the
  U5 photos only after the order. The owner accepted this on
  10 December (00:23 PCBWay date). The condition is no SMT assembly of
  the board before the owner approves the U5 label and chip photos.
- The stock check of 9 December 2026 (`docs/bom_stock.md`) found no
  unavailable line. U3 is thin: Mouser 0, LCSC 13, Digi-Key 5.
- The checkout of 10 December 2026 gave $1,598.42 for 2 boards. The
  US duty and tax is $441.42: 37.5% Section 301 duty plus the customs
  processing fee. The owner did not pay. `docs/us_build.md` gives the
  duty rules and 3 companies in the USA that can possibly make the
  board: Sierra Circuits, AdvancedPCB and MacroFab. None publishes a
  price.
- Quote requests of 9 December 2026: AdvancedPCB (contact form, no
  file) and MacroFab (RFQ with `hardware/pcb/fab/quote/z80r-quote.zip`)
  are sent. The Sierra Circuits form is filled in, but waits for the
  owner: one question and the reCAPTCHA.
- Next: the owner decides between the quotes from the companies in the
  USA and the PCBWay payment. After the payment, PCBWay sends the
  stack-up, the panel working file and the U5 photos for approval.
- The site shows the events up to 10 December 2026 (Pricing, PCBWay
  and BOM pages, and the docs cost.md, bom_stock.md and us_build.md).
- The site shows the events up to 5 December 2026, 01:09 (PCBWay,
  Pricing, BOM and Design pages, and the docs pcb.md, cost.md and
  sram.md; commit `0596093`, built on awohl6 over ssh from Windows;
  `--verify` gave "ok" for all 11 pages). For the next message or cart
  change, follow `docs/website.md`, "Changes when the project changes".

## Replies in the Google Groups (9 December 2026)

`docs/group_replies.md` has the replies in rc2014-z80, retro-comp and
s100computers up to 9 December 2026. It also has the checks of the
claims, the proposed work and the questions for the owner. The fixes to
`cost.md`, R5, the README, `prior_art.md` and 3 site pages are on the
site (commit `e3bd322`, built on awohl6 over ssh from Windows). The
`--verify` check gave "ok" for all 11 pages. Open:

- The owner reads `docs/group_replies.md`, which names the posters with
  the names that the groups show.
- The owner answers the questions in `docs/group_replies.md`.
- Nobody replied in the threads. The posts still say "optically".

## Decisions of the owner (29 November 2026)

The owner keeps these 4 items as they are, with no change:

- The first name of the sales rep stays in the git history (the message
  of commit `83ed6a2` and old versions of `docs/todo.md`).
- `docs/todo.md` keeps the PCBWay item numbers.
- The repository stays public before the board test.
- The 3 logins of `~/etc/apache2/htpasswd` stay. Only `wohl` can open
  the blog review page.

## Small items that are open

- The 3D renders show only the pads of the parts with no 3D model: U1,
  U5, U10 to U15, U22, L4, P1, U2, X1, X2 and SW1 (`docs/website.md`).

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
