---
title: PCBWay correspondence
lede: The quotes, the cart states and the messages between the owner and PCBWay for the first order, from 6 November to 10 December 2026. Each Chinese text has an English translation.
desc: The z80replacement order at PCBWay, 6 November to 10 December 2026: quotes, cart states, messages, the checkout with US duty, and the Chinese factory terms and panel labels in English.
---

> **NOTE:** No board exists yet. PCBWay approved the order of 2 boards
> on 27 November 2026. On 10 December 2026 the owner had not paid for
> the order yet. The checkout gave $1,598.42 with shipping, US duty and
> fees. Nobody did a test of a board.

## How the owner works with PCBWay

PCBWay makes the PCB and assembles the boards. For the assembly, PCBWay
needs the Gerber and drill files, a BOM with manufacturer part numbers
and a component placement file (CPL)
([mechanical.md](/z80replacement/docs/mechanical/#assembly-at-pcbway)).
The script `hardware/pcb/make_fab.py` makes these files. The order is
turnkey: PCBWay buys all the parts. The owner, Aaron Wohl, uses four
parts of the PCBWay web site:

- **The quote form.** The "Advanced PCB" form gives an online price for
  the PCB and for the assembly. Each special request box of the form
  accepts a maximum of 600 characters. Thus the form gets short remarks,
  and a text file in the Gerber ZIP file has the full remarks
  ([pcb.md](/z80replacement/docs/pcb/#order-remarks-for-pcbway)).
- **The cart.** The cart holds one PCB item and one assembly item. The
  owner cannot change the quantity of an item in the cart.
- **The review.** PCBWay examines the files, the assembly and the parts
  that PCBWay buys. Then PCBWay gives the final price
  ([cost.md](/z80replacement/docs/cost/#how-to-get-exact-numbers)).
- **The Message Center.** The sales rep asks questions there, and the
  owner answers there.

PCBWay does not like to enable API keys for customers. Thus no script
can send the quote form or the order. The README gives the method for
the PCBWay web steps. With the `/chrome` command of Claude Code, Claude
does the PCBWay steps in the Chrome browser of the owner. The
distributor prices of 27 November on this page also come from pages in
Chrome.

The owner made the decisions and approved each order option and each
message to PCBWay. The page
[How AI made the design](/z80replacement/ai/) tells more.

The answers of 24 November were long, with a list of conditions in
items 1 and 3. On the same day the sales rep asked for a shorter panel
text. The long text was not clear to the factory. From 25 November,
each answer of the owner is a short list of numbered items. The owner
sends 2 messages each time, one in English and one in Chinese, with the
same items. The sales rep answered the 6 items of 25 November one by
one.

## The log

From 12 November on, the dates and times of the PCBWay events are
PCBWay dates, as the PCBWay account shows the dates. The dates before
12 November and the dates of the checks come from the documents and the
git log of the repository. This page does not copy the words of the
sales rep. This page gives no PCBWay item numbers. Each entry gives the
facts of a message in the words of this page. The numbered items of the
owner are the items of each message, in the short form of the
repository record.

### The first quotes (6 to 11 November 2026)

- **6 November.** The online quote forms gave the first prices, for a
  6-layer HDI board of 52.5 x 17.34 mm. The PCB was $488.77 for 5
  boards and $539.90 for 50 boards. The assembly work was $113.60 for 5
  boards and $597.93 for 50 boards. [cost.md](/z80replacement/docs/cost/)
  recorded these prices on 7 November.

- **8 November.** The script `make_fab.py` wrote the first BOM and the
  first placement file in the PCBWay format.
  [pcb.md](/z80replacement/docs/pcb/#pcbway-capabilities) records the
  values of the HDI page and of the capability page of PCBWay on this
  date.

- **10 November.** The "Advanced PCB" form gave the quote for the board
  of the order: 8 layers, HDI 1+1+4+1+1, 52.4 x 25.34 mm, 1.2 mm, ENIG.
  The PCB was $851.73 for 5 boards and $975.27 for 50 boards, with a
  build time of 11 to 12 days. The assembly work was $141.75 for 5
  boards and $724.72 for 50 boards. On the same day the README got the
  note about the API keys and the `/chrome` command.

- **11 November.** A stock check of each BOM line found parts with no
  stock or a long lead time. The BOM got replacement parts with the same
  footprints for U3, U4, X2 and the 10 nF capacitors
  ([bom_stock.md](/z80replacement/docs/bom_stock/)). The board files did
  not change.

### The cart of 5 boards (12 to 14 November 2026)

- **12 November.** The cart got the first order of 5 boards, with the
  files of the third board round: the first PCB item and the first
  assembly item. The files were `z80r-gerber.zip` (30 Gerber and
  drill files and the full remarks), `z80r-bom.csv` and `z80r-cpl.csv`.
  The PCB price did not change: $851.73. The assembly work was $142.51
  for 5 boards. The form had 45 unique parts, 152 SMD parts, 14 BGA and
  QFN parts, 2 through-hole parts and an X-ray test of 5 boards.

- **12 November.** The outer copper field of the form had "1 oz". The
  name of the field is "Finished copper". Thus the owner read "1 oz" as
  0.5 oz base copper plus the plating.

- **12 November.** The first two items had the BOM from before the stock
  check. The owner removed the two items. The cart got a new quote for
  5 boards with the new BOM: the new PCB item and the new assembly item.
  The two new items had the status "Subject to audit". From here on,
  "the PCB item" and "the assembly item" are these two new items.

- **13 November.** The cart gave $851.73 for the PCBs, $100.68 for the
  assembly work and $1,151.83 for the parts of 5 boards. The total was
  $2,104.24 without shipping. The parts price is $230.37 a board.
  The estimate of [cost.md](/z80replacement/docs/cost/) was about $113
  a board. The PCBWay site gave no price for each BOM line.

- **13 November.** The review stopped until the owner answered 3 items
  of the sales rep. The repository record gives the 3 items only through
  the answers of the owner. The items were about these subjects:
    1. a panel of 2x3 boards with rails on the edges,
    2. the acceptance of X-out boards in the panel,
    3. a change of the outer copper field from "1 oz" to "0.5 oz" by
       PCBWay.

- **14 November.** The owner answered the 3 items in the Message Center:
    1. Panel 2x3 with edge rails: OK. Routed slots and breakaway tabs,
       no V-cut (copper is 0.29 mm from the edge). No tab or rail on the
       edge x = 0 from y = 7 mm to y = 18 mm (J1). Send the panel
       drawing before production. Depanel the boards before delivery.
    2. X-out: a maximum of 1 X-out board in each panel, if 5 good boards
       come. No parts on an X-out board.
    3. The owner wants 0.5 oz base copper and about 1 oz after the
       plating. Which of the two does the field mean?

    The message also asked for the quoted BOM with the price of each
    line.

- **14 November, 01:24.** The cart did not let the owner change the
  quantity while the items were under review. Thus a message asked the
  sales rep to change both items to 2: 2 PCBs, 2 assemblies and the
  parts for 2 boards. The message asked for a new quote and for the
  panel that PCBWay recommends for 2 boards. The repository record gives
  no reason for the change from 5 boards to 2 boards.

### Two boards in a 1x2 panel (23 to 24 November 2026)

- **23 November, 09:58.** The sales rep answered. The answer recommended
  a 1x2 panel for the 2 boards. The answer also gave the meaning of the
  outer copper field: the value is the finished copper, with the
  plating. Thus "0.5 oz" in the field is 0.5 oz finished copper. The
  sales rep asked if the owner accepts 0.5 oz finished outer copper. The
  answer gave no price for each BOM line.

- **23 November.** A check of the board file and the documents found
  these facts for the copper question:
    - The outer layers have no copper fill. The supply copper on L1 and
      L8 is 11 short tracks on B.Cu, each about 1 mm long. The long
      supply tracks are on the inner layers.
    - At 18 µm, the 11 tracks add a maximum of about 4.5 milliohm. A
      calculation with IPC-2221 gives a temperature rise of less than
      2 C at the 0.4 A estimate, and about 13 C at 1 A.
    - The PCBWay value of 3.5/3.5 mil on the outer layers is for 18 µm
      copper. The outer layers have 855 tracks of 0.089 mm. Thus about
      35 µm finished copper did not agree with these tracks.

- **24 November, 04:34.** The owner answered in 3 Message Center
  messages:
    1. Panel 1x2: OK, with these conditions:
        - The 2 boards are long edge to long edge, in the same
          direction, with a routed slot of about 2 mm. The rails are
          only on the 2 outer long edges.
        - Routed slots and breakaway tabs, no V-cut.
        - Tabs of 2 mm only on the long edges, at x = 4, 14 and 51 mm.
          No tab from x = 18 mm to x = 49.5 mm.
        - No tab, rail or other panel material on the 2 short edges.
        - The mouse-bite holes stay outside the board edge, or the tabs
          have no holes.
        - PCBWay sends the panel drawing before production, and removes
          the tab remains flush with the edge before delivery.
        - PCBWay uses fiducials on the rails. PCBWay tells the owner if
          U1 and U5 need fiducials on the board (the board has none).
    2. X-out: none. The owner needs 2 good assembled boards. If a bare
       board fails the test, PCBWay makes a new panel before the
       assembly and gives the price first.
    3. Outer copper: 0.5 oz (18 µm) finished is OK, with these
       conditions:
        - PCBWay fills and caps all 1035 V1 laser vias with copper, with
          no dimple on the BGA pads. PCBWay gives the base copper.
        - The 0.089 mm track and space on the outer layers stays
          possible.
        - The inner layers and the thickness of 1.2 mm do not change.
        - PCBWay sends the stack-up with the finished thickness of each
          layer.

- **24 November, 17:54.** The sales rep asked for a shorter panel text.
  The long text was not clear to the factory.

- **24 November.** A check of the board file for the short text found
  these facts:
    - At each tab (x = 3 to 5, 13 to 15 and 50 to 52 mm, on both long
      edges), the nearest copper is the inner plane at 0.30 mm. No pad,
      track or via is nearer than 0.8 mm.
    - No courtyard is within 4 mm of a tab. Only J1 goes past an edge:
      the shell is about 0.07 mm past x = 0.
    - Two PCBWay pages give different minimum panel sizes for assembly:
      50 x 50 mm and 50 x 100 mm. Wider rails or a carrier are not a
      problem for the board.

### The short panel text (25 November 2026)

- **25 November, 03:32 and 03:33.** The owner sent 2 Message Center
  messages, one in English and one in Chinese, with the same 8 items.
  Each message had the [panel drawing](#the-labels-of-the-panel-drawing).
  The short text replaced the panel text of 24 November. The section
  [The full texts of the Chinese messages](#the-full-texts-of-the-chinese-messages)
  gives the 2 messages. The short text gave these changes and facts:
    - Solid tabs of 2 mm, with no mouse-bite holes. The earlier text
      gave no hole diameter, and a hole wider than 0.5 mm cuts into the
      board.
    - The tab centers are at x = 4, 14 and 51 mm.
    - A 2 mm routed slot is also between each board and its rail.
    - Rails of 5 mm or the PCBWay standard. With 5 mm rails, the panel
      is about 52.4 x 66.7 mm.
    - PCBWay separates the boards with a router or a cutter, not by
      hand.
    - Item 6 of the short text: no X-out.
    - The copper answer and the quote request for 2 boards do not
      change.

### The review failure and 6 questions (25 November 2026)

- **25 November, 19:49.** PCBWay started a new thread in the Message
  Center, about the PCB item. The message reported a review failure
  and asked for an update of the Gerber files. The
  message gave no reason and named no file. The Notifications page of
  the account was empty.

- **25 November, 19:57.** The sales rep wrote that the order files now
  included the panel drawing. The sales rep also wrote about the next
  steps. The factory gives its working files for approval, and then the
  production starts. The sales rep expected the full quote on
  26 November.

- **25 November, 21:55.** The cart showed these values:
    - The PCB item: status "Pass, Payment". Board type "Panel by
      Supplier", 1 panel of 1x2 (2 boards), 66.68 x 52.4 mm. The size
      agrees with 2 x 25.34 mm, 3 slots of 2 mm and 2 rails of 5 mm.
    - PCB price $672.49 (before: $851.73 for 5 boards). Finished copper
      0.5 oz, inner copper 0.5 oz. Build time 26 to 27 days (before: 11
      to 12 days), with an estimated finish on 22 December 2026.
    - The PCB change log set "X-out Allowance in Panel" to "Yes". This
      value did not agree with item 6 (no X-out).
    - The assembly item: status "Awaiting reply", with a note that the
      PCB item still had an open question. Quantity 2.
      Parts $1,151.83 (still the value for 5 boards), assembly work
      $41.68. The quoted BOM had no file.
    - Assembly fields: "Depanel the boards to delivery: No", "Board
      type: Single pieces", "Number of X-ray test: 5". The assembly
      remark still asked for an X-ray test of all 5 boards.

- **25 November, 22:04.** The owner sent 2 Message Center messages, in
  English (784 characters) and in Chinese (558 characters), with the
  same 6 items. The owner sent no file.
    1. Does PCBWay need a new Gerber file from the owner? If yes, which
       file and which problem? If PCBWay changed the Gerber, send a
       copy.
    2. PCB: set "X-out Allowance in Panel" to "No".
    3. Assembly: set "Depanel the boards to delivery" to "Yes". Use a
       router or a cutter, not the hands. Grind the tab remains flush.
    4. Assembly: make "Board type" agree with the 1x2 panel of the PCB.
    5. X-ray U1 and U5 on the 2 boards, not on 5.
    6. Quote the parts for 2 boards, with the price of each BOM line.

### The approval and the quoted BOM (27 November 2026)

- **27 November, 15:54.** The sales rep answered the 6 items one by one:
    1. The review failure message came only from a step that put a
       reference image into the order files. The owner does not have to
       send a new Gerber file.
    2. The panel has no X-out boards.
    3. For the depanel step, the sales rep wrote an internal note that
       asks for a special machine. The customer possibly cannot see
       the note.
    4. The production uses the 1x2 panel.
    5. PCBWay changed the X-ray test to 2 boards, with a new price.
    6. The message had a quote file in Excel format for the parts of 2
       boards.

- **27 November, 15:54.** Two more messages: PCBWay approved the PCB
  item and the assembly item.

- **27 November, 22:54.** The cart showed these values:
    - Both items: status "Pass, Payment". The total for 2 boards was
      $1,124.86 without shipping: PCB $672.49, assembly work $29.00 and
      parts $423.37.
    - The payment is by bank transfer or by Payoneer (credit card).
      PayPal is not available.
    - PCB: "X-out Allowance in Panel: Not Accept", and the change log
      also said "No". Finished copper 0.5 oz, inner copper 0.5 oz,
      minimum track and space 3/3 mil. The manufacturing remark still
      said "outer base copper 0.5 oz (not 1 oz)". Estimated finish on
      23 December 2026.
    - Assembly: "Number of X-ray test: 2". "Depanel the boards to
      delivery" was still "No", and "Board type" was still "Single
      pieces". The assembly remark still said "all 5 boards". Estimated
      finish on 2 January 2027.
    - The estimated dates move each day until the payment.

- **27 November.** A check of the quoted BOM, with a script and an
  export from Excel, found these facts:
    - The 51 lines agree with the [BOM of the order](/z80replacement/files/z80r-bom.csv)
      (designators, quantities and part numbers). The sum of the line
      totals is $423.37, thus $211.69 a board. On that day cost.md gave
      $113.39 a board. That total had the inductor L3 ($0.11) by
      mistake, because L3 is not on the board. From 29 November 2026,
      cost.md gives $113.28 a board.
    - The largest differences for each board are U1 at $128.82 (cost.md
      $69.63), U5 at $34.21 (cost.md $22.10) and U4 at $5.73 (cost.md
      $2.13).
    - For U5, PCBWay asked if a part made in 2020 or later is
      acceptable. The final price of U5 depends on the purchase date.
    - L4, U1, U2 and X1 have a delivery time of 7 to 10 workdays.
    - The distributor pages in Chrome gave these values on 27 November:
      U1 at Digi-Key $69.63 (150 in stock), U1 at Mouser $82.40 (104 in
      stock), U5 at Mouser $23.39 (548 in stock, a factory lead time of
      12 weeks, moisture sensitive).
    - Consigned parts save at most about $80 after the courier cost. For
      consigned parts the owner buys U1 and U5 and sends the two parts
      to PCBWay. PCBWay asks for 1 to 5 spares of expensive parts. The
      assembly time starts only when all parts are at PCBWay. Thus the
      order stays turnkey.

- **27 November, 23:30.** The owner sent 2 Message Center messages, in
  English (789 characters) and in Chinese (446 characters), with the
  same 6 items:
    1. Buy U1 at Digi-Key and U5 at Mouser.
    2. U5 from another source: date code 2020 or later only in the
       original sealed ISSI bag with a humidity card. No used or reballed
       parts. A label photo and the price come before the purchase. If
       necessary, bake the parts as J-STD-033 specifies.
    3. Finished outer copper 0.5 oz is correct. The remark "base 0.5 oz"
       is old. Confirm the copper fill of all 1035 V1 vias, flat on the
       pads. Send the stack-up.
    4. Are the fiducials on the rails sufficient for U1 and U5?
    5. X-ray on 2 boards. The remark "all 5" is old.
    6. Send the panel working file for approval before production.

### The copper question, the new parts quote and the reply (28 to 30 November 2026)

- **28 November, 11:46.** The sales rep answered the items of
  27 November:
    - PCBWay checks the prices of U1 and U5 again.
    - Item 3: the sales rep wrote that the online order had 1 oz
      finished copper, and asked if PCBWay must change the value to
      0.5 oz. The cart of 27 November showed 0.5 oz finished copper.
    - Item 4: the sales rep asks the factory about the fiducials.
    - Item 5: the sales rep wrote that the internal notes of PCBWay are
      correct, and that the cart possibly does not show the change.
    - Item 6: PCBWay sends the working files and the stack-up before the
      production.

- **29 November, 09:43.** The sales rep sent an updated quoted BOM for
  2 boards, with these reasons:
    - U1: PCBWay changed the price to a promotional price. The sales rep
      wrote that the Digi-Key prices in China are higher than the prices
      outside China, and that the quote includes tax and freight.
    - U5: Mouser China does not sell the part. PCBWay quotes local stock
      from local suppliers.

- **29 November.** A check of the updated quoted BOM, with a script,
  found these facts:
    - The 51 lines agree with the
      [BOM of the order](/z80replacement/files/z80r-bom.csv). On each
      line, the unit price × quantity × 2 is the line total. The line
      totals add up to $369.40, thus $184.70 a board.
    - U1 is $101.835 (on 27 November: $128.82). 2 × ($128.82 −
      $101.835) = $53.97, and this difference is all of the change of
      the parts total. U5 stays at $34.213, and U4 stays at $5.727.
    - With the distributor prices of 27 November, consigned parts U1 and
      U5 cost $86.06 less for 2 boards (U1 $64.41, U5 $21.65), before
      the courier cost and the spares.

- **30 November, 00:03.** The cart showed these values:
    - PCB $672.49, assembly work $29.00 and parts $369.40 (on
      27 November: $423.37). The total for 2 boards was $1,070.89
      without shipping.
    - The lead time of the assembly item: "PCB+Assembly+IC: 34-36 days".

- **30 November, 01:54.** The owner sent 2 Message Center messages, in
  English (786 characters) and in Chinese (483 characters), with the
  same 5 items. Item 1 answers the copper question. Items 2 to 5 are
  questions of 24 to 27 November with no full answer. Each of these
  items has a status note.
    1. Copper: change to 0.5 oz (18 µm) finished outer copper. The inner
       layers and the thickness of 1.2 mm do not change. Change the old
       remark "outer base copper 0.5 oz" to "outer finished copper
       0.5 oz". If the PCB price changes, tell the owner first.
    2. Confirm the copper fill of all 1035 V1 laser vias, plated flat,
       with no dimple on the BGA pads (no answer yet).
    3. U5 from local stock: only in the original sealed ISSI bag with a
       humidity card, date code 2020 or later, no used or reballed
       parts. A label photo comes first, and PCBWay buys the part only
       after the OK of the owner (no answer yet).
    4. Are the fiducials on the rails sufficient for U1 and U5? (The
       sales rep asks the factory.)
    5. Send the stack-up (base and finished copper of each layer) and
       the panel working file. No production before the OK of the owner.
       (The sales rep wrote that PCBWay sends them.)

- **30 November, 02:22.** The owner sent 2 more messages, in English
  (528 characters) and in Chinese (269 characters). The owner made this
  web site for the PCBWay "Build with AI" contest, but missed the
  deadline. The owner told the sales rep about this page, and PCBWay can
  comment on the page. The owner makes the PCB and assembly orders
  public when the boards work.

### The contest question and a new list of items (30 November to 3 December 2026)

- **30 November, 14:16.** The sales rep answered the note of 02:22. The
  answer was only about the contest. The sales rep asked if the owner
  meant the AI hardware contest of PCBWay and Tindie for 2026, and
  offered to ask the contest team. On 3 December the owner had not
  answered this question.

- **3 December, 18:05.** A check of the Message Center and the cart
  found these facts:
    - The sales rep had sent no other message. The Notifications page
      was empty.
    - The cart did not change. The 2 items had the status "Pass,
      Payment", and the total was $1,070.89 without shipping. The quoted
      BOM was the file of 29 November.
    - The PCB remark still said "outer base copper 0.5 oz (not 1 oz)".
      The assembly item still showed "Board type: Single pieces" and
      "Depanel the boards to delivery: No".

- **3 December, 18:41.** The owner sent 2 Message Center messages, in
  English (652 characters) and in Chinese (426 characters), with the
  same 5 items. Items 1 to 4 come before the payment. Item 5 comes
  before the production, because on 28 November the sales rep wrote
  that PCBWay sends these files before the production.
    1. The cart shows 0.5 oz finished outer copper, and this value is
       correct. Change the remark "outer base copper 0.5 oz" to "outer
       finished copper 0.5 oz". If the price changes, tell the owner
       before you continue.
    2. Confirm the copper fill of all 1035 V1 laser vias, flat, with no
       dimple on the BGA pads.
    3. U5 from local stock: only in a sealed ISSI bag with a humidity
       indicator card, date code 2020 or newer, not used or reballed.
       The label photo (date code, lot) and the price come first. PCBWay
       buys the part only after the approval of the owner.
    4. The board has no fiducials. Are the fiducials on the rails
       sufficient for U1 and U5?
    5. Send the stack-up (base and finished copper of each layer) and
       the panel working file. No production before the approval of the
       owner.

### The answer of 4 December and the 3 items of 5 December 2026

- **4 December, 17:59.** The sales rep answered the 5 items of
  3 December:
    1. PCBWay removed the old note "outer base copper 0.5 oz". PCBWay
       uses 0.5 oz finished outer copper. On 5 December 2026, the owner
       changed the copper text of [pcb.md](/z80replacement/docs/pcb/)
       and [cost.md](/z80replacement/docs/cost/) to 18 µm finished outer
       copper.
    2. PCBWay confirmed the copper fill of all 1035 V1 laser vias (flat,
       no dimple). The current quote already includes the fill.
    3. U5 comes from local stock and not from a full reel. Thus PCBWay
       does not seal U5 again in a bag. The answer said nothing about
       the date code, the label photo and the approval of the owner
       before the purchase.
    4. The fiducials on the rails are sufficient for U1 and U5 (the
       board has no fiducials).
    5. PCBWay makes the stack-up and the panel working files after the
       order is placed (read as: after the payment) and before the
       production.

- **4 December, 22:08.** The cart showed these values:
    - The prices did not change. Both items had the status "Pass,
      Payment". The total was $1,070.89 without shipping: PCB $672.49,
      assembly work $29.00 and parts $369.40. The quoted BOM was still
      the file of 29 November.
    - The PCB remark (Manufacturing) still said "outer base copper
      0.5 oz (not 1 oz)". The PCB fields were: finished copper "0.5 oz
      Cu (Inner Copper: 0.5 oz)", X-out "Not Accept", minimum track and
      space 3/3 mil, panel 1x2.
    - The assembly item still showed "Board type: Single pieces" and
      "Depanel the boards to delivery: No". The number of X-ray test was
      2.
    - Estimated finish: PCB 31 December 2026 (in the cart of
      27 November: 23 December 2026), assembly 2 January 2027.
    - The owner had not paid.

- **4 December.** The owner made these decisions:
    - U5 from the local stock of PCBWay, with no sealed bag, is
      acceptable with conditions. The parts are new ISSI parts, not used
      or reballed, with a date code of 2020 or newer. The parts are baked
      per J-STD-033 before the reflow. The label photo and the price come
      before the purchase.
    - PCBWay must confirm that no production starts before the owner
      approves the stack-up and the panel working file.
    - PCBWay must know that the cart remark still shows the old copper
      text.
    - U5 is moisture sensitive. The Digi-Key page of the part gives
      moisture sensitivity level 3 (168 hours), read in Chrome on
      4 December. Digi-Key had 0 in stock, with no backorders.

- **5 December, 01:08 and 01:09.** The owner sent 2 Message Center
  messages, in English (604 characters) and in Chinese (317 characters),
  with the same 3 items. The owner did not answer the contest question
  of 30 November.
    1. Copper: thanks. The cart PCB remark still shows "outer base
       copper 0.5 oz". Make sure that the factory uses 0.5 oz FINISHED
       outer copper.
    2. U5 from local stock (not a full reel, not sealed again) is
       acceptable, with these conditions: new original ISSI parts with
       a date code of 2020 or newer (not used, not pulled from boards,
       not reballed); U5 is moisture sensitive (MSL 3), thus bake per
       J-STD-033 before the reflow; the label photo (date code, lot) and
       the price come first, and no purchase before the approval of the
       owner.
    3. After the payment, send the stack-up (base and finished copper of
       each layer) and the panel working file. No production before the
       approval of the owner. Please confirm.

### The U5 photos, the stock check and the checkout (6 to 10 December 2026)

- **6 December, 20:08.** The sales rep answered 2 of the 3 items of
  5 December:
    1. PCBWay uses 0.5 oz finished outer copper. PCBWay cannot change
       the notes in the cart now.
    2. PCBWay asks the supplier again about the U5 conditions.

- **8 December, 03:25.** The owner sent 2 Message Center messages, in
  English (560 characters) and in Chinese (219 characters), with the
  same 3 items:
    1. Copper: OK, the cart remark cannot change. The factory must use
       0.5 oz finished outer copper, not the cart remark.
    2. U5: the owner waits for the answer of the supplier to the
       conditions of 5 December. Send the label photo (date code, lot)
       and the price. No purchase of U5 before the approval of the
       owner.
    3. Item 3 of 5 December has no answer yet. PCBWay must confirm:
       after the payment and before the production, PCBWay sends the
       stack-up and the panel working file for review. No production
       before the approval of the owner.

- **8 December, 14:16.** The sales rep answered the 3 items:
    1. PCBWay uses 0.5 oz finished outer copper.
    2. The supplier can send the U5 photos only after the order. The
       sales rep asked if this is acceptable.
    3. After the order and before the production, PCBWay sends the
       stack-up and the working files. The production does not start
       without the approval of the owner.

- **9 December.** A new stock check of each BOM line found stock for
  2 boards on each line ([BOM](/z80replacement/bom/)). U3 has little
  stock: LCSC 13 and Digi-Key 5, Mouser 0. The BOM permits a second
  type of U3, with 1,655 at LCSC.

- **10 December, 00:23.** The owner sent 2 Message Center messages, in
  English (493 characters) and in Chinese (227 characters), with the
  same 2 items:
    1. Thanks for the confirmation of the copper, the stack-up and the
       working file.
    2. U5: photos after the order are acceptable, with these
       conditions. Before the SMT assembly, PCBWay sends photos of the
       U5 label and of the top marking of the chip (date code, lot). No
       SMT assembly of the board, no part at all, before the approval of
       the owner. The conditions of 5 December stay: new original ISSI
       parts, date code 2020 or newer, not used, not pulled from boards,
       not reballed, and a bake per J-STD-033 (MSL 3) before the
       placement.

- **10 December.** The cart did not change: both items "Pass, Payment",
  $1,070.89 without shipping. The assembly item gave "PCB+Assembly+IC:
  34-36 days". The owner started the payment. The checkout page gave
  $1,598.42. The lines after the cart were: shipping $38.08, order
  discount −$30.00, bank handling fee $69.12, US duty and tax $441.42
  (prepaid, PCBWay "DTP" service) and DTP service fee $8.91. The US duty
  and tax is 41.2% of the cart. The owner did not pay, and asked for a
  search of companies in the USA that make and assemble boards of this
  type ([Pricing](/z80replacement/pricing/#the-checkout-of-10-december-2026)).

The [Pricing](/z80replacement/pricing/) page gives all costs of the
project. The [BOM](/z80replacement/bom/) page gives the BOM of the
order.

## Chinese text and English translation

The owner sent each message of 25 and 27 November in English and in
Chinese (Simplified Chinese). This section gives the Chinese factory
terms of the messages and the Chinese labels of the panel drawing. Each
Chinese text has an English translation.

### The factory terms

The owner wrote the Chinese messages with the terms of the factory,
not with the words of a machine translation. The section
[The translation check](#the-translation-check) tells why. Each term of
the table is in the Chinese message of 25 November (03:33) or in a
label of the panel drawing. The owner also keeps the terms in a list
for the Chinese messages.

| Chinese | Word for word | English term in the messages | Meaning, and the request of the owner |
|---|---|---|---|
| 打叉板 | board with a cross mark | X-out | A bad board in the panel, with a mark. The owner accepts no X-out board. |
| Mark点 | mark point | fiducial | A reference mark for the placement machine. The drawing shows the fiducials on the rails. |
| 工艺边 | process edge | rail | A strip of panel material along an outer long edge of the panel. |
| 连接位 | connection position | tab | A small bridge that holds a board in the panel. The owner asks for solid tabs of 2 mm. |
| 邮票孔 | stamp hole | mouse-bite hole | A row of small holes in a tab. The owner asks for tabs with no holes. |
| 拼板 | joined boards | panel | The boards on one sheet, for the production. The order has one 1x2 panel. |
| 铣槽 | milled slot | routed slot | A slot that a router cuts between a board and the panel material. |
| 不可V割 | V-cut not permitted | no V-cut | The owner asks for routed slots, because copper is 0.29 mm from the board edge. |
| 不接受打叉板 | X-out boards not accepted | no X-out | The panel must have no bad board. |
| 光板 | bare board | bare board | A board with no parts. |
| 贴片 | stick on chips | SMT assembly | The placement and the soldering of the surface-mount parts. |
| 分板 | separate the boards | depanel | Take the boards out of the panel. The owner asks for a router or a cutter. |

### The labels of the panel drawing

The drawing shows the 1x2 panel from the top. The script
`hardware/pcb/make_panel_drawing.py` makes the drawing, and the same
drawing went with the messages of 25 November. Each label has an
English line and a Chinese line.

[![Panel drawing: 2 boards of 52.4 x 25.34 mm, long edge to long edge, a rail on each outer long edge, 2 mm routed slots and solid tabs at x = 4, 14 and 51 mm. The labels are in English and Chinese.](/z80replacement/files/z80r-panel-1x2.png)](/z80replacement/files/z80r-panel-1x2.png)

The table gives each Chinese label of the drawing, the English label
next to it, and an English translation of the Chinese text. The rail
label mixes the two languages: "RAIL 工艺边 5 mm (or your standard
或按贵司标准)". In the rail label, 工艺边 is "rail", and 或按贵司标准 is
"or as the standard of your company". In the rail row of the table,
"..." shows the place of the text in the other language.

| Place on the drawing | English label | Chinese label | Translation of the Chinese label |
|---|---|---|---|
| Title | Z80R panel 1x2 (2 boards), top view, mm | Z80R 1x2拼板（2块板），顶视图，单位 mm | Z80R 1x2 panel (2 boards), top view, unit mm |
| Each rail | RAIL ... 5 mm (or your standard) | 工艺边 ... 或按贵司标准 | rail ... or as the standard of your company |
| Fiducials | Fiducials on rails | 工艺边上加Mark点 | add fiducials (Mark points) on the rails |
| Each board | BOARD 1, BOARD 2 | 板1, 板2 | board 1, board 2 |
| Each board | same direction | 方向一致 | the direction is the same |
| Tabs | Solid tab 2 mm, no holes | 实心连接位 2 mm，不打邮票孔 | solid tab 2 mm, make no mouse-bite holes |
| Tabs | centres x = 4, 14, 51 mm | 中心 x = 4、14、51 mm | centers x = 4, 14, 51 mm |
| Slots | 2 mm routed slot, no V-cut | 铣槽 2 mm，不可V割 | milled slot 2 mm, a V-cut is not permitted |
| Edge x = 0 | x = 0, USB-C end | USB-C端 | USB-C end |
| Edge x = 0 | no panel material | 不加工艺边/连接位 | add no rail and no tab |
| Long edges, x = 18 to 49.5 mm | NO TAB, x = 18 to 49.5 mm | 此区域不加连接位 | add no tab in this area |
| Edge x = 52.4 | Short edge x = 52.4: no rail, no tab | 短边不加工艺边、不加连接位 | on the short edge, add no rail and no tab |
| Panel height | about 66.7 mm (5 mm rails) | 约 66.7 mm | about 66.7 mm |
| x scale | x (mm), same for both boards | 两块板相同 | the same for the two boards |

## The translation check

On 24 November, Google Translate made the first Chinese text from the
English text. The check of this Chinese text found two errors:

- The English item "No X-out" became a Chinese text with the meaning
  "no need to mark bad boards". The English item means that the panel
  has no bad board. The Chinese text only said that a bad board needs
  no mark.
- The Chinese text had no item about the fiducials.

The correction: the Chinese message uses the factory terms of the table
above. These are 打叉板 for X-out, Mark点 for fiducial, 工艺边 for rail,
连接位 for tab and 邮票孔 for mouse-bite hole. Then a Google translation
of the Chinese message into English gave all 8 items correctly.

The same check of the Chinese messages of 25 November (22:04) and
27 November (23:30) gave all 6 items correctly in English.

On 29 November 2026, the check was done again on the 3 texts of the
section [The full texts of the Chinese messages](#the-full-texts-of-the-chinese-messages).
A hash showed that each text in Google Translate was the same as the
text on this page. Google Translate gave each item of the
3 texts with the correct meaning.

On 30 November 2026, the owner did the same check on the 2 new Chinese
texts before each send. A hash showed that each posted text was the
checked text. Before the check of 01:54, two reviews changed these
words of the Chinese text:

- 同意改为 ("agree to change to") in place of 可以 ("it is possible").
- 日期代码（D/C） (date code) in place of 生产日期 (production date).
- 激光盲孔 (blind laser via) for the V1 vias.
- "状态：" ("status:") before each status note.

Before the check of 02:22,
惯例 (convention) replaced 做法 (way of work). Google had read 做法 as
"in the style of a formal news report".

On 3 December 2026, the owner did the same check on the new Chinese
text before the owner sent the text. A hash showed that the posted text
was the checked text. Before the check, two AI reviews translated an
earlier version of the Chinese text into English with no view of the
English text. The first Google check showed one wrong item: Google read 请先告诉我
("please tell me first") as "please let me know", with no "first". The
sent text has 请在继续之前先告诉我 ("before you continue, please first
tell me").

On 4 December 2026, the owner did the same check on the Chinese text
of 5 December. Two AI reviews translated the first Chinese draft into
English with no view of the English text. A third AI compared the
results with the English text. The reviews found one real mismatch and
two weak words, and the text changed. After the change, Google
Translate gave all 3 items with the correct meaning.

Before each send, a hash of the text in the reply box was the same as
the checked text. The hash of the text that came back from the Message
Center history was the same too.

On 8 December 2026, the hash of the Chinese text on the PCBWay server
was the same as the hash of the approved draft. The Chrome browser of
the Mac translated the page, thus the history showed an English text.
The server had the Chinese text.

On 9 December 2026, the owner did the same checks on the Chinese text
of 10 December. Two AI reviews translated the first draft into English
with no view of the English text. A third AI compared the draft with
the English text. The reviews found 2 problems:

- "Do not assemble U5" let the factory assemble the other parts first
  and put the U5 BGA on the board later by rework. The sent text has
  整板不可开始贴片（任何元件都不可先贴） ("the SMT assembly of the
  whole board must not start, no part may go on first").
- 请按J-STD-033烘烤 ("please bake per J-STD-033") made the bake look
  optional. The sent text has 须按J-STD-033烘烤 ("must bake per
  J-STD-033").

After the change, Google Translate gave both items with the correct
meaning, and a third blind AI translation agreed.

The checks gave these rules for the Chinese text:

| Chinese text | Translation | Rule |
|---|---|---|
| 无需X-out（即无需标记不良板） | no X-out needed (that is, no need to mark bad boards) | The first machine translation of "No X-out". The meaning is wrong. Use 不接受打叉板 (X-out boards not accepted). |
| 不可 | must not | Use 不可 for a prohibition, for example 不可V割 (no V-cut). |
| 不加, 无需 | do not add, no need | Google read these words as "not required". Do not use them for a prohibition. |
| 总共2块单板（1个1x2拼板） | 2 single boards in total (one 1x2 panel) | Use this text for the quantity. |
| 2块板 | 2 boards | Google read this text as "2 panels". Do not use it for the quantity. |
| 非整盘，不重新密封 | not a full reel, do not seal again | The reading can be an instruction ("do not seal again"). Use 非整盘、未重新密封 (not a full reel, not sealed again) for the statement of a fact. |
| 旧料 | old material | The reading can be "old date code". Use 二手料 (used parts) for parts that were used. |
| 我确认后再采购 | buy after my confirmation | Google read this text as "I will provide confirmation before the purchase is made". This is not a clear stop. Use 我确认前不可采购 (no purchase before my confirmation). |

Before each Chinese message went out, the owner put the Chinese text
through Google Translate back into English. The owner sent the message
only when each item came back with the correct meaning.

## The full texts of the Chinese messages

From 29 November to 10 December 2026, the texts of this section came
from the PCBWay Message Center. The section gives only the messages of the owner.
The owner sent each Chinese message right after an English message with
the same items.

Each text is the same as in the Message Center, with one exception:
"[...]" replaces the name of the sales rep. The messages have no PCBWay
item number. The English translation of each Chinese text is word for
word where possible.

| PCBWay date | Messages | Items | Length |
|---|---|---|---|
| 25 November 2026, 03:32 and 03:33 | English and Chinese, each with the panel drawing | 8: the short panel text | 775 and 434 characters |
| 25 November 2026, 22:04 | English and Chinese | 6: Gerber question, X-out, depanel, board type, X-ray test, parts quote | 784 and 558 characters |
| 27 November 2026, 23:30 | English and Chinese | 6: purchase of U1 and U5, U5 conditions, copper, fiducials, X-ray test, panel working file | 789 and 446 characters |
| 30 November 2026, 01:54 | English and Chinese | 5: copper, V1 via fill, U5 conditions, fiducials, stack-up and panel working file | 786 and 483 characters |
| 30 November 2026, 02:22 | English and Chinese | The web site, the "Build with AI" contest, this page, the orders made public later | 528 and 269 characters |
| 3 December 2026, 18:41 | English and Chinese | 5: copper remark, V1 via fill, U5 conditions, fiducials, stack-up and panel working file | 652 and 426 characters |
| 5 December 2026, 01:09 | English and Chinese | 3: copper remark, U5 from local stock (conditions, MSL 3 bake, photo and price), stack-up and panel working file | 604 and 317 characters |
| 8 December 2026, 03:25 | English and Chinese | 3: copper remark, U5 photo and price, stack-up and panel working file before the production | 560 and 219 characters |
| 10 December 2026, 00:23 | English and Chinese | 2: thanks for the confirmations, U5 photos after the order with no SMT assembly before the approval | 493 and 227 characters |

### The Chinese message of 25 November 2026, 03:33

The message had the [panel drawing](#the-labels-of-the-panel-drawing).

```text
[...] 您好，
以下中文与上一条英文内容相同。
拼板要求，见附图。本要求取代我之前的拼板内容。铜厚的答复不变。仍请按总共2块单板（1个1x2拼板）提供新报价和BOM每行的价格。
1. 1x2拼板。2块板长边并排，USB-C端在同一侧。
2. 板与板之间、板与工艺边之间铣2 mm槽。不可V割。
3. 只在两条外侧长边加工艺边，宽5 mm或按贵司标准，工艺边上加Mark点。短边不可加工艺边或连接位。
4. 实心连接位，宽2 mm，不打邮票孔。连接位中心在 x = 4、14、51 mm（x = 0 为USB-C端）。x = 18 至 49.5 mm 之间不可加连接位。
5. 板内没有Mark点。如果U1/U5（BGA）需要板内Mark点，请在生产前告诉我。
6. 不接受打叉板（X-out）。如有光板测试不良，请在贴片前重新做一块拼板，并先告诉我价格。
7. 生产前请把拼板图发给我确认。
8. 用铣刀或分板机分板，不要用手掰。连接位残留磨平，与板边齐平。
谢谢！
```

The English translation of the Chinese text:

> [...], hello.
> The Chinese text below has the same content as the last English
> message.
> Panel requirements: see the attached drawing. These requirements
> replace my earlier panel text. The answer about the copper thickness
> does not change. Please still give a new quote and the price of each
> BOM line for a total of 2 single boards (1 panel of 1x2).
>
> 1. A 1x2 panel. The 2 boards are side by side on the long edges. The
>    USB-C ends are on the same side.
> 2. Mill a 2 mm slot between the 2 boards and between each board and
>    the rail. Do not make a V-cut.
> 3. Add a rail only on the 2 outer long edges, 5 mm wide or as the
>    standard of your company. Add fiducials (Mark points) on the rails.
>    Do not add a rail or a tab on a short edge.
> 4. Solid tabs, 2 mm wide. Make no mouse-bite holes. The tab centers
>    are at x = 4, 14 and 51 mm (x = 0 is the USB-C end). Do not add a
>    tab between x = 18 and 49.5 mm.
> 5. The board has no fiducials (Mark points) in the board. If U1/U5
>    (BGA) need fiducials in the board, please tell me before the
>    production.
> 6. X-out boards are not accepted (X-out). If a bare board fails the
>    test, please make a new panel before the SMT assembly. Tell me the
>    price first.
> 7. Before the production, please send me the panel drawing for
>    confirmation.
> 8. Depanel with a milling cutter or a depaneling machine. Do not break
>    the boards with the hands. Grind the tab remains flat, flush with
>    the board edge.
>
> Thank you!

The English message of 03:32, for comparison. This message also had
the panel drawing.

```text
Hi [...],
Panel requirement (drawing attached) replaces my earlier panel text. Copper answer and quote request: no change.
1. 1x2 panel, boards side by side on long sides, USB-C ends on one side.
2. 2 mm routed slots between boards and rails. No V-cut.
3. Rails 5 mm (or your standard) with fiducials, only on the 2 outer long sides. No rail or tab on short edges.
4. Solid 2 mm tabs, no mouse-bite holes. Tab centres x = 4, 14, 51 mm (x = 0 at USB-C end). No tab at x = 18 to 49.5 mm.
5. Board has no fiducials. If U1/U5 (BGA) need some, tell me first.
6. No X-out. If a bare board fails, make a new panel before assembly. Price first.
7. Send me the panel drawing before production.
8. Depanel by router or cutter, not by hand. Grind tab remains flush with the edge.
Thanks.
```

### The Chinese message of 25 November 2026, 22:04

```text
[...] 您好，
以下中文与上一条英文内容相同。购物车页面上有6点需要处理：
1. 消息"Review failure. Need to update the Gerber files."没有写原因，但光板订单的状态现在是"Pass, Payment"。我是否需要重新提供Gerber文件？如需要，请说明是哪个文件、哪里有问题。如果贵司已修改了Gerber文件，请把修改后的文件发给我一份。
2. 光板订单："X-out Allowance in Panel"现在是"Accept"。请改为"No"，即不接受打叉板。
3. PCBA订单："Depanel the boards to delivery"现在是"No"。请改为"Yes"：用铣刀或分板机分板，不要用手掰，连接位残留磨平，与板边齐平。
4. PCBA订单的"Board type"是"Single pieces"，但光板是1个1x2拼板。请把两个订单改为一致。
5. "Number of X-ray test"是5，我的备注写"all 5 boards"。总共2块单板（1个1x2拼板）：请对2块单板的U1和U5都做X-ray（X光）检测。
6. 元件费$1151.83是5块单板的价格。请按总共2块单板重新报价元件费，并给出BOM每行的价格。
谢谢！
```

The English translation of the Chinese text:

> [...], hello.
> The Chinese text below has the same content as the last English
> message. On the cart page, 6 points need action:
>
> 1. The message "Review failure. Need to update the Gerber files." gives
>    no reason. But the status of the bare board order is now "Pass,
>    Payment". Must I send the Gerber files again? If yes, please tell me
>    which file and where the problem is. If your company changed the
>    Gerber files, please send me a copy of the changed files.
> 2. Bare board order: "X-out Allowance in Panel" is now "Accept".
>    Please change the value to "No", thus X-out boards are not
>    accepted.
> 3. PCBA order: "Depanel the boards to delivery" is now "No". Please
>    change the value to "Yes". Depanel with a milling cutter or a
>    depaneling machine. Do not break the boards with the hands. Grind
>    the tab remains flat, flush with the board edge.
> 4. The "Board type" of the PCBA order is "Single pieces". But the bare
>    board is 1 panel of 1x2. Please change the 2 orders so that they
>    agree.
> 5. "Number of X-ray test" is 5, and my remark says "all 5 boards". A
>    total of 2 single boards (1 panel of 1x2): please do the X-ray test
>    of U1 and U5 on both single boards.
> 6. The parts cost of $1151.83 is the price of 5 single boards. Please
>    quote the parts cost again for a total of 2 single boards. Give the
>    price of each BOM line.
>
> Thank you!

The English message of 22:04, for comparison:

```text
Hi [...],
6 points from the cart:
1. "Review failure. Need to update the Gerber files." gives no reason, but PCB status is now "Pass, Payment". Do you need a new Gerber from me? If yes, which file and what problem? If you changed the Gerber, send me a copy.
2. PCB: "X-out Allowance in Panel" is "Accept". Please set "No" (no X-out).
3. Assembly: "Depanel the boards to delivery" is "No". Please set "Yes": router or cutter, not by hand, tab remains flush.
4. Assembly "Board type" is "Single pieces", but PCB is 1 panel (1x2). Please make both agree.
5. "Number of X-ray test" is 5; my remark says "all 5 boards". Total 2 boards (1 panel of 1x2): X-ray U1 and U5 on both.
6. Parts cost $1151.83 is the 5-board price. Please quote parts for 2 boards, with a price per BOM line.
Thanks.
```

### The Chinese message of 27 November 2026, 23:30

```text
[...] 您好，以下中文与上一条英文内容相同。付款前有6点：
1. 授权代理商有现货，价格更低：U1在Digi-Key $69.63，现货150个（贵司报价$128.82）。U5在Mouser $23.39，现货548个（贵司报价$34.21）。能否从这两家采购？
2. 如果U5从其他渠道采购：2020年以后的生产日期可以接受，但必须是ISSI原厂密封防潮袋，带湿度指示卡。不可使用旧料、拆机料或重新植球的料。采购前请先发标签照片（生产日期、批号）和价格给我确认。如有需要，按J-STD-033烘烤。
3. 铜厚：外层成品铜厚0.5 oz是正确的。我备注里的"base 0.5 oz"是旧的。请确认全部1035个V1激光孔电镀填平，焊盘上无凹陷。请发叠层结构给我：底铜和成品铜厚、每层厚度、总厚1.2 mm。
4. 板上没有Mark点。工艺边上的Mark点对U1和U5够用吗？
5. X-ray：只做2块单板（备注里的"all 5"是旧的）。
6. 生产前请把拼板工作稿发给我确认。
谢谢！
```

The English translation of the Chinese text:

> [...], hello. The Chinese text below has the same content as the last
> English message. Before the payment, there are 6 points:
>
> 1. Authorized distributors have stock, at a lower price. U1 at
>    Digi-Key $69.63, 150 in stock (quote of your company $128.82). U5
>    at Mouser $23.39, 548 in stock (quote of your company $34.21). Can
>    you buy from these 2 companies?
> 2. If U5 comes from a different source: a production date of 2020 or
>    later is acceptable. But the parts must be in the original sealed
>    moisture barrier bag of ISSI, with a humidity indicator card. Do
>    not use old parts, parts removed from boards, or reballed parts.
>    Before the purchase, please first send me a photo of the label
>    (production date, lot number) and the price for confirmation. If
>    necessary, bake the parts as J-STD-033 specifies.
> 3. Copper thickness: the finished copper thickness of 0.5 oz on the
>    outer layers is correct. The "base 0.5 oz" in my remark is old.
>    Please confirm that all 1035 V1 laser vias are plated and filled
>    flat, with no dent on the pads. Please send me the stack-up: base
>    and finished copper thickness, the thickness of each layer, total
>    thickness 1.2 mm.
> 4. The board has no fiducials (Mark points). Are the fiducials on the
>    rails enough for U1 and U5?
> 5. X-ray: only 2 single boards (the "all 5" in the remark is old).
> 6. Before the production, please send me the panel working file for
>    confirmation.
>
> Thank you!

The English message of 23:30, for comparison:

```text
Hi [...], thanks! 6 points before payment:
1. Lower prices with stock: U1 Digi-Key $69.63, 150 pcs (quote $128.82). U5 Mouser $23.39, 548 pcs (quote $34.21). Can you buy them there?
2. U5 from another source: 2020+ date code OK only in the original sealed ISSI bag with humidity card. No used or reballed parts. First send a label photo (date code, lot) and the price. Bake per J-STD-033 if needed.
3. Copper: 0.5 oz finished is correct. "Base 0.5 oz" in my remark is old. Confirm: all 1035 V1 laser vias copper filled, flat on pads. Send the stack-up: base and finished copper, each layer, total 1.2 mm.
4. No fiducials on the board: are rail fiducials enough for U1 and U5?
5. X-ray 2 boards; "all 5" in the remark is old.
6. Send the panel working file for my approval before production.
```

### The Chinese message of 30 November 2026, 01:54

Item 1 answers the copper question of the sales rep. Items 2 to 5 are
questions of 24 to 27 November with no full answer.

```text
[...] 您好，谢谢！以下中文与英文内容相同。
1. 铜厚：同意改为外层成品铜厚0.5 oz（18 um）。内层铜厚不变，板厚1.2 mm不变。请把我旧备注"outer base copper 0.5 oz"（外层基铜0.5 oz）改为"outer finished copper 0.5 oz"（外层成品铜厚0.5 oz）。如PCB价格有变化，请先告诉我。
以下是仍在等待答复的之前问题（11月24日至27日）：
2. 请确认：全部1035个V1激光盲孔均电镀填铜填平，BGA焊盘表面无凹陷。（状态：尚未答复）
3. U5如使用本地库存：只接受ISSI原厂密封防潮袋，带湿度指示卡，日期代码（D/C）2020年及以后。不可使用旧料、拆机料或重新植球的料。采购前请先把标签照片（日期代码、批号）发给我，我确认后再采购。（状态：尚未答复）
4. 单板上没有Mark点。工艺边上的Mark点是否足够用于U1和U5的贴片定位？（状态：您正在向工厂确认）
5. 请把叠层结构（每层的基铜和成品铜厚）和拼板工程文件（拼板图）发给我。我确认前不可开始生产。（状态：您已答应发送）
```

The English translation of the Chinese text:

> [...], hello, thank you! The Chinese text below has the same content
> as the English text.
>
> 1\. Copper thickness: agreed, change to an outer-layer finished copper
> thickness of 0.5 oz (18 um). The copper thickness of the inner layers
> does not change. The board thickness of 1.2 mm does not change. Please
> change my old remark "outer base copper 0.5 oz" (outer-layer base
> copper 0.5 oz) to "outer finished copper 0.5 oz" (outer-layer finished
> copper thickness 0.5 oz). If the PCB price changes, please tell me
> first.
>
> Below are the earlier questions that still wait for an answer
> (24 to 27 November):
>
> 2\. Please confirm: all 1035 V1 blind laser vias are plated and filled
> flat with copper. The surface of the BGA pads has no dent. (Status: no
> answer yet)
>
> 3\. If U5 comes from local stock: only the original sealed moisture
> barrier bag of ISSI is accepted, with a humidity indicator card, date
> code (D/C) 2020 and later. Do not use old parts, parts removed from
> machines, or reballed parts. Before the purchase, please first send me
> the photo of the label (date code, lot number). Buy after my
> confirmation. (Status: no answer yet)
>
> 4\. The single board has no fiducials (Mark points). Are the fiducials
> on the rails enough for the placement of U1 and U5? (Status: you are
> asking the factory)
>
> 5\. Please send me the stack-up (the base copper and the finished
> copper thickness of each layer) and the panel engineering file (panel
> drawing). Production must not start before my confirmation. (Status:
> you promised to send them)

The English message of 01:54, for comparison:

```text
Hi [...], thanks!
1. Copper: yes, change to 0.5 oz (18 um) FINISHED outer copper. Inner layers, 1.2 mm: no change. Change my old remark "outer base copper 0.5 oz" to "outer finished copper 0.5 oz". If the PCB price changes, tell me first.
Still waiting on (asked 24-27 Nov):
2. Confirm: all 1035 V1 laser vias copper filled, plated flat, no dimple on BGA pads. (No answer yet.)
3. U5 from local stock: only original sealed ISSI bag with humidity card, date code 2020+, no used or reballed parts. Send a label photo (date code, lot); buy after my OK. (No answer yet.)
4. No fiducials on the board: are rail fiducials enough for U1 and U5? (You asked the factory.)
5. Send the stack-up (base + finished copper per layer) and panel working file. No production before my OK. (You will send.)
```

### The Chinese message of 30 November 2026, 02:22

```text
[...] 您好，
我为这个项目做了一个网站（https://www.awohl.com/z80replacement/），原本打算投稿参加贵司的"Build with AI"活动。不过，我好像错过了截止日期。贵司的规则要求提供项目的基本信息。作为其中的一部分，我在 https://www.awohl.com/z80replacement/pcbway/ 介绍了与PCBWay合作的情况。按照正规新闻报道的惯例，我把这些内容告诉您，如果您愿意，欢迎发表意见。在确认我正在制作的电路板能正常工作之后，我计划尽快公开PCB制板订单和贴片订单。
```

The English translation of the Chinese text:

> [...], hello.
> I made a web site for this project
> (https://www.awohl.com/z80replacement/). I first planned to send it to
> the "Build with AI" event of your company. But I possibly missed the
> deadline. The rules of your company ask for the basic information of
> the project. As a part of that, I described the work with PCBWay
> (https://www.awohl.com/z80replacement/pcbway/). As is the convention
> of proper news reports, I tell you about this content. If you want,
> you are welcome to give your opinion. First I confirm that the circuit
> boards that I make operate correctly. Then I plan to make the PCB
> fabrication order and the SMT assembly order public as soon as
> possible.

The English message of 02:22, for comparison:

```text
Hi [...],
I created a website about this project (https://www.awohl.com/z80replacement/) that I intended to submit to your build with AI content.  However, I seem to have missed the deadline.  Your rules ask for general project information.  As part of that, I have info on working with PCBWAY at https://www.awohl.com/z80replacement/pcbway/.  I'm sharing this as proper journalism, so you can comment if you wish.  I do plan to make the PCB build and assembly orders public as soon as I verify that the boards I'm building work.
```

### The Chinese message of 3 December 2026, 18:41

Items 1 to 4 come before the payment. Item 5 comes before the
production.

```text
[...] 您好，谢谢！以下中文与英文内容相同。
付款前请答复以下问题：
1. 铜厚：购物车显示的外层成品铜厚0.5 oz（18 um）是正确的。请把我旧备注"outer base copper 0.5 oz"（外层基铜0.5 oz）改为"outer finished copper 0.5 oz"（外层成品铜厚0.5 oz）。如PCB价格有变化，请在继续之前先告诉我。
2. 请确认：全部1035个V1激光盲孔均电镀填铜填平，BGA焊盘表面无凹陷。
3. U5如使用本地库存：只接受ISSI原厂密封防潮袋，带湿度指示卡，日期代码（D/C）2020年及以后。不可使用旧料、拆机料或重新植球的料。采购前请先把标签照片（日期代码、批号）和价格发给我，我确认后再采购。
4. 单板上没有Mark点。工艺边上的Mark点是否足够用于U1和U5的贴片定位？
生产前：
5. 请把叠层结构（每层的基铜和成品铜厚）和拼板工程文件（拼板图）发给我。我确认前不可开始生产。
```

The English translation of the Chinese text:

> [...], hello, thank you! The Chinese text below has the same content
> as the English text.
>
> Before the payment, please answer the questions below:
>
> 1\. Copper thickness: the outer-layer finished copper thickness of
> 0.5 oz (18 um) that the shopping cart shows is correct. Please change
> my old remark "outer base copper 0.5 oz" (outer-layer base copper
> 0.5 oz) to "outer finished copper 0.5 oz" (outer-layer finished copper
> thickness 0.5 oz). If the PCB price changes, before you continue,
> please first tell me.
>
> 2\. Please confirm: all 1035 V1 blind laser vias are plated and filled
> flat with copper. The surface of the BGA pads has no dent.
>
> 3\. If U5 comes from local stock: only the original sealed moisture
> barrier bag of ISSI is accepted, with a humidity indicator card, date
> code (D/C) 2020 and later. Do not use old parts, parts removed from
> machines, or reballed parts. Before the purchase, please first send me
> the photo of the label (date code, lot number) and the price. Buy
> after my confirmation.
>
> 4\. The single board has no fiducials (Mark points). Are the fiducials
> on the rails enough for the placement of U1 and U5?
>
> Before the production:
>
> 5\. Please send me the stack-up (the base copper and the finished
> copper thickness of each layer) and the panel engineering file (panel
> drawing). Production must not start before my confirmation.

The English message of 18:41, for comparison:

```text
Hi [...], thanks!
Please answer before payment:
1. Cart outer copper 0.5 oz FINISHED is correct. Change my remark "outer base copper 0.5 oz" to "outer finished copper 0.5 oz". Price change: tell me first.
2. Confirm: all 1035 V1 laser vias copper filled, flat, no dimple on BGA pads.
3. U5 local stock: only sealed ISSI bag, humidity indicator card, date code 2020 or newer, not used or reballed. Label photo (date code, lot) and price first; buy after I approve.
4. No board fiducials: are rail fiducials enough for U1 and U5?
Before production:
5. Send stack-up (base, finished copper per layer) and panel working file. No production before I confirm.
```

### The Chinese message of 5 December 2026, 01:09

```text
[...] 您好，谢谢！以下中文与英文内容相同。
1. 铜厚：谢谢。我购物车里PCB的备注仍显示"outer base copper 0.5 oz"（外层基铜0.5 oz）。请确保工厂按外层成品铜厚0.5 oz生产。
2. U5使用本地库存（非整盘、未重新密封）可以接受，条件如下：
- ISSI原厂新料，日期代码（D/C）2020年及以后。不可使用二手料、拆机料或重新植球的料。
- U5是湿敏器件（MSL 3）：贴片回流焊前请按J-STD-033烘烤。
- 采购前请先把标签照片（日期代码、批号）和价格发给我。我确认前不可采购。
3. 付款后，请把叠层结构（每层的基铜和成品铜厚）和拼板工程文件发给我。我确认前不可开始生产。请确认。
```

The English translation of the Chinese text:

> [...], hello, thank you! The Chinese text below has the same content
> as the English text.
>
> 1\. Copper thickness: thank you. The note for the PCB in my shopping
> cart still shows "outer base copper 0.5 oz" (outer-layer base copper
> 0.5 oz). Please make sure that the factory produces with an
> outer-layer finished copper thickness of 0.5 oz.
>
> 2\. U5 from local stock (not a full reel, not sealed again) is
> acceptable. The conditions are:
>
> - New original ISSI parts, date code (D/C) 2020 and later. Do not use
>   used parts, parts removed from machines, or reballed parts.
> - U5 is a moisture-sensitive device (MSL 3): before the SMT reflow,
>   please bake per J-STD-033.
> - Before the purchase, please first send me the photo of the label
>   (date code, lot number) and the price. Do not buy before my
>   confirmation.
>
> 3\. After the payment, please send me the stack-up (the base copper and
> the finished copper thickness of each layer) and the panel engineering
> file. Do not start the production before my confirmation. Please
> confirm.

The English message of 01:08, for comparison:

```text
Hi [...], thank you!
1. Copper: thanks. My cart PCB remark still shows "outer base copper 0.5 oz". Please make sure the factory uses outer FINISHED copper 0.5 oz.
2. U5 from local stock (not full reel, not resealed): OK if
- new original ISSI parts, date code 2020 or newer; not used, not pulled from boards, not reballed
- U5 is moisture sensitive (MSL 3): bake per J-STD-033 before reflow
- label photo (date code, lot) and price first; no purchase before I approve
3. After payment, send stack-up (base, finished copper per layer) and panel working file. No production before I approve. Please confirm.
```

### The Chinese message of 8 December 2026, 03:25

```text
[...] 您好，谢谢！以下中文与英文内容相同。
1. 铜厚：好的。我明白购物车里的备注现在无法修改。请工厂按外层成品铜厚0.5 oz生产，不按购物车备注。
2. U5：我在等供应商对我12月5日所提条件的答复。请把标签照片（日期代码、批号）和价格发给我。在我确认前，请勿采购U5。
3. 12月5日消息的第3项还未答复。请确认：付款后、投产前，你们把叠层结构（每层的基铜和成品铜厚）和拼板工程文件发给我审核。在我确认前，工厂不得开始生产。
```

The English translation of the Chinese text:

> [...], hello, thank you! The Chinese text below has the same content
> as the English text.
>
> 1\. Copper thickness: OK. I understand that the note in the shopping
> cart cannot change now. Please have the factory produce with an
> outer-layer finished copper thickness of 0.5 oz, not by the note in
> the shopping cart.
>
> 2\. U5: I am waiting for the answer of the supplier to the conditions
> that I gave on 5 December. Please send me the photo of the label (date
> code, lot number) and the price. Before my confirmation, please do not
> buy U5.
>
> 3\. Item 3 of the message of 5 December has no answer yet. Please
> confirm: after the payment and before the production, you send me the
> stack-up (the base copper and the finished copper thickness of each
> layer) and the panel engineering file for review. Before my
> confirmation, the factory must not start the production.

The English message of 03:25, for comparison:

```text
Hi [...], thank you!
1. Copper: OK. I understand the cart remark cannot change. Please make sure the factory uses outer FINISHED copper 0.5 oz, not the cart remark.
2. U5: I am waiting for the supplier answer to my conditions of 5 December. Please send the label photo (date code, lot) and the price. Do not buy U5 before I approve.
3. Item 3 of 5 December has no answer yet. Please confirm: after payment and before production, you send me the stack-up (base and finished copper per layer) and the panel working file for review. No production before I approve.
```

### The Chinese message of 10 December 2026, 00:23

```text
[...] 您好，谢谢！以下中文与英文内容相同。
1. 铜厚、叠层结构和拼板工程文件：谢谢确认。
2. U5：可以接受，供应商可在下单后提供照片。
- 贴片前，请先把U5的标签照片和芯片丝印照片（日期代码、批号）发给我。我确认前，整板不可开始贴片（任何元件都不可先贴）。
- 我12月5日的条件不变：ISSI原厂新料，日期代码（D/C）2020年及以后。不可使用二手料、拆机料或重新植球的料。U5是湿敏器件（MSL 3）：贴片前须按J-STD-033烘烤。
```

The English translation of the Chinese text:

> [...], hello, thank you! The Chinese text below has the same content
> as the English text.
>
> 1\. Copper thickness, stack-up and panel engineering file: thank you
> for the confirmation.
>
> 2\. U5: acceptable. The supplier can give the photos after the order.
>
> - Before the SMT placement, please first send me the photo of the U5
>   label and the photo of the chip marking (date code, lot number).
>   Before my confirmation, the SMT placement of the whole board must
>   not start (no part may go on first).
> - My conditions of 5 December do not change: new original ISSI parts,
>   date code (D/C) 2020 and later. Do not use used parts, parts removed
>   from machines, or reballed parts. U5 is a moisture-sensitive device
>   (MSL 3): before the SMT placement, it must be baked per J-STD-033.

The English message of 00:23, for comparison:

```text
Hi [...], thank you!
1. Copper, stack-up and working file: thank you for the confirmation.
2. U5: OK, the supplier can send the photos after the order.
- Before SMT assembly, send me photos of the U5 label and the chip top marking (date code, lot). Do not start SMT assembly of the board (no part) before I approve.
- My conditions of 5 December stay: new original ISSI parts, date code 2020 or newer; not used, not pulled from boards, not reballed; bake per J-STD-033 (MSL 3) before placement.
```

## Open items on 10 December 2026

The last PCBWay entry of the repository record is from 10 December
2026, 00:23 (PCBWay date). On that day these items were open with
PCBWay. PCBWay confirmed the copper, the stack-up and the working file
before the production, thus these are not open items.

- The payment. The checkout gave $1,598.42 with shipping, US duty and
  fees ([Pricing](/z80replacement/pricing/#the-checkout-of-10-december-2026)).
  The owner asked for a search of companies in the USA that make and
  assemble boards of this type, before the payment.
- After the payment: the U5 photos (label and chip marking), the
  stack-up and the panel working file. The owner approves them before
  the SMT assembly and the production.
- The contest question of the sales rep of 30 November, 14:16. The owner
  has not answered the question.
- Cart fields that do not agree with the messages (cart of 4 December).
  The PCB remark still says "outer base copper 0.5 oz (not 1 oz)".
  "Depanel the boards to delivery" is "No" and "Board type" is "Single
  pieces". The cart of 27 November also had the assembly remark "all 5
  boards". The sales rep answered with an internal note and with the
  statement that the production uses the 1x2 panel. On 28 November, the
  sales rep wrote that the internal notes are correct.
- The payment. Before the payment, the owner checks the stock of each
  BOM line again. The lines with little stock are U1, U5, X1, X2 and the
  parts that only LCSC has.
- The stack-up and the panel working file come after the payment and
  before the production. The owner approves them first.

This page gets a new entry for each new message and each cart change.
