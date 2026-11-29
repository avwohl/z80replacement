# The PCBWay contest and the public release

This file is the plan for the entry of the module in the PCBWay 9th
Project Design Contest. The file also gives the order of these public
steps:

- the GitHub repository and the release files
- the comments on the commit log
- the log of the PCBWay messages
- the videos
- the PCBWay project page and the contest entry
- the PCBWay Share&Sell

The rule of the owner: nobody gets the files to build a board before the
first boards pass the board test. Each public step in this file has a
gate that follows from this rule.

Names in this file:

- "The module" is the design. "A board" is a module that PCBWay made.
- "The contest page" is the page of the contest on the PCBWay site.
  "The PCBWay project page" is the page of this project in the PCBWay
  Community.
- "The public day" is the day of step 2, when the repository becomes
  public.

The facts are from 27 November 2026. PCBWay can change the contest rules
(rule 9 of the contest). Read the contest page again before each public
step. [plan.md](plan.md), "Phase 6: release", is the general release
plan. This file adds the contest and the dates.

## The contest

- Name: PCBWay 9th Project Design Contest,
  <https://www.pcbway.com/activity/9th-project-design-contest.html>.
- Theme: "Open Theme". The module does not fit the other themes (Edge AI
  & IoT, Robotics, Power, Mechanical).
- Submission period: 1 September 2026 to Sunday 24 January 2027. The
  contest page gives no time zone. Review: 25 January to 25 February
  2027. Results: 5 March 2027.
- Score weights: Project Design 30 %, Practical Impact 30 %, Project
  Documentation 25 % (open-source files count in favor), Project
  Popularity 15 % (community votes, shares and comments).
- Prizes: first prize $2000 (1 winner), second prize $1500 (2 winners),
  third prize $800 (3 winners), Popular Design prize $100 (10 winners).
  Each project of sufficient quality gets 600 Beans, which buy a
  Raspberry Pi Pico 2 in the PCBWay store.
- Rule 1: the project must be original, and created or updated and
  submitted in the submission period. The first commit of this
  repository is from 6 November 2026.
- Rule 2: the owner keeps the IP. The owner is responsible for the
  rights of other persons in the entry.
- Rule 3: PCBWay recommends complete files (PCB, Gerber, BOM,
  schematic, source code). The files are not mandatory.
- Rule 5: PCBWay can show the project in its web pages and promotion.
- The entry is a PCBWay project page. The project form has a "Save
  drafts" button, but no private or unlisted setting. The form needs at
  least one CAD file or technical drawing. The field "Gerber Download"
  can be set to "Not allowed".
- The rules say nothing about AI-assisted design and nothing about a
  built board. On 22 November 2026 a user asked on the contest page if a
  design must be built. The question had no answer on 27 November 2026.

Other contests:

- The "PCBWay and Tindie 2026 AI Hardware Design Contest" (submissions to
  31 January 2027) is for hardware with AI functions and needs a working
  prototype. The module has no AI function. Thus the module does not fit.
- The 2026 KiCad PCB Design Contest closed on 15 June 2026.
- The PCBWay 12th Anniversary Badge Design Contest (closed) did not
  accept AI-generated content. The rules of the 9th contest have no such
  limit. The owner states the AI help on the PCBWay project page (see
  "The statement about AI") and does not ask PCBWay about the AI help.

The estimate of the chances of the entry (27 November 2026): the strong
criteria are Project Design and Documentation. Practical Impact is the
weak criterion, because retro computing has a small audience. A video of
the module in a real Z80 system is the best way to raise Practical
Impact. A realistic result is the participation award or a Popular
Design prize. A third prize is possible with a video of a working board.

## Questions to PCBWay

Send these questions to partner@pcbway.com (the contact on the contest
page) before 15 January 2027. The e-mail is in English only. The draft
of 27 November 2026 has the 6 questions below, in this order:

1. Can a design that nobody has built and tested yet enter the
   contest? If the boards arrive late, the owner submits the design
   files, renders and documents with a "not tested yet" status.
2. Can the owner change the PCBWay project page after the submission,
   during the review? For example, to add the results of the board test
   and photos.
3. Which time zone applies to the deadline of 24 January 2027?
4. Can one PCBWay project page be the contest entry and the Share&Sell
   project of the order?
5. The project form needs a CAD file or a technical drawing. Is a
   schematic PDF with a PNG drawing of the panel sufficient, with
   "Gerber Download" set to "Not allowed"?
