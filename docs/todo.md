# To do

The work that is not done yet, in the order to do it. Items 1 and 2 can
cause a change to the board. Thus do them before the items that cost
money. When an item is done, mark the item "Done" and give the date and
the result.

## Before the order of the boards

Stock check of 11 November 2026 ([bom_stock.md](bom_stock.md)): each
line of the BOM has stock at a distributor. Do these items before the
payment:

- Done (12 November 2026, PCBWay date): the PCBWay cart has a new quote
  for 5 boards with the new BOM, the file `hardware/pcb/fab/z80r-bom.csv`.
  The items are W1107905AS5C5 (PCB) and T-5C6W1107905A (assembly), with
  the status "Subject to audit". The old cart items W1107905AS5C3 and
  T-5C4W1107905A had the old BOM, and the owner removed them. The order
  is not paid.
- Read the PCBWay review result (1 to 2 days). The review gives the cost
  of the parts and can name parts that PCBWay cannot get.
  Status (13 November 2026): the cart gives PCB $851.73, assembly
  $100.68 and parts $1151.83 for 5 boards ($2104.24 without shipping).
  The estimate of [cost.md](cost.md) for the parts was about $113 a
  board. The PCBWay site gives no price for each BOM line. The review
  stopped until the owner answered 3 items of the sales rep. The
  answers went to the Message Center on 14 November 2026 (PCBWay date):
  1. Panel 2x3 with edge rails: OK. Routed slots and breakaway tabs, no
     V-cut (copper is 0.29 mm from the edge). No tab or rail on the edge
     x = 0 from y = 7 mm to y = 18 mm (J1). Send the panel drawing
     before production. Depanel the boards before delivery.
  2. X-out: a maximum of 1 per panel, if 5 good boards come. No parts on
     an X-out board.
  3. PCBWay changed the outer copper field to "0.5 oz". The owner wants
     0.5 oz base copper and about 1 oz after plating, and asked which of
     the two the field means.
  The message also asks for the quoted BOM with the price of each line.
  Quantity change (14 November 2026, 01:24 PCBWay date): the cart does
  not let the owner edit the quantity while the items are under review.
  A Message Center message asks the sales rep to change both items to 2 (2
  boards, 2 assemblies, parts for 2 boards) and to quote again. The
  message also asks for the panel that PCBWay recommends for 2 boards.
  The cart still shows 5 until the sales rep changes the items.
  Answer of the sales rep (23 November 2026, 09:58 PCBWay date): for 2 boards,
  PCBWay suggests a 1x2 panel. The outer copper field gives the finished
  copper after the plating. The sales rep asked if 0.5 oz finished outer copper
  is OK. The answer gives no price for each BOM line.
  Answers of the owner (24 November 2026, 04:34 PCBWay date, 3 Message
  Center messages):
  1. Panel 1x2: OK, with these conditions:
     - The 2 boards are long edge to long edge, in the same direction,
       with a routed slot of about 2 mm. The rails are only on the 2
       outer long edges.
     - Routed slots and breakaway tabs, no V-cut.
     - Tabs of 2 mm only on the long edges, at x = 4, 14 and 51 mm. No
       tab from x = 18 mm to x = 49.5 mm.
     - No tab, rail or other panel material on the 2 short edges.
     - The mouse-bite holes stay outside the board edge, or the tabs have
       no holes.
     - PCBWay sends the panel drawing before production, and removes
       the tab remains flush with the edge before delivery.
     - PCBWay uses fiducials on the rails. PCBWay tells the owner if U1
       and U5 need fiducials on the board (the board has none).
  2. X-out: none. The owner needs 2 good assembled boards. If a bare
     board fails the test, PCBWay makes a new panel before the assembly
     and gives the price first.
  3. Outer copper: 0.5 oz (18 um) finished is OK, with these conditions:
     - PCBWay fills and caps all 1035 V1 laser vias with copper, with no
       dimple on the BGA pads. PCBWay gives the base copper.
     - The 0.089 mm track and space on the outer layers stays possible.
     - The inner layers and the thickness of 1.2 mm do not change.
     - PCBWay sends the stack-up with the finished thickness of each
       layer.
  The reasons for item 3 (check of 23 November 2026, board file and
  docs):
  - The outer layers have no copper fill. The supply copper on L1 and L8
    is 11 short tracks on B.Cu, each about 1 mm long. The long supply
    tracks are on the inner layers.
  - At 18 um the 11 tracks add a maximum of about 4.5 milliohm to the
    paths of "Supply resistance" in [pcb.md](pcb.md). The rise of
    temperature (IPC-2221) is less than 2 C at the 0.4 A estimate and
    about 13 C at 1 A.
  - The PCBWay row for 3.5/3.5 mil on the outer layers is for 18 um
    copper. The outer layers have 855 tracks of 0.089 mm (604 on F.Cu,
    251 on B.Cu). Thus about 35 um finished copper did not agree with
    the 0.089 mm tracks.
  - The earlier value of about 35 um came only from the plating of the
    via fill, not from a current limit.
  The facts for item 1 (same check):
  - The planes on L2, L6 and L7 stop 0.30 mm from all 4 edges (board
    file and Gerber files). A mouse-bite hole of 0.5 mm on the outline
    leaves only about 0.05 mm to this copper.
  - The J1 courtyard is y = 7.35 to 17.99 mm at x = 0. The earlier
    keep-out of y = 7 to 18 mm was too small.
  - The pads of U13 and U14 are 0.35 mm from the edge x = 52.4.
  - Copper is 0.35 mm from the long edges every 2.54 mm, from x = 18.4
    to x = 49.2 mm.
  Request of the sales rep (24 November 2026, 17:54 PCBWay date): send a short
  panel requirement, because the long text is not clear for the factory.
  Answer of the owner (25 November 2026, 03:32 and 03:33 PCBWay date): 2
  Message Center messages, one in English and one in Chinese with the
  same 8 items. The short text replaces the panel text of the 24 November
  messages. The changes and the other facts:
  - Each message has the panel drawing
    `hardware/pcb/fab/order/z80r-panel-1x2.png`, with labels in English
    and Chinese. `hardware/pcb/make_panel_drawing.py` makes the drawing.
  - The copper answer and the quote request for 2 boards do not change.
  - Solid tabs of 2 mm, with no mouse-bite holes. The earlier text gave
    no hole diameter, and a hole wider than 0.5 mm cuts into the board.
  - Tab centers at x = 4, 14 and 51 mm (the text says "centres").
  - A 2 mm routed slot also between each board and its rail.
  - Rails of 5 mm or the PCBWay standard. With 5 mm rails, the panel is
    about 52.4 x 66.7 mm.
  - PCBWay separates the boards with a router or a cutter, not by hand.
  Translation check (24 November 2026): the Google translation of the
  English text into Chinese changed "No X-out" to "no need to mark bad
  boards" and removed the fiducials. Thus the Chinese message uses
  the factory terms 打叉板 (X-out), Mark点 (fiducial), 工艺边 (rail),
  连接位 (tab) and 邮票孔 (mouse-bite hole). The Google translation of the
  Chinese message back into English gave all 8 items correctly.
  Board check for the short text (24 November 2026, board file):
  - At each tab (x 3 to 5, 13 to 15 and 50 to 52 mm, both long edges),
    the nearest copper is the inner plane at 0.30 mm. No pad, track or
    via is nearer than 0.8 mm.
  - The copper near the long edges from x = 18.40 to 49.24 mm is a row
    of 13 GND through vias on each edge. The vias are 0.35 mm from the
    edge y = 0 and 0.45 mm from the edge y = 25.34.
  - No courtyard is within 4 mm of a tab. Only J1 goes past an edge: the
    shell is about 0.07 mm past x = 0.
  - Two PCBWay pages give different minimum panel sizes for assembly:
    50 x 50 mm and 50 x 100 mm. Wider rails or a carrier are not a
    problem for the board. A rail, tab or hole on a short edge, a V-cut,
    or a hole into the board edge is not acceptable.
  Messages of 25 November 2026 (PCBWay date):
  - 19:49, a new Message Center thread for W1107905AS5C5: "Review
    failure. Need to update the Gerber files." The message gives no
    reason and names no file. The Notifications page is empty.
  - 19:57, the sales rep: the panel drawing is in the order files. The factory
    sends working files for approval before production. The full quote
    comes on 26 November.
  Cart at 21:55 (PCBWay date):
  - PCB W1107905AS5C5: status "Pass, Payment". Board type "Panel by
    Supplier", 1 panel 1x2 (2 boards), 66.68 x 52.4 mm. The size agrees
    with 2 x 25.34 mm + 3 slots of 2 mm + 2 rails of 5 mm.
  - PCB price $672.49 (was $851.73 for 5 boards). Finished copper 0.5
    oz, inner copper 0.5 oz. The manufacturing remark did not change.
  - PCB build time 26-27 days (was 11-12 days). The estimated finish is
    22 December 2026.
  - The PCB change log sets "X-out Allowance in Panel" to "Yes", and the
    detail page shows "Accept". The value does not agree with item 6
    (no X-out).
  - Assembly T-5C6W1107905A: status "Awaiting reply", with the note
    "Related pcb order still has problem to confirm". Quantity 2. Parts
    $1151.83 (the 5-board value), assembly $41.68. Quoted BOM: "File
    not upload".
  - Assembly fields: "Depanel the boards to delivery: No", "Board type:
    Single pieces", "Number of X-ray test: 5". The assembly remark still
    says "X-ray U1 and U5 (BGA) on all 5 boards". The Gerber file of the
    assembly item has the name `W1107905AS5C5_z80r-gerber.zip`.
  Answer of the owner (25 November 2026, 22:04 PCBWay date): 2 Message
  Center messages, English (784 characters) and Chinese (558
  characters), with the same 6 items:
  1. Does PCBWay need a new Gerber file from the owner? If yes, which
     file and which problem? If PCBWay changed the Gerber, send a copy.
  2. PCB: set "X-out Allowance in Panel" to "No".
  3. Assembly: set "Depanel the boards to delivery" to "Yes". Use a
     router or a cutter, not the hands. Grind the tab remains flush.
  4. Assembly: make "Board type" agree with the 1x2 panel of the PCB.
  5. X-ray U1 and U5 on the 2 boards, not on 5.
  6. Quote the parts for 2 boards, with the price of each BOM line.
  The owner sent no file. Google Translate gave all 6 items of the
  Chinese message correctly in English.
  Answer of the sales rep (27 November 2026, 15:54 PCBWay date) to the 6 items:
  1. The review failure was only a step to add the reference image to
     the order files. No new Gerber file is necessary.
  2. No X-out boards.
  3. The sales rep added an internal note: depanel with a dedicated machine. The
     note can be invisible to the customer.
  4. PCBWay uses the panel for production.
  5. X-ray on 2 boards. The price changed.
  6. The message has a quote file for 2 boards:
     `Quotation for T-5C6W1107905A-2units-z80r-bom(2026-11-27).xls`.
  Two more messages at 15:54: "[W1107905AS5C5] has been approved" and
  "[T-5C6W1107905A] has been approved".
  Cart at 22:54 (PCBWay date):
  - Both items have the status "Pass, Payment". Total $1124.86 for 2
    boards, without shipping: PCB $672.49, assembly $29.00, parts
    $423.37. PayPal is not available. Payment is by bank transfer or
    Payoneer (credit card).
  - PCB: "X-out Allowance in Panel: Not Accept". The change log also
    says "No". Finished copper 0.5 oz, inner 0.5 oz, min track/spacing
    3/3 mil. The manufacturing remark still says "outer base copper 0.5
    oz (not 1 oz)". Estimated finish 23 December 2026.
  - Assembly: "Number of X-ray test: 2". "Depanel the boards to
    delivery" is still "No" and "Board type" is still "Single pieces"
    (see items 3 and 4). The assembly remark still says "all 5 boards".
    Estimated finish 2 January 2027. The estimated dates move each day
    until the payment.
  Quoted BOM (check of 27 November 2026, script and Excel export):
  - The 51 lines agree with `hardware/pcb/fab/z80r-bom.csv`
    (designators, quantities, part numbers). The line totals add up to
    $423.37, $211.69 a board. [cost.md](cost.md) gave $113.39 a board on 27 November 2026 and gives
    $113.28 a board since 29 November 2026 (the inductor L3 left the board).
  - The largest differences for each board: U1 $128.82 (cost.md
    $69.63), U5 $34.21 (cost.md $22.10), U4 $5.73 (cost.md $2.13).
  - PCBWay note on U5: PCBWay asks if a part with a date code of 2020
    or later is acceptable. The final price is the price on the day of
    the purchase.
  - "7-10 Workdays" delivery on L4, U1, U2 and X1.
  - Distributor pages read in Chrome on 27 November 2026: U1 Digi-Key
    $69.63, 150 in stock. U1 Mouser $82.40, 104 in stock. U5 Mouser
    $23.39, 548 in stock, factory lead time 12 weeks, "Moisture
    Sensitive: Yes".
  - If the owner buys U1 and U5 and sends them to PCBWay (consigned
    parts), the saving is at most about $80 after the courier cost.
    PCBWay asks for 1 to 5 spares of expensive parts. The assembly time
    starts only when all parts are at PCBWay. Thus the order stays
    turnkey.
  Still open from 24 November: the base copper, the fill of the 1035 V1
  vias, the stack-up, the fiducials for U1 and U5, and the panel working
  file. The sales rep did not answer these yet.
  Answer of the owner (27 November 2026, 23:30 PCBWay date): 2 Message
  Center messages, English (789 characters) and Chinese (446
  characters), with the same 6 items:
  1. Ask PCBWay to buy U1 at Digi-Key and U5 at Mouser.
  2. U5 from another source: date code 2020 or later only in the
     original sealed ISSI bag with a humidity card. No used or reballed
     parts. A label photo and the price come before the purchase. Bake
     per J-STD-033 if necessary.
  3. Finished outer copper 0.5 oz is correct. The remark "base 0.5 oz"
     is old. Confirm the copper fill of all 1035 V1 vias, flat on the
     pads. Send the stack-up.
  4. Are the fiducials on the rails sufficient for U1 and U5?
  5. X-ray on 2 boards. The remark "all 5" is old.
  6. Send the panel working file for approval before production.
  Google Translate gave all 6 items of the Chinese message correctly in
  English.
  Answer of the sales rep (28 November 2026, 11:46 PCBWay date), to the
  6 items of 27 November:
  - Items 1 and 2: PCBWay checks U1 and U5 again.
  - Item 3: the sales rep wrote that the online order selected 1 oz
    finished copper, and asked if PCBWay must change the value to 0.5 oz.
    The cart of 27 November showed "Finished copper 0.5 oz". The owner
    must answer this question.
  - Item 4: the sales rep asks the factory about the fiducials.
  - Item 5: the sales rep wrote that the internal notes are correct, and
    that the cart possibly does not show the change to the customer.
  - Item 6: PCBWay sends the working files and the stack-up before the
    production.
  Second answer (29 November 2026, 09:43 PCBWay date), with an updated
  quoted BOM (`Updated-...-2units-z80r-bom(2026-11-29).xls`):
  - U1: PCBWay changed the price to a promotional price. The sales rep
    wrote that Digi-Key prices in China are higher than the prices
    outside China, and that the quote includes tax and freight.
  - U5: Mouser China does not sell the part. The quote uses local stock
    from local suppliers.
  - The cart on 29 November 2026 (16:03 GMT): PCB $672.49, assembly
    $29.00, parts $369.40 (before: $423.37), total $1,070.89 without
    shipping. Assembly lead time "PCB+Assembly+IC: 34-36 days".
  Updated quoted BOM (check of 29 November 2026, script with xlrd):
  - The 51 lines agree with the BOM of `make_fab.py` (designators,
    quantities, part numbers). Unit price x quantity x 2 is the line
    total on each line. The line totals add up to $369.40, thus
    $184.70 a board ([cost.md](cost.md): $113.28 a board).
  - U1 is now $101.835 (before: $128.82, Digi-Key $69.63 on
    27 November). 2 x ($128.82 - $101.835) = $53.97, which is all of the
    change of the parts total. U5 stays at $34.213 (Mouser $23.39 on
    27 November), U4 at $5.727.
  - Column "Actual Purchase Mfg Part #": U2 SC1511-A4, U3
    SI8641BB-B-IU, U4 SI8642EB-B-IU, X2 SIT8008BI-73-33E-12.000000G.
    These are the parts of the BOM.
  - If the owner buys U1 at Digi-Key and U5 at Mouser (prices of
    27 November) and sends the parts to PCBWay, the parts cost $86.06
    less for 2 boards (U1 $64.41, U5 $21.65), before the courier cost
    and the spares.
  Answer of the owner (30 November 2026, 01:54 PCBWay date): 2 Message
  Center messages, English (786 characters) and Chinese (483
  characters), with the same 5 items. Google Translate gave all 5 items
  of the Chinese message correctly in English.
  1. Copper: yes, change to 0.5 oz (18 um) finished outer copper. The
     inner layers and the thickness of 1.2 mm do not change. Change the
     old remark "outer base copper 0.5 oz" to "outer finished copper
     0.5 oz". If the PCB price changes, tell the owner first.
  Questions of 24 to 27 November that are still open:
  2. Confirm the copper fill of all 1035 V1 laser vias, plated flat,
     with no dimple on the BGA pads (no answer yet).
  3. U5 from local stock: only in the original sealed ISSI bag with a
     humidity card, date code 2020 or later, no used or reballed parts.
     A label photo (date code, lot) comes first, and PCBWay buys only
     after the OK of the owner (no answer yet).
  4. Are the fiducials on the rails sufficient for U1 and U5? (The
     sales rep asks the factory.)
  5. Send the stack-up (base and finished copper of each layer) and the
     panel working file. No production before the OK of the owner. (The
     sales rep wrote that PCBWay sends them.)
  Note of the owner (30 November 2026, 02:22 PCBWay date), English (528
  characters) and Chinese (269 characters):
  - The owner made the project web site for the PCBWay "Build with AI"
    contest, but missed the deadline.
  - The PCBWay page of the site tells how the owner works with PCBWay.
    PCBWay can comment on the page.
  - The owner makes the PCB and assembly orders public when the boards
    work.
  - Google Translate gave the Chinese message correctly in English.
  Answer of the sales rep (30 November 2026, 14:16 PCBWay date): only
  about the contest. The sales rep asks if the owner means the PCBWay
  and Tindie 2026 AI Hardware Design Contest, and will ask the contest
  team. The message gives no answer to the 5 items.
  Check of 3 December 2026 (18:05 PCBWay date): no other message in the
  Message Center, and the Notifications page is empty. The cart did not
  change: both items "Pass, Payment", total $1,070.89 without shipping
  (PCB $672.49, assembly $29.00, parts $369.40). The quoted BOM is
  still the file of 29 November. The PCB remark still says "outer base
  copper 0.5 oz (not 1 oz)". The assembly still shows "Board type:
  Single pieces" and "Depanel the boards to delivery: No".
  Message of the owner (3 December 2026, 18:41 PCBWay date): 2 Message
  Center messages, English (652 characters) and Chinese (426
  characters), with the same 5 items. The owner did not answer the
  contest question of the sales rep. Google Translate gave all 5 items
  of the Chinese message correctly in English.
  Heading "Please answer before payment":
  1. The finished outer copper of 0.5 oz in the cart is correct. Change
     the remark "outer base copper 0.5 oz" to "outer finished copper
     0.5 oz". If the price changes, tell the owner before you continue.
  2. Confirm the copper fill of all 1035 V1 laser vias, flat, with no
     dimple on the BGA pads.
  3. U5 from local stock: only in a sealed ISSI bag with a humidity
     indicator card, date code 2020 or newer, not used or reballed.
     The label photo (date code, lot) and the price come first. PCBWay
     buys the part only after the approval of the owner.
  4. The board has no fiducials. Are the fiducials on the rails
     sufficient for U1 and U5?
  Heading "Before production":
  5. Send the stack-up (base and finished copper of each layer) and the
     panel working file. No production before the approval of the
     owner.
  The 3 December message puts item 5 before the production, not before
  the payment. The sales rep wrote on 28 November that PCBWay sends the
  stack-up and the working files before the production.
  Answer of the sales rep (4 December 2026, 17:59 PCBWay date), to the 5
  items of 3 December:
  1. PCBWay removed the old note "outer base copper 0.5 oz". PCBWay uses
     0.5 oz finished outer copper.
  2. Confirmed: the copper fill of the V1 vias. The current quote
     includes the fill.
  3. U5 does not come from a full reel. Thus PCBWay does not seal U5
     again in a bag. The answer says nothing about the date code, the
     label photo and the approval before the purchase.
  4. The fiducials on the rails are sufficient for U1 and U5.
  5. PCBWay makes the stack-up and the panel working files after the
     order ("after placement") and before the production.
  Cart at 22:08 (4 December 2026, PCBWay date): the prices did not
  change. Both items "Pass, Payment", total $1,070.89 without shipping
  (PCB $672.49, assembly $29.00, parts $369.40). The quoted BOM is still
  the file of 29 November. The PCB remark in the cart still says "outer
  base copper 0.5 oz (not 1 oz)". The assembly still shows "Board type:
  Single pieces" and "Depanel the boards to delivery: No". Estimated
  finish: PCB 31 December 2026, assembly 2 January 2027.
  Decisions of the owner (4 December 2026) for the reply:
  - U5 from the local stock of PCBWay, with no sealed bag, is OK with
    conditions: new ISSI parts, not used or reballed, date code 2020 or
    newer, a bake per J-STD-033 before the reflow, and the label photo
    and the price before the purchase.
  - Ask PCBWay to confirm: no production before the owner approves the
    stack-up and the panel working file.
  - Tell PCBWay that the cart remark still shows the old copper text.
  Moisture sensitivity of U5: the Digi-Key page of the
  IS61WV20488FBLL-10BLI gives "Moisture Sensitivity Level (MSL) 3 (168
  Hours)" (read in Chrome on 4 December 2026). Digi-Key had 0 in stock.
  Message of the owner (5 December 2026, 01:08 and 01:09 PCBWay date): 2
  Message Center messages, English (604 characters) and Chinese (317
  characters), with the same 3 items:
  1. Copper: thanks. The PCB remark in the cart still shows "outer base
     copper 0.5 oz". Make sure that the factory uses 0.5 oz finished
     outer copper.
  2. U5 from local stock (not a full reel, not sealed again) is OK with
     these conditions:
     - New original ISSI parts, date code 2020 or newer. Not used, not
       removed from boards, not reballed.
     - U5 is moisture sensitive (MSL 3): bake per J-STD-033 before the
       reflow.
     - The label photo (date code, lot) and the price come first. No
       purchase before the approval of the owner.
  3. After the payment, send the stack-up (base and finished copper of
     each layer) and the panel working file. No production before the
     approval of the owner. Please confirm.
  Translation check: two AI reviews translated the Chinese text into
  English with no view of the English text. The reviews found 3 changes:
  - 非整盘、未重新密封 (a statement about the parts) in place of
    非整盘，不重新密封 (which can read as an instruction).
  - 二手料 (used parts) in place of 旧料 (which can read as "old date
    code").
  - 我确认前不可采购 ("no purchase before I confirm") in place of
    我确认后再采购.
  Google
  Translate (zh to en) then gave all 3 items correctly. A hash of the
  sent texts, read back from the Message Center, agreed with the
  checked texts.
  Done (5 December 2026): PCBWay confirmed the copper conditions on
  4 December 2026. [pcb.md](pcb.md) (the notes, the remarks, the form
  settings, the stack-up table and "Supply resistance"),
  [cost.md](cost.md) and the Design page give 18 um finished outer
  copper. The stack-up table adds up to 1.166 mm. The board stays
  1.2 mm. The board file and `z80r-job.gbrjob` still give 0.035 mm for
  F.Cu and B.Cu (the fab files at PCBWay do not change).
  Answer of the sales rep (6 December 2026, 20:08 PCBWay date): PCBWay
  uses 0.5 oz finished outer copper. PCBWay cannot edit the notes in
  the cart now. PCBWay asks the supplier again about U5.
  Message of the owner (8 December 2026, 03:25 PCBWay date): 2 Message
  Center messages, English and Chinese, with the same 3 items:
  1. Copper: OK, the cart remark cannot change. The factory must use
     0.5 oz finished outer copper, not the cart remark.
  2. U5: send the label photo (date code, lot) and the price. Do not buy
     U5 before the approval of the owner.
  3. PCBWay must confirm: after the payment and before the production,
     PCBWay sends the stack-up and the panel working file. No production
     before the approval of the owner.
  Answer of the sales rep (8 December 2026, 14:16 PCBWay date):
  1. PCBWay uses 0.5 oz finished outer copper.
  2. The supplier can send the U5 photos only after the order. The sales
     rep asks if this is acceptable.
  3. Confirmed: after the order and before the production, PCBWay sends
     the stack-up and the working files. No production before the
     approval of the owner.
  Message of the owner (10 December 2026, 00:23 PCBWay date): 2 Message
  Center messages, English (493 characters) and Chinese (227
  characters), with the same 2 items:
  1. Thanks for the confirmation of the copper, the stack-up and the
     working file.
  2. U5: photos after the order are OK, with these conditions:
     - Before the SMT assembly, PCBWay sends photos of the U5 label and
       of the top marking of the chip (date code, lot).
     - No SMT assembly of the board (no part) before the approval of
       the owner. Thus the factory cannot put the U5 BGA on the board
       later by rework.
     - The conditions of 5 December stay: new original ISSI parts, date
       code 2020 or newer, not used, not pulled from boards, not
       reballed, and a bake per J-STD-033 (MSL 3) before the placement.
  Translation check: Google Translate (zh to en) gave all items
  correctly. Two blind AI translations and an AI comparison with the
  English found 2 problems in the first draft. "Do not assemble U5"
  let the factory assemble the other parts first, and 请 ("please")
  made the bake look optional. The sent text has 整板不可开始贴片 and
  须 ("must"). A hash of the sent texts, read back from the server,
  agreed with the checked texts.
  Cart on 10 December 2026 (PCBWay date): no change. Both items "Pass,
  Payment", total $1,070.89 without shipping. The cart gives
  "PCB+Assembly+IC: 34-36 days".
  Stock check of 9 December 2026 ([bom_stock.md](bom_stock.md)): no
  line is unavailable for 2 boards.
  Checkout of 10 December 2026 (PCBWay date): the owner started the
  payment. The checkout page gave $1,598.42: cart $1,070.89, shipping
  $38.08, order discount −$30.00, bank handling fee $69.12, duty and tax
  $441.42 (prepaid, "DTP") and DTP service fee $8.91. The owner did not
  pay, and asked for a search of companies in the USA that make and
  assemble boards of this type. [cost.md](cost.md), "Delivered cost in
  the USA", and [us_build.md](us_build.md) give the result.
  Quote requests of 9 December 2026: AdvancedPCB and MacroFab are sent.
  The Sierra Circuits form waits for the owner (one question and the
  reCAPTCHA). [us_build.md](us_build.md), "Next steps", gives the state.
  Next: the owner decides between the PCBWay payment and the quotes from
  companies in the USA. After
  the payment, approve the stack-up, the panel working file and the U5
  photos.
- Check the stock again if the payment is not on 9 or 10 December 2026.
  Stock changes each day. Thin lines: U1 (Mouser 104, Digi-Key 150), U3
  (Si8641BB-B-IU: LCSC 13, Digi-Key 5, Mouser 0), U5 (548, Mouser only),
  X1 (158), X2 (190), and the parts that only LCSC has.

1. Check the SRAM ball map. Compare all 48 balls of the IS62WV20488FBLL
   with the official ISSI datasheet (Rev A5 or later). Compare
   `SRAM_BALLS` in `hardware/schematic/make_lib.py` and the footprint of
   `make_fp.py` (`minibga48()`). The ball map now comes from a search
   result, for example G2 = A20. If a ball is wrong, correct the symbol,
   do the pin swap again and route the board again
   ([pcb.md](pcb.md)).
   Done (10 November 2026): all 48 balls and the footprint agree with the
   official ISSI datasheet of May 2020 ([sram.md](sram.md), "The ball
   map").
2. Confirm the SRAM stock. Look at LCSC C1352595 and at the part
   service of PCBWay. Digikey shows 0 (November 2026). If the part is
   not available, select a different 2 MB SRAM, change the schematic and
   route the board again.
   Status (10 November 2026): no distributor has stock. No drop-in
   replacement has confirmed stock. [sram.md](sram.md), "Stock and
   replacements", gives the parts and three possible paths. The owner of
   the project selects the path.
   Decision (10 November 2026): the owner selected the ISSI
   IS61WV20488FBLL-10BLI (Mouser 870-61W20488FBLL10BI, 548 in stock,
   22.10 USD). The part has the same package, but 4 data balls are at
   different positions, and A19 and A20 change places. The change is in
   work, together with the fix of item 4.
   Done (10 November 2026): U5 is the IS61WV20488FBLL-10BLI. All 48 balls
   agree with the ISSI map ([sram.md](sram.md)).
3. Make sure that the Z80 control of the extra hardware (see
   [Z80 control of the extra hardware](#z80-control-of-the-extra-hardware))
   needs no change to the board. If the control of a part needs a pin, a
   switch or a different connection, change the board before the order.
   Done (10 November 2026): the control needs no change to the board. All
   extra parts are in the FPGA, and the FPGA sees each Z80 cycle. The
   USB side can reset the Z80 core through /CORE_RESET (isolator U4,
   FPGA ball N17), so the USB side can always restore a removed part.
4. Do the board checks:
   - The +3V3 copper fill on L6 (In5.Cu). Make sure that the fill
     connects all +3V3 pads and has no thin necks.
   - The ERC of the schematic, after the change from the DDR3L to the
     SRAM.
   - The pin numbers of the Nexperia DHVQFN24 footprint. Compare them
     with the Nexperia package data.
   - The fab files of `make_fab.py`. Open the Gerber and drill files in
     the KiCad Gerber viewer. Compare the BOM and the placement file with
     the board.

   Status (10 November 2026):
   - The +3V3 fill on L6 connects nothing alone: the board has no
     unconnected item without the fill. But the two halves of the fill
     touch only through a neck of 0.10 mm at (51.0, 13.7), and the fill
     has one island of 14.3 mm² near U10. A fix is in work.
   - The ERC gives 12 warnings and no errors. All 12 come from the
     generator (11 tied spare translator pins against the GND PWR_FLAG,
     and the stacked NC balls of U5). The schematic and the PCB have the
     same nets.
   - The pin numbers of the 74LVC4245A agree with a summary of the
     Nexperia datasheet. The pad sizes and the exposed pad (2.0 mm ×
     4.0 mm) are not compared with the SOT815-1 drawing yet: nexperia.com
     refuses automatic access. Compare them in a browser.
     BLOCKER found in the browser (10 November 2026): the footprint
     `DHVQFN-24-1EP_3.5x5.5mm_P0.5mm` does not agree with the Nexperia
     SOT815-1 drawing and the pin diagram of the 74LVC4245A data sheet
     (Rev. 15). Pin 1 and pin 24 are on a short side, and pins 2 to 11
     are on a long side. The footprint has pins 1 to 10 on a long side.
     Thus each pad is one position off. Also the two pads of a short side
     are 0.5 mm apart, but the terminals are 1.5 mm apart. Thus pin 1
     (VCCA, 5 V) has no solder joint on all six translators. The fix
     (the Nexperia land pattern, new places for the translators, and a
     new routing run) is in work.
     Fixed (10 November 2026): the footprint has the Nexperia land
     pattern and pin order. A check of all 150 pads of U10 to U15 found
     the correct position and net on each pad. The routed board passes
     the KiCad DRC. [pcb.md](pcb.md), "The DHVQFN24 footprint", gives
     the details.
   - Other checks in the browser (10 November 2026):
     - Si8641BA-B-IU and Si8642EA-B-IU (history: the BOM now has the
     -C-IU and the EB, see bom_stock.md) (Skyworks Si864x data sheet,
       section 5): QSOP-16, pin 1 VDD1, 2 and 8 GND1, 3 to 6 A1 to A4,
       7 EN1, 9 and 15 GND2, 10 EN2, 11 to 14 B4 to B1, 16 VDD2. The
       schematic agrees. The reverse channels are A4/B4 (Si8641) and
       A3, A4/B3, B4 (Si8642), as on the board.
     - TPS259470 (TI data sheet SLVSFC9C, drawing 4225183/A): the
       footprint `TI_VQFN-HR-10_2x2mm_P0.5mm` agrees with the land
       pattern example (pad sizes, positions and numbers).
     - IS61WV20488FBLL (ISSI data sheet, August 2019): the package is
       the same as on the board. The -10BLI has one chip select.
     - The RP2354A pins come from the KiCad symbol
       `MCU_RaspberryPi:RP2354A` and the KiCad footprint QFN-60 7 × 7 mm.
       The USB lines have 27 Ω series resistors, and CC1 and CC2 have
       5.1 kΩ to GND.
   - The fab files have all 8 copper layers and a drill file for each via
     span. The BOM and the placement file agree. Problems found: two
     VBUS laser vias are on the board twice, two pairs of laser vias are
     only 0.15 mm apart, and the files have no stack-up and no surface
     finish. A fix is in work. The order needs remarks about the via
     rings, the 8:1 through vias and the slots of J1.

   Fixes (10 November 2026, [pcb.md](pcb.md), "Checks before the order"):
   - Each VBUS laser via of J1 is on the board one time.
   - No two laser vias of one net are closer than 0.32 mm.
   - The +3V3 fill on L6 has no island and no neck below 0.30 mm.
   - The board file and the job file have the stack-up and ENIG.

   [pcb.md](pcb.md), "Order remarks for PCBWay",
   has the remarks for the order. The router routes all 168 nets, and the
   KiCad DRC has no violation and no unconnected item. Still open: the
   SOT815-1 pad sizes (a check in a browser).
5. Do an independent review before the order. Use separate reviews of the
   schematic, the power, the footprints and the fab files. A second
   reviewer checks each problem that a review finds.
   Status (10 November 2026): the review found 16 possible problems. Two
   reviewers checked each problem. They confirmed these:
   - BLOCKER: the footprint of the socket pins (`socket_pins()` in
     `make_fp.py`) has the pins in clockwise order, seen from the top.
     A DIP has the pins in counterclockwise order. Thus each Z80 signal
     goes to the wrong pin of the host socket. The fix swaps the two pin
     rows. Then the pin swap, the placement and the routing must be done
     again. Fixed on 10 November 2026: pin 1 is at the bottom left at the
     J1 end, and the pins go counterclockwise. A check of all 40 pads found
     the correct Z80 signal on each pad. [pcb.md](pcb.md), "History: the
     mirrored pin numbers", gives the details.
   - The order remark about filled vias in pads said "BGA pads" only.
     Fixed in [pcb.md](pcb.md), "Order remarks for PCBWay", remark 2.

   After the fix, do this review again.

   Second review (10 November 2026), on the corrected board: no blocker.
   - A check of each Z80 signal found the correct path from the socket
     pin through one translator to the FPGA ball, the LPF and the port of
     `z80r_top.sv` (38 signals, +5V on pin 11, GND on pin 29). The
     translator directions, the OE nets and the IO types agree.
   - The ERC has only the 12 known warnings. The schematic and the board
     have the same nets. Each power pin of a translator has a capacitor
     within 1.3 mm.
   - Fixed: the order remarks now give 52 through vias (not 54), and
     remark 11 gives the pin 1 position of each IC with no silkscreen
     mark.
   - Accepted: some 0201 parts and the pads of JP2 are up to 0.1 mm under
     the edge of the header body. Check the fit with a sample header.

   Third review (10 November 2026), after the fix of the DHVQFN24
   footprint: the larger translators filled the bottom side, and the
   placement program put many support parts far from their ICs:
   - The feedback divider of U19 (the 1.1 V core buck): 22 mm from the FB
     pin.
   - C46 (flash): 23 mm from U17. C47: 22 mm from X1.
   - The capacitors of U21: 13 to 16 mm from the LDO.
   - The capacitors of U3 and U4: 11 to 12 mm from their pins.

   On the board before the fix, these parts were within 1 to 3 mm. A fix
   of the placement is in work.
   Fixed (10 November 2026), with the decision of the owner: free space,
   strict limits for the supply parts.
   - The 10 uF and 22 uF capacitors on nets of 3.3 V or less are 0402
     (C15, C31, C53, C56, C57). The test pads can go to any free place.
   - All 86 supply parts are within their limits. On the board of 10
     November 2026, C13 and C14 are 1.9 mm from U16. On the board of the
     third round, C13 is 2.45 mm and C14 is 2.56 mm from U16.
   - Four other parts are farther than before: R39 and the test pads TP1
     to TP3. [pcb.md](pcb.md), "Placement of the support parts", has the
     lists.

   Check on the first boards: the output ripple of U18. The 22 uF 0402
   capacitor C53 has less capacitance at 3.3 V than a 0603 part.

   Fourth review (11 November 2026), with a different model (Claude
   Fable 5.2). The earlier reviews used the model that made the design.
   15 reviewers examined one area each: the socket pins, the translators,
   the FPGA balls, the power, the RP2354A and the USB-C port, the SRAM,
   the footprints, the nets of the schematic and the board, the fab
   files, the BOM, the gateware, the first start, the power states, the
   layout, and the PCBWay order. The reviewers used the board file and
   the data sheets of the manufacturers, not these documents. Two more
   reviewers tried to refute each blocker and each major problem.

   - BLOCKER, confirmed by the two reviewers: the net FLASH_CS_N is on
     ball R17 of U1. R17 is SN/CSN, the chip select input of the slave
     SPI mode. In the master SPI mode the ECP5 drives CSSPIN, ball U17,
     and U17 has no connection. R27 holds the chip select of the flash
     high. Thus the FPGA cannot load from the flash, and the module
     operates only with a JTAG load through the USB-C port. The Lattice
     pinout file and the OrangeCrab (the same package, flash chip select
     on U17) show the error. The check in `make_lpf.py` asked for the
     ball "SN/CSN", thus the earlier checks passed. The fix moves
     FLASH_CS_N to U17. Then the escape, the fan-out, the power routing
     and the signal routing must run again.
     Fixed (11 November 2026): FLASH_CS_N is on ball U17, and R17 has no
     connection. The router routes all nets, and the KiCad DRC has no
     violation and no unconnected item. [pcb.md](pcb.md), "Checks of the
     final board (11 November 2026)", gives the details.
   - Not checked: the SRAM ball map of the IS61WV20488FBLL. No reviewer
     could get the ISSI data sheet (the web sites refuse automatic
     access). One reader put the map in [sram.md](sram.md) on
     10 November 2026. Before the order, compare all 48 balls with page 2
     of the data sheet in a browser. Make sure that the drawing is a top
     view and that the -10BLI has one chip select (ball A6 not
     connected).
   - Confirm with PCBWay before the payment: 521 laser vias (V2, L2-L3
     and L6-L7) have a 0.10 mm hole through 0.116 mm prepreg. That is
     1.16:1, and the ring is 0.06 mm. The HDI page of PCBWay gives about
     0.75:1. The order remark lets PCBWay change the materials, thus the
     remark must keep the thickness of these two layers.
     Since the second round of 11 November 2026 the board had 540 of
     these vias (270 + 270). Since the third round the board has 551 of
     them (279 + 272). The question to PCBWay is the same.
   - 18 through vias (0.15 mm hole) are in SMD pads. Eight of these pads
     are pads of 0201 parts (C79, R3, R4, R37, R40, R43, R44, R46). The
     order remarks ask for a fill only in the laser vias, and PCBWay
     plugs holes of 0.20 mm to 0.40 mm only. The fix: the router keeps
     the through vias out of the small pads, and a remark gives the
     through vias that stay in large pads.
     Fixed (11 November 2026): the board has 52 through vias. 5 are in
     pads, all in large pads (D1, TP3, TP4, X2). Remark 4 of
     [pcb.md](pcb.md), "Order remarks for PCBWay", gives them.
     Since the second round of 11 November 2026, 6 of the 52 through
     vias are in pads (D1 pad 1 and pad 3, TP2, TP3, TP4, X2 pad 3).
     Since the third round, 2 of the 51 through vias are in pads: TP3
     and TP4, test pads that have no solder paste. No through-via hole is
     closer than 0.2 mm to a solder paste aperture or closer than
     0.18 mm to the copper of an SMD pad.
   - L4 (the inductor of the RP2354A core regulator) has a polarity dot,
     but the board, the BOM and the order remarks did not give its
     direction. The RP2350 data sheet asks for a correct direction. The
     fix: a BOM note and an order remark.
     Fixed (11 November 2026): the BOM line of L4 and remark 12 say that
     the end with the dot goes to pad 1 (VREG_LX). The data sheet of
     the Abracon part (Rev. A, 9/13/2024, page 4) was read after the
     third round: the current flows in at the dot end, and the footprint
     agrees. Compare the first board with the dot.
     Since the third round, the footprint of L4 has a dot on the
     silkscreen above pad 1 (pad 1 at 10.65, 8.00). See the open items
     of the third round below.
   - C79 (the dVdT capacitor of the eFuse U22) had a rating of 6.3 V.
     The TPS25947 data sheet asks for VIN + 5 V. The fix: a 25 V part in
     the BOM.
     Fixed (11 November 2026): the BOM has C79 as a 25 V part.
   - U1, U5 and U22 have no pin 1 mark on the silkscreen. The fix: a dot
     at the A1 corner of U1 and U5 and beside pin 1 of U22.
     Fixed (11 November 2026): the three dots are on the top silkscreen.

   Smaller items, to check on the first boards or to decide:
   - The inductor L4 and the output capacitor of the RP2354A core
     regulator are on the side opposite to U2, about 7 mm from the pins.
     The RP2350 data sheet asks for a short loop on the same side.
     Not done (11 November 2026, second round): two placement tests
     with shorter limits found no nearer place. L4 is 3.90 mm from U2
     pin 48, and C62 to C64 are 5.17 mm to 7.20 mm from the pin.
     [pcb.md](pcb.md#second-round-of-11-november-2026) gives the two
     tests. Measure the ripple of the core supply on the first boards.
     Since the third round L4 is 4.01 mm from pin 48, because the pad 1
     of the new footprint is 0.12 mm farther out. C62 to C64 did not
     change.
   - The pin diameters of the header P1 (0.50 mm and 0.60 mm) come from
     no data sheet that a reviewer could read. Measure a sample header.
   - The board has no fiducial marks, and the order remarks do not ask
     for panel rails.
   - The resistors and the capacitors have a specification and no part
     number in the BOM.
     Fixed (11 November 2026, second round): the `PASSIVE` table of
     `make_fab.py` gives a manufacturer part number for each resistor
     and capacitor line. Each of the 51 BOM lines has a part number.
     The line of the two LEDs has the part number of an example part. The
     BOM note lets PCBWay use an equivalent part. The two Nexperia part
     numbers have the reel codes (,118 and ,125).
     [pcb.md](pcb.md#part-numbers-of-the-passive-parts) gives the list
     and how each number was checked.
   - The pull-ups of the translator /OE nets go to +3V3. Thus the
     translators can be on for a short time while +3V3 rises.
   - The firmware does not set EFUSE_EN. Thus USB cannot supply the host
     (JP1) with the firmware of today. A firmware change corrects this.
     Fixed (11 November 2026, second round): `firmware/src/efuse.c`. The
     eFuse is off at reset. The host sets the eFuse on or off with the
     USB vendor request E0H and reads the state with E1H. The tool is
     `firmware/tools/efuse.py` (`status`, `on`, `off`). The firmware
     sets the eFuse off when EFUSE_FLT_N is low for 20 ms. The 213 host
     tests pass. Not tested on hardware. See [firmware.md](firmware.md)
     and [usb_power.md](usb_power.md).
   - The flash pins /WP and /HOLD have no pull-up resistors.
     Not necessary (11 November 2026, second round): the W25Q128JVPIQ
     has the QE bit set to 1, and the bit cannot change. Thus pins 3 and
     7 are IO2 and IO3, not /WP and /HOLD. The FPGA loads with one data
     line. The BOM line of U17 has the note "Use the -IQ type only".
   - `make_lpf.py --check` gives bank errors for some SRAM balls: the
     bank column of the table is old after the pin swap. All banks are
     at 3.3 V, thus the errors have no effect on the board.
     Fixed (11 November 2026, second round): `make_lpf.py` has the
     correct bank numbers. See [fpga_pinout.md](fpga_pinout.md).

   The review found these items correct: all 40 socket pins, all pads and
   directions of the six translators, the other balls of U1 (supply,
   GND, banks, the LPF against the board), the pins of the RP2354A, the
   channels and the default states of the isolators, and the nets of the
   schematic against the board. A new DRC and a new ERC gave no new
   error, and the fab files agreed with the board of that commit.

   Fifth review (11 November 2026), on the corrected board, with the
   same 15 areas and one more area: the new board against the board of
   the commit before. No blocker.
   - The placement is the same. Each pad has the same net as before,
     but ball R17 of U1 has no net and ball U17 has FLASH_CS_N.
   - A check that does not use the KiCad DRC found no two nets nearer
     than 0.089 mm, and each of the 179 nets is one piece.
   - The fab files agree with the board. The Gerber files have the three
     new dots at the correct corners.
   - Confirmed: the open solder jumpers JP1 and JP2 had solder paste on
     their pads, and the paste can close the 0.3 mm gap in the reflow
     oven. JP2 connects GND_USB to GND. Fixed: the pads of the jumper
     footprint have no paste (`jumper2()` in `make_fp.py`).
   - Fixed: the BOM has the part number 74LVC1G17GW (SOT353-1) for U16.
     Before, the part number had no package code.
   - Fixed: the assembly remark says that the y of the placement file is
     25.34 minus the y of the remark.

   Smaller items of the fifth review, to decide or to check on the first
   boards:
   - The pads of R34, R25, R9 and R11 and one pad of JP2 are 0.03 mm to
     0.17 mm under the edge of the header body, if the body is 2.54 mm
     wide. Measure a sample header.
     Fixed (11 November 2026, second round): the placement program keeps
     the pads of the bottom parts out of a strip that is 0.2 mm wider than
     the body (y 3.58 to 6.52 mm and y 18.82 to 21.76 mm). JP2 is on the
     top side, 0.2 mm farther in. The smallest distance from a pad of a
     bottom part (not a translator) to the strip of 2.54 mm is 0.295 mm,
     so each is 0.095 mm outside the widened strip. The six translators
     did not move: their pads are 0.145 mm (U11, U12, U14) and 0.155 mm
     (U10, U13, U15) from the strip of 2.54 mm, that is 0.055 mm and
     0.045 mm inside the widened strip. A board with the translators 0.1 mm
     farther in did not route (20 router variants left SRAM_A20 open).
     JP2 pad 2 is 0.30 mm from the pad of socket pin 40. Measure a sample
     header on the first boards. See
     [pcb.md](pcb.md#second-round-of-11-november-2026).
     Since the third round the smallest distance from a pad of a bottom
     part (not a translator) to the strip of 2.54 mm is 0.210 mm (C46,
     C51, C54, R34 and R47). That is 0.01 mm outside the widened strip.
     The translators did not move.
   - +5V goes from socket pin 11 to the two buck converters on 0.2 mm
     tracks of 18 um copper, with no plane. The +1V1 tracks from L2 to
     the VCC balls of U1 have about 90 milliohm.
     Fixed (11 November 2026): `power_route.py` has 0.4 mm for +5V, VBUS
     and +5V_EFUSE (were 0.2, 0.3 and 0.2 mm) and 0.5 mm for +1V1 (was
     0.25 mm). The track from socket pin 11 to the pads of the two buck
     converters is 19 mm to 22 mm long: 79 to 103 milliohm at 0.2 mm
     before, 38 to 42 milliohm at 0.4 mm now (0.96 milliohm per square at
     20 C). The +1V1 track from L2 to the four balls that the track graph
     reaches is 9 mm to 14 mm long: 26 to 38 milliohm at 0.25 mm before,
     14 to 20 milliohm at 0.5 mm now.
     Result of the third round (11 November 2026): the +5V trunk of
     0.6 mm from socket pin 11 to the buck converters has 43 to 51
     milliohm to U18 and 23 to 34 milliohm to U19 in the resistor network
     models (a model of a reviewer gave 50 to 60 milliohm for the second
     round). The +5V path to the VCCA pins of the translators is equal to
     the path of the second round (up to 132 milliohm at U14 pin 1). See
     [pcb.md](pcb.md#third-round-of-11-november-2026).
   - CFG0 and CFG2 have 10 kilohm pull-down resistors, and FLASH_CLK has
     no pull-up. The Lattice guide asks for lower values.
     Fixed (11 November 2026): R17 (CFG0) and R19 (CFG2) are 470 ohm. The
     worst case of the pull-up current of the pin is 150 uA. With 10 kilohm
     the pin has 1.5 V, which is above VIL (0.8 V), and with 470 ohm it
     has 0.07 V. The guide (FPGA-TN-02039, 4.6.1) asks for less than 500
     ohm. Not done (second round; R47 is done in the third round, see
     below): the 1 kilohm pull-up on FLASH_CLK (a new part that the
     guide recommends, but that the configuration does not need), and the
     optional values of R18, R20, R21 and R27 (4.7 kilohm).
     The pull-up on FLASH_CLK stayed open in the second round, for the
     owner to decide. The new part is a 0201 resistor of 1 kilohm at ball
     U16 of U1, and it needs a new placement run and a new routing run. The OrangeCrab
     has 1.5 kilohm and the ULX3S has 1.1 kilohm there. The ECP5 has an
     internal weak pull-up on the pin.
     Done (11 November 2026, third round): R47 (1 kilohm, 0201) is the
     pull-up of FLASH_CLK. R47 is on the bottom side at 21.10, 6.73 and
     is 2.04 mm from U17. Pad 1 is on +3V3 and pad 2 is on FLASH_CLK. R47
     is in the BOM line of the 1 kilohm resistors (R28, R29, R40, R47).
     FLASH_CLK is 14.98 mm long and has no through via.
   - No bitstream setting gives a fast SPI clock. With the default clock
     the 85F loads in 6 to 8 seconds. Set the clock and the compression
     in `ecppack`.
     Fixed (11 November 2026, second round): `gateware/top/Makefile` has
     `BITOPT = --compress --freq 38.8 --spimode fast-read`. The 85F
     image is 408529 bytes (1948588 bytes without compression). The
     calculated load time is 0.084 s (6.5 s before). The time is not
     measured: there is no board. See [fpga.md](fpga.md).
     Corrected (11 November 2026, verification): `BITOPT` is only for
     the file that goes into the flash U17. The emergency bitstream and
     `build/sram-85k.bit` (a JTAG load into the SRAM of the FPGA) use
     `SRAMOPT = --compress`. The time of 0.084 s is the data transfer
     only.
   - Done (11 November 2026): the 12 MHz oscillator X2 had no confirmed
     stock. The BOM has the SiT8008BI-73-33E-12.000000G (Mouser 292).
   - 0.089 mm tracks outside the BGA areas: see the open decision 6
     below. An earlier count was 130 tracks.
   - Z_A10, Z_A9 and Z_A12 go 11 mm to 14 mm along the gap between the
     GND and GND_USB planes.
     Not done (11 November 2026, second round): a test that moved the
     edge of the GND plane to 0.3 mm from the USB plane was prepared, but
     the board of the test was not routed.
   - Some through vias have the hole 0.03 mm to 0.08 mm from a small pad
     of the same net (for example Z_MREQ_N at U13 pad 9).
     Fixed (11 November 2026): `V4_PAD_KEEP` in `route_signals.py` is
     0.2 mm (was 0.1 mm). On the final board no through-via hole is less
     than 0.1 mm from a small pad. 6 through vias have the centre in a
     pad, all in pads of 0.8 mm or more (D1, X2 and the test pads TP2 to
     TP4). On the board of the third round the smallest distance from a
     through-via hole to a small pad is 0.175 mm (R40 pad 1, with the
     rectangle of the pad: 0.182 mm with the rounded corners), and 2
     through vias have the centre in a pad (TP3 and TP4).
   - The module has no mark for pin 1 of the socket on the silkscreen.
     Fixed (11 November 2026): the top silkscreen has a filled triangle
     west of the square pad of pin 1. All silkscreen lines are at least
     0.15 mm wide (were 0.10 mm and 0.12 mm on some footprints). There is
     no place for a notch at the J1 end.

   Verification of the second round (11 November 2026). An independent
   review of 8 areas found no blocker.

   One major problem, corrected:
   - The emergency bitstream had the SPI mode command (79 49) of
     `--spimode`. A JTAG load into the SRAM of the FPGA can stop with
     this command. Now the emergency bitstream uses `SRAMOPT`
     ([fpga.md](fpga.md), "Load time").

   Minor problems, corrected:
   - The firmware accepts the eFuse request E0H only in the exact form
     (`wValue` 0 or 1, `wIndex` 0, no data stage).
   - An on command while the eFuse is on gives no pulse on EFUSE_EN.
   - The fault check of the eFuse also runs in the safe mode
     ([firmware.md](firmware.md), "eFuse").
   - The BOM: the part number of the LEDs, RP2354A0A4 (SC1511-A4) for
     U2, a note for U4, and the text "25V" in the line of the 6.8 pF
     capacitors.

   Third board round (11 November 2026). The verification found these
   problems, and the third board round corrected them. The result is the
   board of step 3c ([pcb.md](pcb.md#third-round-of-11-november-2026)).
   The KiCad DRC has 0 violations and 0 unconnected items on this board,
   and `check_sch.py` passes.
   - Done: SW_3V3 and SW_1V1 are one track of 0.5 mm each on B.Cu, with
     no via. They went on inner layers through 4 microvias in the second
     round.
   - Done: C26 is 0.61 mm from ball N6 of U1, C78 is 1.51 mm from pin 16
     of U4, and C46 is 1.21 mm from pin 8 of U17. C76 is near U3.
   - Done: the V1 of JP2 pad 2 have their lands 0.14 mm inside the GND
     fill. The gap between the GND fill and the GND_USB fill is 0.500 mm.
   - Done: +1V1 goes through 7 buried vias (it was 2 in the second
     round).
   - Done: FLASH_CLK has the pull-up R47 (1 kilohm).
   - Done: the +3V3 trunk and the +5V trunk have tracks of 0.6 mm. The
     worst +3V3 path has 29 to 42 milliohm with the fill (two models),
     and the +5V path to U18 has 43 to 51 milliohm. pcb.md gives the
     models.
   - Done: no through-via hole is closer than 0.2 mm to a solder paste
     aperture or closer than 0.18 mm to the copper of an SMD pad. 2 through vias are in pads (the test pads TP3
     and TP4, with no paste).
   - Done: the second V1 of a pad with two hops is 0.35 mm from the first
     V1. The gap between the two lands is 0.13 mm.
   - Done: L4 has its own footprint with a silkscreen dot, and the paste
     of the centre pad of the DHVQFN24 is 50 % of the pad.
   - Not done: D2 and D3 on the top side. The program found no place for
     D3 on the top side. D2 is on the top side, and D3 is on the bottom
     side.

   Open items after the third round (owner decisions and known limits):
   - The DHVQFN24 centre pad (U10 to U15) has paste on 50 % of the pad
     area. The number 50 % is a general practice for a large exposed pad,
     not a number of Nexperia. The drawing SOT815-1 of Nexperia shows
     about 21 %. The second round had 17.6 %. The owner must decide the
     ratio (`solder_paste_margin_ratio` in `make_fp.py`, now -0.146).
   - L4 (Abracon AOTA-B201610S3R3-101-T, 3.3 uH, on VREG_LX to
     +1V1_USB). The data sheet is Rev. A, 9/13/2024. Result of the
     comparison with the footprint: acceptable with note. No change of
     the footprint is necessary.
     - The data sheet gives a body of 2.00 x 1.60 x 1.00 mm maximum (the
       tolerance of length and width is 0.20 mm) and 2 terminals of 0.60
       mm (tolerance 0.20 mm) on the bottom face. The recommended land
       is 2 pads of 1.00 x 1.60 mm with a gap of 1.00 mm (pitch 2.0 mm).
       The data sheet gives no tolerance for the land.
     - The footprint has 2 pads of 0.8 x 1.6 mm at +-0.85 mm (pitch 1.7
       mm, gap 0.9 mm). The pad is 0.2 mm narrower, and the pitch is 0.3
       mm smaller. The pad area is 80 percent of the area in the data
       sheet. The narrow pads are deliberate, because C67 and C75 are
       near (see `make_fp.py`).
     - The terminal is on the copper at each corner of the tolerance. The
       smallest outer fillet is 0.15 mm (body length 2.2 mm, terminal
       0.4 mm). The smallest overlap is 0.45 mm of a terminal of 0.8 mm
       (56 percent; body length 1.8 mm, terminal 0.8 mm), and the
       terminal then sticks out 0.35 mm over the gap. At the nominal size
       the overlap is 0.55 mm of 0.60 mm (92 percent) with a fillet of
       0.25 mm. The layout has no risk of a bridge between the pads.
     - Polarity: the part has a white ink dot on the top face at one end.
       The current flows in at the dot end, so the dot end is the input
       end. In this circuit the input end is VREG_LX. Pad 1 is the dot
       end and is on VREG_LX. The silkscreen dot is at 10.65, 6.80 and
       the fab dot is at 10.5, 7.5, both at the end of pad 1. The tape
       page of the data sheet shows the electrode mark at the upper left
       of the first pocket (bottom view); this agrees, but the data
       sheet gives no rotation angle.
     - The CPL line is `L4,9.8,17.34,Bottom,180`. The position agrees
       with the board (Y = 25.34 - 8.0). The 180 degree value depends on
       the convention of the assembler for the bottom side. The data
       sheet cannot confirm this value. Check the dot of L4 on the first
       assembled board.
     - A part that is turned by 180 degrees has the same L, DCR and
       saturation current. Only the winding direction against the switch
       node changes. This is a quality item (noise and EMI), not a
       failure of the function.
   - The Lattice guide FPGA-TN-02039 has more pull-ups than the board
     has: 4.7 kilohm on CSSPIN and 10 kilohm on D0 to D3. The board has a
     10 kilohm pull-up on FLASH_CS_N (R27) and no pull-up on the flash
     data balls. The owner must decide if the board needs them.
   - U1 ball D12 (VCCIO) lost its short link to C34 in the third round.
     The resistance to the +3V3 supply is about 55 to 60 milliohm, and the
     path of the decoupling capacitor is longer. Accepted: D12 takes
     little current.
   - U18 pin 5 (VIN) and C52 are on a leg of 0.3 mm that is 6.4 mm long
     on L6. The strict clearance check does not permit a wider leg. The
     rise of temperature is about 15 C at 0.4 A of 3.3 V load, and the
     leg has no margin above about 0.6 A. Accepted. The 3.3 V load is not
     measured. Measure it on the first board.
   - USB_DP and USB_DM are on different inner layers (DP 5.15 mm on L4,
     DM 7.21 mm on L5). The length is 9.85 mm and 9.03 mm. The USB link is
     full speed only (12 Mbit/s), and no coupled pair is necessary.
     Accepted.
   - The netlist of the schematic puts the 11 NC pins of U5 on one net
     name. The board gives each pin its own net, thus the fab files are
     correct. If someone runs "Update PCB from Schematic" in KiCad, the 11
     pads join one net, and KiCad shows 10 unconnected items. The
     correction is a schematic change: give each NC pin its own no-connect
     flag, or make the pin type "no_connect", in `make_sch.py`.
   - `power_route.py` does not record a failed trunk leg as a failure.
     The program prints "no route", continues, and `fails` stays 0. All 21
     trunk legs routed on this board. A failed leg makes a trunk with a
     missing wide leg and no message.
   - The silkscreen of U3 is over the pads of C72 (2 items with the DRC
     check "silkscreen over copper" on). The second round has these 2
     items and one more (U19 over R34). PCBWay clips the silkscreen at
     the mask openings, thus no action is necessary.
   - The +3V3 fill on L6 has 2 pieces (572.7 mm2 and 69.6 mm2). The trunk
     copper joins them, not the fill. 4 of 73 +3V3 vias that go to L6
     have no fill.
   - D3 is on the bottom side. The host socket hides D3 when the module
     is in the socket. D2 is on the top side.
   - C46 is 1.21 mm from pin 8 of U17. The header strip rule and the
     courtyard of U3 limit the place of C46. No nearer place exists.
   - The signal copper is longer than in the second round: 2757.7 mm
     against 2623.4 mm. SRAM_CE_N is 38.99 mm, LED1_A is 38.32 mm and
     AOE_N is 34.60 mm. The longest of these tracks has a delay of about
     0.26 ns. Check the margin in `docs/bus_timing.md` before the order, if
     you need a margin figure.
   - The +5V path to the VCCA pins of the translators is not better
     than in the second round (up to 132 milliohm at U14 pin 1). These
     pins take little current.
   - A small change of a router value can leave nets open. The final
     board needs `HIST_ADD` 1.7 and 60 iterations. If you change the
     placement or the escape, run the variants again.

   Open for the owner:
   - The order of 5 boards is in the PCBWay cart (12 November 2026,
     PCBWay date), with the files of the third round. The status is
     "Subject to audit". The order is not paid. Read the answer of the
     PCBWay review before the payment. See [pcb.md](pcb.md), "Order
     remarks for PCBWay".
   - Open decisions before the order (the same list as in
     [pcb.md](pcb.md), "Order remarks for PCBWay"):
     1. Done: the X-ray quantity is 5 boards, the quantity of the
        first order.
     2. Done: the form field of unique parts gets 45.
     3. Done: the form field has the name "Finished copper". Thus
        "1 oz" is the finished copper.
     4. Done: the 4 statements about the PCBWay web pages are correct
        (read again on 11 November 2026).
     5. The medium-difficulty items: the 0.15 mm drill, the 0.089 mm
        track and space and the 0.06 mm laser ring. The PCBWay review
        can add cost for these items.
     6. 0.089 mm tracks outside the BGA areas. On the board of the third
        round, 237 tracks of 0.089 mm have both ends outside the
        rectangles of the pads of U1 and U5 plus 2.0 mm (243 on the
        board of the second round, with the same method). All 237 are on
        L2 and L7. PCBWay lists 3.5/3.5 mil for BGA areas only. The form
        text gives 0.089 mm for the board.
   - Done (third round): the order remark now says "Fill and cap ALL V1
     laser vias with copper, also those at or beside a pad edge". The
     older text "Fill each V1 in a pad" can mean "only the vias that are
     fully in a pad". 20 V1 holes straddle a pad edge on the board of
     the third round (21 if the tangent hole of U2 pin 24 counts).
   - Done (third round): no through via has an open hole in a pad with
     solder paste. In the second round D1 pad 1, D1 pad 3 and X2 pad 3
     had one.
     The 2 through vias in the test pads TP3 and TP4 have open holes, and
     the order text says so.
   - The pads of the translators are 0.145 mm from the strip of the
     header body. Push each header strip outward before you solder the
     header, and measure a sample header. The pads of other bottom parts
     are 0.210 mm or more from the strip.
   - Done (11 November 2026): the Si8642EA-B-IU (U4) has no stock. The
     BOM has the Si8642EB-B-IU (Mouser 1,077). The fit check shows the
     same pins, package and default state, and a rating of 2.5 kV. See
     [bom_stock.md](bom_stock.md).
   - Done (11 November 2026): the CL03B103KQ3NNNC (10 nF, 6.3 V) has a
     long lead time. The BOM has the 10 V type CL03B103KP3NNNC (LCSC
     67,250).
   - Done: the number of unique parts in the PCBWay form is 45
     ([cost.md](cost.md), "Assembly").
6. Update the totals in [cost.md](cost.md).
   Status (10 November 2026): the parts total and the summary have the
   SRAM, with a price range. Do the item again when the owner selects the
   SRAM part and the 8-layer PCB quote is available.
   Status (10 November 2026): the SRAM part is selected, and the parts
   total has the IS61 ($113.39 a board on that date, $113.28 since
   29 November 2026 without the inductor L3). Only the 8-layer PCB quote
   is still open.
   Done (10 November 2026): the summary has the 8-layer quote for
   5 boards: PCB $851.73, assembly $141.75, about $312 a board. The
   50-board PCB line is still the 6-layer quote.
   Done (10 November 2026): the 50-board quote is in: PCB $975.27,
   assembly $724.72, about $143 a board.
7. Get the PCBWay quote and order the boards: 52.4 × 25.34 mm, 8 layers,
   HDI 1+1+4+1+1, 1.2 mm thick, with the files in `hardware/pcb/fab/`.
   The owner of the project sends the quote form and the order.
   Status (10 November 2026): the online quote is done (cost.md). The
   form settings and the short remarks are in pcb.md, "Order remarks for
   PCBWay". The top silkscreen now has the URL of the repository, the
   version "V0" and the licence. Still open: upload the files, the
   PCBWay review and the order.

## Z80 control of the extra hardware

Requirement: Z80 code can control all hardware that a real Z80 does not
have. A Z80 program can use each extra part, or remove each extra part.
With all extra parts removed, the module operates as a plain Z80 on the
bus.

The extra hardware:

- The internal ROM and RAM: the overlay pages of memory mode 1, the
  banked ROM and RAM of memory mode 2 (the SRAM), and the boot copy
  ([memory.md](memory.md)).
- The console ACIA and the console port of the USB-C connector
  ([console.md](console.md)).
- The debug port and the loader on the USB-C connector
  ([debugger.md](debugger.md), [loader.md](loader.md)).

Now the FPGA configuration and the settings in the flash select these
parts. Z80 code cannot change them.

1. Design a control register, for example an I/O port. Decide these
   items:
   - The port address. Find a method to move the port address, so that
     the port does not clash with the I/O of the host system.
   - A lock, for example a write sequence, so that a stray write does not
     remove a part.
   - The state after a reset. The settings in the flash give this state.
   - What a removed part does. A removed part does not answer at its
     addresses, and the cycle goes to the bus, as on a real Z80.
   - Whether Z80 code can remove the control register until the next
     reset, so that the I/O map is the same as on a real Z80.
   - Recovery. The USB side must always have access to the debug port
     ([recovery.md](recovery.md)). Thus Z80 code must not remove the
     debug port for the USB side, or a power cycle must restore the debug
     port.
2. Write the design in the docs, and add a requirement to
   [requirements.md](requirements.md).
3. Add the gateware and the tests (the test benches and the cosim).

Done (10 November 2026): [z80_control.md](z80_control.md) gives the
design, and `gateware/bus/z80r_ctl.sv` is the control port. All test
benches pass (31 in `gateware/bus`, the SRAM and the debug benches, and
the firmware host test). An independent review found no defect that stops
the merge. Open items:

- The default port is EEH. Check that EEH is free on the target systems.
- Z80 code can remove the debug unit, because the requirement asks for
  that. Then only /CORE_RESET (with a bus clock) or a power cycle restores
  the debug unit. Flag bit 5 of the flash header (`--dbg-locked`) keeps
  the debug unit on.
- No check stops a build with `CTL_BASE` equal to the port of the ACIA.
- Test /CORE_RESET from the firmware (SEND_BREAK) on the real board.
- The mean bus clock of the 85F build went from 17.8 MHz to 17.2 MHz.
  With the new pin assignment of the socket fix, the mean is 17.6 MHz.

## After the order

These items do not stop the order of the boards:

- Firmware: the pull-up on GPIO 13 for EFUSE_FLT_N. Done (10 November
  2026).
- Firmware and gateware: the safe mode and the A/B firmware images with
  "try before you buy" ([recovery.md](recovery.md)). The firmware is done
  (10 November 2026, 194 host test checks). Still to do: the emergency
  bitstream for the flash partition `safe_bitstream`. Also test the safe
  mode and an A/B update on the real board. The emergency
  bitstream is done (10 November 2026, [safe_bitstream.md](safe_bitstream.md)):
  `make safe` in `gateware/top` makes the images for the 85F (281892
  bytes) and the 12F. Since 11 November 2026 the bitstream of the 85F
  is 281896 bytes. Also, a check of the routed pads makes sure that
  the bus pins float or stay high. Still to do: the tests on the real
  board.
- Gateware: the bus clock is 16.7 MHz. The target is 20 MHz. After the
  Z80 control port and the new pin assignment (10 November 2026), the mean
  of five seeds is 17.6 MHz.
  A patch to the z80fpga core (`gateware/top/z80fpga-wait-hold.patch`)
  gives a mean of 20.5 MHz and a minimum of 19.7 MHz (memory mode 2: mean
  25.7 MHz). The patch is not applied, because z80fpga is a different
  repository. Before you apply the patch there, run the full z80fpga tests
  (`make test-full`, `test-debug` and the RomWBW build).
  [bus_timing.md](bus_timing.md), "The /WAIT path and 20 MHz", gives the
  details.
- Hardware test: the SRAM pin timing on the real board.

## First load of a new board

The procedure moved to [recovery.md](recovery.md), "First load of a new
board" (11 steps, published on the web site).

Write the result of each step here when the first board is done.

## Share the board on PCBWay (after the boards work)

The owner wants to share the board with the PCBWay "Share&Sell" function
after the test of the boards. A new order is not necessary. These facts
come from the page "Shared Projects" of the PCBWay account (read on
12 November 2026):

- The "Share&Sell" button is under "Product files" on the order
  management page. The button belongs to the order. Thus the button of
  the paid order stays there after the delivery.
- A click on "Share&Sell" opens a page for the shared project. The files
  are not open to other persons until the owner clicks "Start Sharing".
- The owner can stop the sharing at any time.
- When a different person orders the board, PCBWay gives 10 % of the PCB
  cost to the owner as account balance. PCBWay gives the commission when
  that order has the status "Delivery".
- PCBWay says that the function is for open source hardware projects.

Do these steps:

1. Test the boards of the first order.
2. Click "Share&Sell" on the delivered order. Do not click "Start
   Sharing" yet.
3. Determine if the shared project includes the BOM and the assembly
   item, or only the Gerber files. The page "Shared Projects" speaks only
   of the PCB cost.
4. Determine if the shared project keeps the two request texts of the
   order form ([pcb.md](pcb.md), "Order remarks for PCBWay"). Without
   the stack-up and via-fill requests, a buyer gets a wrong board. If the
   shared project does not keep the texts, put them in the description
   of the shared project.
5. Check the stock of each BOM line again ([bom_stock.md](bom_stock.md)),
   because stock changes.
6. Click "Start Sharing".
