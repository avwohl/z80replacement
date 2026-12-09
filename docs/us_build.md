# Build in the USA

## Purpose

On 10 December 2026 (PCBWay date), the PCBWay checkout of the order of
2 boards gave $1,598.42. The cart was $1,070.89. The US import duty and
tax was $441.42 of the difference ([cost.md](cost.md), "Delivered cost
in the USA"). The owner did not pay, and asked for a search of
companies in the USA that make and assemble boards of this type.

This file gives the US duty rules of December 2026. It also gives the
part of the duty that a build in the USA can remove, and the companies
that can possibly make the board. Two research agents read public web
pages on 9 December 2026. Nobody sent a quote request, made an account or sent
a file. The agents read some pages only through search results, and
this file marks these facts as "not confirmed". Before a decision, get
a quote and ask a customs broker.

## Why the duty is $441.42

The board and the assembly are from China. On 9 December 2026, these
US duties applied to goods from China:

- MFN rate (normal duty): 0% for a bare PCB (HTS 8534). The rate for an
  assembled board depends on its HTS code. The agents found no
  confirmed code for this module.
- Section 301 duty on goods from China (since 2018): 25% on HTS 8534
  and on most electronic goods.
- Section 301 forced-labor duty, from 24 July 2026: 12.5% for China
  (91 FR 47318, 28 July 2026). This duty adds to the other duties.

Two older tariffs are not in force. The Supreme Court stopped the IEEPA
tariffs on 20 February 2026. The Section 122 tariff ended on
24 July 2026.

The sum is 37.5%. 37.5% of $1,070.89 is $401.58. A formal entry also
pays the merchandise processing fee (MPF). The minimum MPF from
1 October 2026 is $34.58. $401.58 + $34.58 = $436.16, $5.26 less than
the checkout amount.

The repository has no explanation of the $5.26. Customs uses the price
of the goods without the shipping.

A courier can also collect the duty at the delivery (in place of the
PCBWay "DTP" service). The duty does not change. The courier adds its
own fee. The fees that the agents found were $12 to $31 or more. Thus
the DTP fee of $8.91 is not more than the courier fee.

Not in force: on 25 November 2026, USTR proposed an "excess capacity"
Section 301 action. For China, the proposal adds up to 20% more.
Comments close on 5 January 2027.

## What a build in the USA can remove

A PCB that a company makes in the USA has no import duty. Assembly in
the USA has no import duty. The parts are different: a distributor
pays the duty when it imports a part, and adds the tariff to the price
of the part. Mouser shows a note on each part with a tariff. For
example, the Mouser page of U5 gave "A tariff of 38% may be applied if
shipping to the United States" on 9 December 2026. A part from Taiwan,
Malaysia or the Philippines pays the forced-labor duty only (10% or
12.5%), not the 25%.

Thus a build in the USA removes at most the duty on the PCB and the
assembly: 37.5% × ($672.49 + $29.00) = $263.06, plus the MPF. Compare
the delivered US price of the PCB, the assembly and the parts with
$1,598.42 for 2 boards. Only a lower price makes the build in the USA
cost less than PCBWay.

A PCB from China that a US company assembles still pays the 37.5% duty
on the PCB. Some US companies buy the bare board in China or in other
countries. Before an order, get a written statement that the company
makes the PCB in its own plant in the USA.

## Other countries

Goods from Taiwan, Japan, Korea and the EU do not pay the China
Section 301 duty of 25%. They pay the forced-labor duty: 10% or 12.5%,
less the MFN rate. Goods from Canada and Mexico pay 10%. Goods that
agree with the USMCA rules pay no forced-labor duty. Not confirmed:
whether a bare PCB (HTS 8534) has an exemption in these countries.

The country of origin of a board is the country of the substantial
transformation. A PCB from China that a company assembles in a third
country can still be a board from China.

The agents found no confirmed US duty terms for these services:
Eurocircuits (EU), AISLER (Germany), Bittele and Candor (Canada).
JLCPCB sells with US duty paid, but its boards are from China.

## Companies in the USA

The board needs these items (from [pcb.md](pcb.md)):

- 8 layers, 1.2 mm, ENIG, 52.4 mm × 25.34 mm.
- HDI 1+1+4+1+1: two levels of staggered laser microvias (no stacked
  microvias) and buried mechanical vias from L3 to L6.
- About 1,550 laser vias of 0.10 mm with a 0.22 mm land. The fab fills
  the vias in the pads with copper and plates them over (VIPPO).
- Track and space of 0.089 mm (3.5 mil) on all layers.
- Turnkey assembly with the purchase of the parts, on both sides, with
  X-ray of the BGAs.
- A 285-ball csfBGA with a 0.5 mm pitch (U1), a 48-ball BGA with a
  0.75 mm pitch (U5) and 0201 passives.

No company publishes a price for a board of this type. The agents found
no price report from a customer. Each company must review the files
for the 1+1+4+1+1 stack-up and the VIPPO.

### The best three

1. **Sierra Circuits (ProtoExpress), Sunnyvale, California.** The
   company says that it makes and assembles the boards in its own plant
   in Sunnyvale. Its HDI page gives staggered and stacked microvias,
   buried vias, filled vias and via in pad. The laser drill is 5 mil
   (standard) and 4 mil (advanced). The 0.10 mm (3.9 mil) drill of
   this board is at the advanced limit, and the advanced tier can cost
   more. Track and space: 3.5 mil standard, 3 mil advanced. Assembly:
   turnkey (parts from Mouser, Digi-Key and Arrow), 0201, BGA to 0.35 mm
   pitch, 3D X-ray. Online quote: yes. Risk: VIPPO has no detail on the
   page.
   - <https://www.protoexpress.com/pcb/hdi-pcb-manufacturing-capabilities/>
   - <https://www.protoexpress.com/pcb-assembly>
   - Quote: <https://www.protoexpress.com/customer-portal/qta>
2. **AdvancedPCB (Advanced Circuits), Aurora, Colorado, and Maple
   Grove, Minnesota.** The capability page says that the company makes
   all boards in its US plants. The company also has an offshore
   division with partners in Asia. Thus the quote must say that the
   board is from the USA. Laser blind vias of 4 mil (standard) and
   3 mil (advanced), buried vias, copper-filled microvias. Not
   confirmed: staggered microvias on two levels, 3.5 mil HDI, 0201 and
   X-ray in the assembly.
   - <https://advancedpcb.com/en-us/resources/pcb-capabilities-and-expanded-capabilities>
3. **MacroFab, Houston, Texas.** The pages give HDI with blind, buried
   and copper-filled vias, via in pad filled and capped, and 3 mil track
   and space. The assembly has 01005 parts, BGA to 0.4 mm pitch and
   X-ray. The site has an instant quote. MacroFab uses partner factories in North America
   (some in Mexico). The factory of an HDI board is not known. Mexico
   origin pays 10%, or 0% with the USMCA rules.
   - <https://www.macrofab.com/pcba/>

### Other companies

- **Summit Interconnect and Royal Circuits (Hollister, California).**
  Strong HDI: laser microvias, blind and buried vias, via in pad,
  copper fill, sequential lamination. The company makes mostly
  production lots. Not confirmed: small lots, 0201 and X-ray.
  <https://www.summitinterconnect.com/capabilities/>
- **Bay Area Circuits (Fremont, California).** The company makes the
  boards in Fremont, unless the order says otherwise. Advanced HDI:
  laser microvias, buried vias, via fill. Not confirmed: the assembly
  items. <https://www.bayareacircuits.com/capabilities/>
- **ASC Sunstone Circuits (Mulino, Oregon) and Screaming Circuits
  (Oregon, assembly).** The plant added via fill in January 2026. Not
  confirmed: the HDI numbers for this board.
  <https://www.screamingcircuits.com/>

### Companies that do not fit

- **OSH Park:** 2, 4 and 6 layers only, no blind or buried vias, no
  assembly. <https://docs.oshpark.com/services/>
- **Tempo Automation:** closed (Chapter 7, 8 December 2023).
- **Epec, San Francisco Circuits, Rush PCB, Naprotek (NexLogic):** the
  pages do not say that the company makes the HDI board in the USA.
  Epec and San Francisco Circuits use partner plants, some in Asia.

## Next steps

1. The owner asks Sierra Circuits, AdvancedPCB and MacroFab for a
   quote: 2 and 5 boards, PCB, parts and assembly. The script
   `hardware/pcb/make_quote_zip.py` makes the ZIP for the request:
   the Gerber and drill files, the BOM, the placement file and a
   readme. The state on 9 December 2026:
    - Sierra Circuits: the Custom Quote form
      (<https://www.protoexpress.com/customer-portal/custom-quote>),
      with the ZIP. No account is necessary. The form is filled in. The
      owner must answer one question and do the reCAPTCHA, then send
      the form.
    - AdvancedPCB: sent on 9 December 2026 with the contact form
      (<https://www.advancedpcb.com/en-us/contact-us/>). The form has
      no file upload. The quote tool (my4pcb.com) needs an account.
      The message asks where to send the ZIP.
    - MacroFab: sent on 9 December 2026 with the RFQ form
      (<https://factory.macrofab.com/purchasing/rfq>), with the ZIP.
      The RFQ made a MacroFab user for the e-mail address of the owner.
      MacroFab says that its sales team replies in one business day.
2. Each request asks three questions:
    - Is the bare board made in your own plant in the USA?
    - Is 1+1+4+1+1 with staggered 0.10 mm microvias and VIPPO in your
      standard process?
    - What is the delivered price for 2 and for 5 assembled boards?
3. Compare each quote with the PCBWay checkout: $1,598.42 for 2 boards
   delivered.

## Sources

The research agents read these pages on 9 December 2026:

- [USTR: forced-labor Section 301 action, July 2026](https://www.ustr.gov/about/policy-offices/press-office/press-releases/2026/july/ustr-takes-action-forced-labor-section-301-investigations)
- [Federal Register 2026-15181, 91 FR 47318](https://www.federalregister.gov/documents/2026/07/28/2026-15181/notice-of-actions-in-section-301-investigations-of-acts-policies-and-practices-of-various-economies) (not read: the page blocked the agent)
- [Zonos: Section 301 forced labor](https://zonos.com/docs/guides/country-guides/united-states/section-301-forced-labor)
- [EY: Section 122 tariffs expire](https://taxnews.ey.com/news/2026-1603-ustr-takes-final-action-imposing-tariffs-on-60-trading-partners-as-section-122-tariffs-expire)
- [Greenberg Traurig: forced-labor Section 301 tariffs](https://www.gtlaw.com/en/insights/2026/7/ustr-imposes-new-section-301-forced-labor-tariffs-on-imports-from-60-economies)
- [Thomson Reuters: Section 301 China exclusions extended to 2027](https://www.thomsonreuters.com/en-us/help/onesource-global-trade/regulatory-insights/2026/november-9th/ustr-extends-section-301-china-exclusions-2027)
- [Federal Register: suspension of the de minimis exemption](https://www.federalregister.gov/documents/2026/06/24/2026-12670/indefinite-suspension-of-the-de-minimis-exemption-for-merchandise-arriving-through-all-modes-other)
- [Expeditors: CBP fee changes](https://info.expeditors.com/newsflash/cbp-announces-fee-changes-for-fiscal-year-2026)
- [UPS: import fees](https://www.ups.com/us/en/shipping/international-shipping/import-fees)
- [Mouser: Section 301 tariff updates](https://www.mouser.com/section-301-tariff-updates/)
- [ProtoExpress: PCB manufacturing capabilities](https://www.protoexpress.com/pcb-manufacturing-capabilities/)
- [AdvancedPCB: global services](https://www.advancedpcb.com/en-us/services/global-services/)
- [MacroFab: prototyping in the USA](https://www.macrofab.com/blog/usa-prototyping-pcbas/)
