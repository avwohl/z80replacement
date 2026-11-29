---
title: PCBWay correspondence
lede: The quotes, the cart states and the messages between the owner and PCBWay for the first order, from 6 to 27 November 2026. Each Chinese text has an English translation.
desc: The z80replacement order at PCBWay, 6 to 27 November 2026: quotes, cart states, messages, and the Chinese factory terms and panel labels in English.
---

> **NOTE:** No board exists yet. PCBWay approved the order of 2 boards
> on 27 November 2026. The owner did not pay for the order on that day.
> Nobody did a test of a board.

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
  The short text replaced the panel text of 24 November. The repository
  record does not give the 8 items one by one. The record gives these
  changes and facts:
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
[The translation check](#the-translation-check) tells why. The first 5
terms of the table are in the Chinese message with the short panel text
of 25 November. The other terms are in the list of factory terms that
the owner keeps for the Chinese messages.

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

The checks gave these rules for the Chinese text:

| Chinese text | Translation | Rule |
|---|---|---|
| 无需X-out（即无需标记不良板） | no X-out needed (that is, no need to mark bad boards) | The first machine translation of "No X-out". The meaning is wrong. Use 不接受打叉板 (X-out boards not accepted). |
| 不可 | must not | Use 不可 for a prohibition, for example 不可V割 (no V-cut). |
| 不加, 无需 | do not add, no need | Google read these words as "not required". Do not use them for a prohibition. |
| 总共2块单板（1个1x2拼板） | 2 single boards in total (one 1x2 panel) | Use this text for the quantity. |
| 2块板 | 2 boards | Google read this text as "2 panels". Do not use it for the quantity. |

Before each Chinese message went out, the owner put the Chinese text
through Google Translate back into English. The owner sent the message
only when each item came back with the correct meaning.

## The full texts of the Chinese messages

The full text of each Chinese message is in the PCBWay Message Center.
The repository does not hold these texts yet. Thus this page cannot
show the texts now. The English items of the log are the content of
each message. The English message and the Chinese message of one time
have the same items.

| PCBWay date | Messages | Items | Length |
|---|---|---|---|
| 25 November 2026, 03:32 and 03:33 | English and Chinese, each with the panel drawing | 8: the short panel text | not in the record |
| 25 November 2026, 22:04 | English and Chinese | 6: Gerber question, X-out, depanel, board type, X-ray test, parts quote | 784 and 558 characters |
| 27 November 2026, 23:30 | English and Chinese | 6: purchase of U1 and U5, U5 conditions, copper, fiducials, X-ray test, panel working file | 789 and 446 characters |

When the texts are in the repository, this page will show each Chinese
text with an English translation.

## Open items on 27 November 2026

The last PCBWay entry of the repository record is from 27 November
2026, 23:30 (PCBWay date). On that day these items were open with
PCBWay:

- The answer of the sales rep to the 6 items of 27 November: the
  purchase of U1 at Digi-Key and of U5 at Mouser, and the new prices of
  U1 and U5.
- Five questions of 24 November that the sales rep did not answer: the
  base copper, the copper fill of the 1035 V1 vias, the stack-up, the
  fiducials for U1 and U5, and the panel working file.
- Cart fields that do not agree with the messages. "Depanel the boards
  to delivery" is "No", "Board type" is "Single pieces", and the
  assembly remark says "all 5 boards". The sales rep answered items 3
  and 4 with an internal note and with the statement that the
  production uses the 1x2 panel. The PCB remark still says "outer base
  copper 0.5 oz (not 1 oz)".
- The payment. Before the payment, the owner checks the stock of each
  BOM line again. The lines with little stock are U1, U5, X1, X2 and the
  parts that only LCSC has.
- When PCBWay confirms the copper conditions, the owner changes the
  copper value in [pcb.md](/z80replacement/docs/pcb/) and
  [cost.md](/z80replacement/docs/cost/). The new value is 18 µm
  finished outer copper (about 35 µm now).

This page gets a new entry for each new message and each cart change.