6. Can the PCBWay project page link to a GitHub repository for the
   source files, in place of an upload of the files?

## The board test

The board test is the gate for each public step that gives build files.
The owner sets the pass line before the boards arrive. The suggested
minimum:

- [plan.md](plan.md), "Phase 4: bring-up", steps 1 to 5: rails, USB, a
  test bitstream, the configuration flash and DONE, and a ROM boot in an
  RC2014 at 7.3728 MHz.
- [recovery.md](recovery.md), "First load of a new board", steps 1 to 11.

Suggested rule for 2 boards: the board test passes if at least one board
passes the minimum. The owner must also know the cause of a failure on
the other board (for example a solder defect). If no board passes, use case 2 of
"Fallback". The PCBWay project page gives the number of boards that
pass.

Phase 4 steps 6 to 11 (trace comparison, bus clock to 20 MHz, memory
modes, USB power, GDB debug, current) can come after the submission.
This order needs an answer to question 2 that permits a change of the
PCBWay project page during the review. The PCBWay project page then
gives the status of each step.

## Timeline

The dates assume that PCBWay finishes the assembled boards 36 days after
the payment. On 27 November 2026 the cart gave 2 January 2027 for a
payment on the same day. DHL from China to the USA takes 2 to 4 days
([cost.md](cost.md), the PCBWay shipping quote), plus customs. The cart
dates move each day until the payment.

| Date | Step |
|---|---|
| Fri 27 Nov 2026 | Plan written. The order waits for the answers of PCBWay to 6 items ([todo.md](todo.md), "Before the order of the boards"). |
| Mon 30 Nov or Tue 1 Dec 2026 | Recommended payment day, after a new stock check of each BOM line. |
| Fri 4 Dec 2026 | Latest payment day for a tested entry. No slack for a delay. |
| Sat 26 Dec to Mon 28 Dec 2026 | PCBWay finish of the bare PCB for a payment on 30 November or 1 December (estimate, 26 to 27 days). |
| Tue 5 Jan to Wed 6 Jan 2027 | PCBWay finish of the assembled boards for a payment on 30 November or 1 December (estimate). |
| Thu 7 Jan to Thu 14 Jan 2027 | The boards arrive. The board test starts on the same day. |
| Tue 12 Jan 2027 | Check: if the boards have not shipped, prepare the fallback entry in parallel. |
| Fri 15 Jan 2027 | Latest day to start the board test. The answers of PCBWay to the questions are necessary on this day. |
| Mon 18 Jan 2027 | Decision day: tested entry, fallback entry or no entry (see "Fallback"). |
| Tue 19 Jan 2027 | Latest day for the result of the board test. Steps 2 to 5 start. |
| Thu 21 Jan 2027 | Repository, release, videos and PCBWay project page text are complete. |
| Fri 22 Jan 2027 | Target day of the submission. |
| Sat 23 Jan 2027 | Last safe day. |
| Sun 24 Jan 2027 | Deadline. Do not use this day: the time zone is not known until PCBWay answers question 3. |
| 25 Jan to 25 Feb 2027 | Review. Promotion for the popularity score continues. |
| Sat 6 Feb 2027 | Chinese New Year. A delay of the boards past mid January is a risk. A revision B order waits until after the holiday. |
| Fri 5 Mar 2027 | Results. |

## The order of the public steps

Do the steps in this order. Do not start a step before its gate is
true. Steps 2 to 5 must take at most 3 days. Thus prepare all files,
texts and videos in step 0.

### Step 0: private work (start now)

Gate: none. Nothing in this step is public.

1. Get the answers of PCBWay to the 6 order items of 27 November 2026
   ([todo.md](todo.md), "Before the order of the boards"). The 6 order
   items are not the questions of "Questions to PCBWay".
2. Do a new stock check of each BOM line ([bom_stock.md](bom_stock.md)).
3. Pay for the order on Monday 30 November or Tuesday 1 December 2026. A
   payment after Friday 4 December 2026 puts the plan in case 3 of
   "Fallback".
4. Send the questions to PCBWay (see "Questions to PCBWay").
5. Make the changes of "Repository changes before the public day" in a
   new branch. Do not push the branch to a public place.
6. Write `docs/design_log.md` (see "Comments on the commit log").
7. Write `docs/pcbway_log.md` (see "The log of the PCBWay messages").
8. Make the files of "The GitHub release" that need no board: the
   schematic PDF, the board renders and the panel drawing.
9. Make the cover image (ratio 7:5) from a render.
10. Write the text of the PCBWay project page in a local file. Do not
    upload a file to PCBWay. With "Save drafts", check that the form
    accepts a PDF or a PNG as the technical drawing.
11. Record video 2 and the render version of video 1 (see "Videos"). Do
    the recording after the changes of item 5, so that the screen shows
    the new text. Upload the videos as Private.
12. Prepare the bench: current-limited 5 V supply, multimeter, RC2014,
    logic analyzer, USB-C cable, camera stand, screen capture.
13. Build `firmware/build/z80r_usb.uf2`, `gateware/top/build/top-85k.bit`
    and the ROM slot files before the boards arrive.

### Step 1: the board test

Gate: the boards arrived.

1. Do the board test (see "The board test") on each board.
2. Record the board test for video 3. Record the steps that fail also.
3. Take photos of the top, the bottom and the board in the RC2014. Keep
   the parcel label and the address out of the photos.
4. Write the result of each step in [todo.md](todo.md), "First load of a
   new board".

### Step 2: the repository becomes public

Gate: all of these conditions are true.

- The board test passes.
- The changes of "Repository changes before the public day" are on
  `main`.
- `docs/design_log.md` and `docs/pcbway_log.md` are on `main`.
- The milestone tags of "Comments on the commit log" exist.
- The z80fpga repository is public, and the note in
  `gateware/top/z80fpga-wait-hold.patch` gives the base commit.

Steps:

1. Change the README warning and the README status to the result of the
   board test and the date.
2. Do a new stock check of each BOM line ([bom_stock.md](bom_stock.md)).
3. On GitHub, set the repository to public.
4. Push `main` and the tags. Do not push the local `worktree-wf_*`
   branches.
5. Make the GitHub release (see "The GitHub release").
6. Set the GitHub "About" text and the topics, for example `z80`,
   `fpga`, `ecp5`, `kicad`, `retrocomputing`, `rc2014`,
   `open-hardware`. Upload the cover image as the social preview.
7. Change the sentence "The repository is private at this time" in
   [licensing.md](licensing.md) to the date of the public day.

The hardware notice asks for the source location on the product
([licensing.md](licensing.md), "Source location on the board"). The
silkscreen of the board has `github.com/avwohl/z80replacement`. Thus the
repository must be public before a board goes to a person outside the
project. The source location must stay available for at least three
years (CERN-OHL-S-2.0, section 1.9).

### Step 3: check the public repository

Gate: the repository is public.

1. On github.com, make sure that the tags, the release,
   `docs/design_log.md` and `docs/pcbway_log.md` show.
2. Open each link of the README.

### Step 4: the videos become public

Gate: the repository is public. Each video claims only the steps that
passed.

1. Record the final version of video 1 with the photos and the shots of
   the real board.
2. Set the videos from Private to Public.
3. Put these items in the description of each video: the repository
   URL, the licenses, the chapters and the status of the board test.

### Step 5: the PCBWay project page and the contest entry

Gate: steps 2 to 4 are done, and the answers of PCBWay to the questions
permit the entry.

1. In the PCBWay Community, click "Create a project". Select the type
   PCB.
2. Fill in the form from the local text of step 0. Use "Save drafts"
   while you write.
3. Attach the cover image, the photos, the schematic PDF, the renders
   and the panel drawing. If the answer to question 5 asks for a CAD
   file, attach the KiCad files also.
4. Give the links to the GitHub release for the Gerber files and the
   BOM. If the answer to question 6 does not permit a link, upload the
   files.
5. Select "Submit Project to..." and "9th Project Design Contest - Open
   Theme". Click "Submit".
6. Do the submission on Friday 22 January 2027 at the latest, or
   earlier if the answer to question 3 gives an early time zone.
7. Add the URL of the PCBWay project page to the description of each
   video and to the GitHub "About" web site field.

PCBWay reviews the PCBWay project page before the page is public. The
fields are in "The PCBWay project page".

### Step 6: Share&Sell

Gate: all of these conditions are true.

- The board test passes.
- The order has the status "Delivery" in the PCBWay account.
- The answer to question 4 permits the contest entry and Share&Sell on
  one PCBWay project page, or the owner makes a second page.
- A new stock check of each BOM line is done on the same day.

Do the steps of [todo.md](todo.md), "Share the board on PCBWay (after
the boards work)". Share&Sell gives other persons an order button for
the board. Do not click "Start Sharing" before the PCBWay project page
gives the result of the board test. The owner can stop Share&Sell at
any time. Step 6 can come after 25 January 2027.

### Step 7: promotion

Gate: the PCBWay project page is public.

1. Post the links in the RC2014 group, in retro computing forums and on
   Hackaday.io. Each post gives the status of the board test.
2. Answer the comments on the PCBWay project page.
3. Post again once each week until 25 February 2027.

## Fallback

On Monday 18 January 2027, select one of these three cases:

1. The board test will pass by Tuesday 19 January: do the steps 2 to 7.
2. The boards arrived but failed: submit a PCBWay project page with the
   result of the board test, the defects and the plan for revision B.
3. The boards are not on the bench: submit a PCBWay project page with
   the documents, the renders, the schematic PDF and the warning "NOT
   TESTED YET. DO NOT BUILD.", or make no entry. Make an entry only if
   PCBWay accepts a design that nobody has built (question 1).

In cases 2 and 3:

- Keep the repository private. Give no repository URL on the PCBWay
  project page, in the video descriptions or in the README.
- Attach the schematic PDF and the panel drawing as the technical
  drawing (question 5). Set "Gerber Download" to "Not allowed".
- If the answer to question 5 asks for a CAD file, attach a STEP model
  of the board (`kicad-cli pcb export step`). A STEP model has no
  copper or drill data.
- Put no Gerber, BOM, placement or KiCad files on the PCBWay project
  page. Do no Share&Sell.
- Give the design log and the PCBWay log as text in the description.
- The videos show only the steps that passed.
- Send no board to a person outside the project (see step 2).

## Repository changes before the public day

The audit of 27 November 2026 read the files and the history of the 130
commits. The audit found no secret, key, password, phone number or
postal address. A history rewrite is not necessary. Each change below is
a new commit.

Licenses and notices:

- [ ] `LICENSE`, the appendix "How to apply these terms": replace the
      text left from another project ("reimplemenation of cp/m era mbasic
      interpreter", "Copyright (C) 2025") with the name of this project
      and 2026.
- [ ] `firmware/src/usb_descriptors.c`: the layout of the MS OS 2.0
      descriptors comes from the TinyUSB example webusb_serial (MIT).
      Add the TinyUSB copyright line and the MIT notice.
- [ ] [licensing.md](licensing.md): add a LiteDRAM credit (BSD-2-Clause)
      for `gateware/ddr/`, which is history. Add the Lattice pinout file
      as the source of `hardware/schematic/ecp5_csfbga285.csv`.
- [ ] `gateware/top/z80fpga-wait-hold.patch`: add a note with the base
      commit of z80fpga and GPL-3.0-or-later.
- [ ] Add the SPDX line to the files that have none: the Z80 test
      programs `gateware/*/*.z80` and `hardware/pcb/make_panel_drawing.py`.
- [ ] Add a trademark line to the README and to
      [licensing.md](licensing.md): "Z80 and Zilog are trademarks of
      their owners. This project has no connection to Zilog." No such
      line is in the repository now.

Text:

- [ ] README, "Status": "The project has a plan and no hardware yet" is
      old. Give the design state and the result of the board test.
- [ ] README, the warning: keep the warning until the board test passes.
      Then give the result of the board test and the date.
- [ ] README, "Manufacture": read the text about PCBWay and API keys
      again. PCBWay judges read the repository.
- [ ] README: add the link lines of `docs/design_log.md` and
      `docs/pcbway_log.md`. The link line of this file is in the README
      since 27 November 2026. Add one line about the AI help, with a link
      to `docs/design_log.md` for the statement (see "The statement
      about AI").
- [ ] README: keep the README at 150 lines or fewer (114 lines on 27
      November 2026). Put the details in `docs/` files.
- [ ] README and release notes: say that only the full version
      (LFE5U-85F) has boards. The lite version (LFE5U-12F) has no board
      and no release files ([plan.md](plan.md), "Phase 5").
- [ ] User guide ([plan.md](plan.md), "Phase 6", item 3): write the
      guide (install, the memory modes, the USB tool) before the public
      day, or write in the README that the guide is not written yet.
- [ ] [todo.md](todo.md): replace the first name of the PCBWay sales rep
      (11 places) with "the sales rep". Write the words of the sales rep
      in your own words, or remove the words.

Repository hygiene:

- [ ] Add `.claude/` to `.gitignore`.
- [ ] Run `git gc` before the first public push.
- [ ] Run `git ls-files --eol` and make sure that no file in the index
      has CRLF line ends.

These items stay in the history, and the owner accepts the items:

- 57 commits have a `Claude-Session:` line with a link to a private
  claude.ai session. The links need a login and show nothing.
- Old versions of [todo.md](todo.md) have the first name of the sales
  rep and the PCBWay item numbers.
- Each commit has the e-mail address of the owner.

## The GitHub release

The release files are not in git: `.gitignore` excludes
`hardware/*/fab/`. Plan for the first release:

- Tag: `v0.1` on the commit of the public day.
- The board file of the order is from commit `d3a74d2`. The BOM of the
  order is from commit `167c742`. On 27 November 2026, `git diff 167c742
  HEAD` showed no change in `hardware/pcb/z80r.kicad_pcb`,
  `hardware/pcb/make_fab.py` and `hardware/schematic/`. Do the same
  check on the public day.
- Run `python make_fab.py` in `hardware/pcb`. The script writes the
  Gerber and drill files to `hardware/pcb/fab/gerber/`. Unzip
  `hardware/pcb/fab/order/z80r-gerber.zip` (11 November 2026). Compare
  each file with the same file in `hardware/pcb/fab/gerber/`. The
  release files must agree with the order.
- Give the SHA-256 of each file in the release notes.
- Write "Tested on N boards on DATE" or "Not tested on hardware" in the
  release title and in the notes.

Files:

| File | Source |
|---|---|
| `z80r-gerber.zip` (Gerber, drill, drill maps, job file, order remarks) | The files of `hardware/pcb/fab/gerber/` (`make_fab.py`) and `z80r-order-remarks.txt`, as in [pcb.md](pcb.md), "Order remarks for PCBWay". The zip of the order is `hardware/pcb/fab/order/z80r-gerber.zip`. |
| `z80r-bom.csv`, `z80r-cpl.csv` | `hardware/pcb/make_fab.py` |
| `z80r-order-remarks.txt` | [pcb.md](pcb.md), "Order remarks for PCBWay". A buyer needs the stack-up and via-fill text. |
| `z80r-panel-1x2.png` | `hardware/pcb/make_panel_drawing.py` |
| Schematic PDF | `kicad-cli sch export pdf hardware/schematic/z80r.kicad_sch` (new step) |
| Board renders, top and bottom | `kicad-cli pcb render` on `hardware/pcb/z80r.kicad_pcb` (new step, needs the KiCad 3D library) |
| `z80r_usb.uf2` | [firmware.md](firmware.md), "Build" |
| `top-85k.bit` | `mingw32-make bit-85k` in `gateware/top` |
| `safe-85k.img` | `mingw32-make safe` in `gateware/top` ([safe_bitstream.md](safe_bitstream.md)) |

The firmware contains pico-sdk (BSD-3-Clause) and TinyUSB (MIT) code.
The bitstreams contain the z80fpga core (GPL-3.0-or-later). Give these
licenses in the release notes.

## Comments on the commit log

Do not rewrite the history. The commit hashes are in the documents, and
the dates show that the project is from the contest period. GitHub does
not show git notes on the web pages
(<https://github.blog/news-insights/the-library/git-notes-display/>).
Thus put the comments in a file and in tags:

1. Write `docs/design_log.md`. Give one section for each milestone.
2. In each section, give the dates, the first and the last commit (as
   links), and what changed and why.
3. Add a section "Commits that need a comment" (see below).
4. Make an annotated tag at the last commit of each milestone. Push the
   tags in step 2.

Milestones (the 130 commits from `3be20ad`, 6 November 2026, to
`ef304c4`, 27 November 2026, in date order):

| Tag | Dates | Commits | Summary |
|---|---|---|---|
| `m01-plan` | 6 Nov | `3be20ad` to `93b1e02` | The plan and the licenses. |
| `m02-feasibility` | 6 to 7 Nov | `2420ef0` to `feca985` | Timing table, pinout check, placement study, first parts. |
| `m03-gateware-sim` | 7 to 8 Nov | `ddfe442` to `70be0d6` | Routing study, pin stage, debug unit, firmware, RAM loader in simulation, pin list. |
| `m04-ddr3l` | 8 Nov | `fc4fab3` to `d07a4a6` | DDR3L controller with LiteDRAM. History: the SRAM replaced the DDR3L. |
| `m05-schematic` | 8 Nov | `a76c883` to `00fc8a5` | The KiCad schematic from a Python model, with checks. |
| `m06-pcb-ddr3l` | 8 to 9 Nov | `1c680b4` to `f722479` | The first generated boards, HDI stack-ups, routing rounds. |
| `m07-sram-board` | 9 to 10 Nov | `b14f9a8` to `76c4bcd` | The 2 MB SRAM replaced the DDR3L. The first routed board with 0 DRC errors. |
| `m08-review-socket` | 10 Nov | `470d12d` to `f8e7793` | Work plan, Z80 control port, safe mode, reviews, the socket pin order fix, bus clock result. |
| `m09-bom-quote` | 10 Nov | `dcbe6aa` to `6c87be9` | SRAM part, BOM stock, silkscreen, 8-layer quote. |
| `m10-review4` | 11 Nov | `7797ab3` to `507653f` | Fourth review with a different model, the FLASH_CS_N fix, the second and third board rounds, the cart order for 5 boards. |
| `order1` | 12 Nov | `167c742` | The BOM of the order (parts with no stock replaced). The board files of the order are from `d3a74d2`. |
| `m11-first-load` | 12 Nov | `508bb36` to `80c270a` | Share&Sell notes and the first-load procedure. |
| `m12-pcbway-order` | 23 to 27 Nov | `e0e4a5f` to `ef304c4` | PCBWay order for 2 boards: panel, copper, quote. |

Commits that need a comment:

- `b14f9a8`: the 2 MB SRAM replaced the 256 MB DDR3L, because the
  router could not escape the DDR3L balls. The DDR3L work of the
  milestones `m04` and `m06` is history ([ddr3.md](ddr3.md)).
- `3be20ad` and `6f19726`: the plan had SDRAM, then DDR3L, then SRAM.
- `ad5a0bb`: the subject says "correct the DIP-40 socket pin order". The
  board had the pins in a mirror image. The pin swap, the placement and
  the routing changed. An independent review found the error.
- `7797ab3`: a review found that FLASH_CS_N was on the wrong ball, and
  the FPGA could not start from the flash.
- `1c680b4` and `694babc`: "DRC clean" in `1c680b4` is a board with no
  routes. `694babc` has all nets routed with DRC errors. `76c4bcd` is the
  first board with 0 DRC errors.
- `f04040d` and `d3a74d2`: large commits with short subjects. The board
  changed in each round.
- `7c92923`: the only commit with Claude Sonnet 5.5 (the Z80 control
  port).
- The 57 `Claude-Session:` lines: links to private sessions. Nobody can
  open the links.

### The statement about AI

Use the same text in `docs/design_log.md`, on the PCBWay project page
and in video 2. The README gives one line with a link to the statement.
Suggested text:

> The owner made the design with Claude models (Anthropic) in Claude
> Code. Each of the 130 commits up to `ef304c4` (27 November 2026) has
> a Co-Authored-By line. The lines name 120 Claude Opus 5.5, 9 Claude
> Fable 5.2 and 1 Claude Sonnet 5.5. The models wrote the plan and the
> Python scripts that make the schematic, the PCB and the fabrication
> files. The models also wrote the gateware, the firmware, the test
> benches and most documents.
>
> The owner wrote the project request and made the decisions. The
> owner approved each PCBWay order option and each message to PCBWay,
> and owns the result. Independent AI reviews found real errors before
> the order, for example the mirror-image socket pins.

Change the numbers on the public day.

## The log of the PCBWay messages

The source is [todo.md](todo.md), "Before the order of the boards". Make
`docs/pcbway_log.md` with one dated line for each event: quotes, cart
changes, the questions and answers, the review and the approval. Rules
for the public log:

- Write "the sales rep" in place of the name.
- Do not copy the words of the sales rep. Write the facts in your own
  words. PCBWay did not give permission for a copy.
- Do not publish the e-mail address of the sales rep, the quote file or
  screenshots of the account pages.
- The prices and the item numbers can stay, if the owner agrees. The
  prices help other persons who order an 8-layer HDI board.
- The messages of the owner can stay, in English and in Chinese, with
  the panel drawing. The messages show how a short, numbered,
  bilingual text worked with the factory.

The first events in [todo.md](todo.md) are from 12 November 2026. Add
the events of 7 to 11 November from the PCBWay account, if the log must
start with the first quote.

## The PCBWay project page

The fields of the PCBWay project form (from an edit page, 27 November
2026):

- Title (up to 150 characters), category (1 to 3), elevator pitch (up to
  140 characters), PCB type, cover image (ratio 7:5), more images.
- Gerber download: "Allowed" or "Not allowed".
- Files: Gerber, CAD files (up to 10), BOM, placement file, other files,
  code, schematic and layout, or links to a repository.
- License: a list with CC licenses, MIT, GPL, CERN-OHL-P-2.0, TAPR OHL
  and others. CERN-OHL-S-2.0 was not in the list. Check the list on the
  real form and select the nearest license. Put "Hardware:
  CERN-OHL-S-2.0, software: GPL-3.0-or-later" in the description.
- Detailed description. The form has no video field. Put the YouTube
  links in the description.

Contents of the description:

1. What the module is, and the problem: Zilog does not make the Z84C00
   now.
2. A block diagram and the main numbers: 52.4 x 25.34 mm, 8-layer HDI,
   LFE5U-85F, 2 MB SRAM, RP2354A, USB-C.
3. Only the full version (LFE5U-85F) has boards. The lite version
   (LFE5U-12F) has no board and no files.
4. The result of each step of the board test, with the date.
5. The statement about AI.
6. The trademark line.
7. Links: the repository, the release, the videos, the design log and
   the PCBWay log.
8. The cost of the 2-board order ([cost.md](cost.md)).

## Videos

Record the videos during the bring-up, also when a step fails. Upload
each video as Private. Set the video to Public in step 4.

| No. | Video | Length | Contents | When | Criterion |
|---|---|---|---|---|---|
| 1 | Overview: a Z80 replacement with an FPGA | 1 to 2 min | Renders, the problem, the block diagram, the main numbers, the status. Final version: the board in the RC2014. | Render version in step 0; final version in step 4 | Documentation, Design |
| 2 | The design process with AI help | 6 to 8 min | The docs, the KiCad schematic and board, the 8-layer stack, the commit log with the co-author lines, the reviews that found errors, `docs/pcbway_log.md` (not the account pages). | Step 0 | Design, Documentation |
| 3 | First boot of a new board | 8 to 10 min | Unboxing, rail resistance, 5 V with current limit, firmware load, IDCODE, bitstream, DONE, ROM boot. Also the failures. | Step 1 | Documentation, Design |
| 4 | The module in an RC2014 | 3 to 4 min | Boot, console on USB-C, a CP/M or BASIC program, bus clock steps, logic analyzer view. | After video 3 | Practical Impact, Popularity |
| 5 | Debug a CP/M program with GDB through USB-C | 3 to 5 min | Load a program with `tools/z80r_load.py`, breakpoint, registers, single step ([debugger.md](debugger.md)). | After Phase 4 step 10 | Design |

Video 5 can come after the submission. [debugger.md](debugger.md) says
"simulation only" today.

YouTube rules:

- "Private": only the owner and selected persons see the video.
  "Unlisted": each person with the link sees the video. An unlisted link
  is not secret (<https://support.google.com/youtube/answer/157177>).
- YouTube asks for a label only for realistic content that AI made or
  changed. A design that AI helped to make does not need the label.
  Read the rule again before the upload.
- Use no music, or music from the YouTube Audio Library. Stop a radio or
  a second screen in the room.
- Add captions. Correct the automatic captions for Z80, ECP5, RP2354A,
  openFPGALoader and CP/M.

Do not show:

- The PCBWay account pages, the cart, the item numbers and the prices on
  the account pages.
- The message threads with the name of the sales rep.
- E-mail windows, notifications, tokens, account settings.
- The parcel label and the home address.
- The Windows user name in a path, the browser profile and the
  bookmarks.
- A simulation result as a result of the board.

## Open decisions of the owner

- The pass line of the board test (see "The board test").
- The payment day and the shipping method.
- The license that the PCBWay form permits.
- Keep or remove the prices and the PCBWay item numbers in the public
  log.
- Send the questions to PCBWay.
- The user guide: before the public day, or later.
- In fallback case 2: keep the repository private (the default of this
  plan), or make the repository public with a "NOT TESTED" warning and
  no release files.
- The order of the contest entry and Share&Sell, after the answer to
  question 4.
