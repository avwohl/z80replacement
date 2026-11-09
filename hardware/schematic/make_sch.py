#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""Write the schematic of the full version (KiCad 10) from the circuit model
below.

    python make_sch.py            write z80r.kicad_pro, z80r.kicad_sch and
                                  the five sheets, and model.json (the pins
                                  and nets, for check_sch.py)

Each pin of each part gets a global label with the name of its net at its
connection point, or a power symbol for a supply, or a no-connect flag.  So
the connections come from the labels, not from drawn wires.  The model takes
the FPGA balls from gateware/top/make_lpf.py and the RP2354A GPIOs from
docs/board_pins.md (the GPIO table is in this file, and check_sch.py
compares it with the doc).

Part values that come from a calculation (the feedback dividers, the current
limit of the eFuse) have the calculation in a comment.  docs/schematic.md
lists the values that a person must check against the data sheets.
"""
import json
import os
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "gateware", "top"))
import kisexp as S  # noqa: E402
import kilib  # noqa: E402
import make_lpf  # noqa: E402

PROJECT = "z80r"
ZLIB = os.path.join(HERE, "z80r.kicad_sym")
POWER = {"+5V", "+3V3", "+2V5", "+1V1", "+1V35", "VREF_DDR", "DDR_VDD", "DDR_VDDQ", "VBUS", "+3V3_USB",
         "+1V1_USB", "+5V_EFUSE", "GND", "GND_USB"}
NC = None

# footprints of the passive parts: 0201 for the resistors and the small
# capacitors (the board is 17.34 mm wide and has parts on both sides; 0201
# also fits between the vias under the 0.5 mm BGA), 0402 for a capacitor on
# VBUS (a higher voltage rating), 0603 for the bulk capacitors
FP_R = "Resistor_SMD:R_0201_0603Metric"
FP_C = "Capacitor_SMD:C_0201_0603Metric"
FP_C_HV = "Capacitor_SMD:C_0402_1005Metric"
FP_C_BIG = "Capacitor_SMD:C_0603_1608Metric"
FP_L = "Inductor_SMD:L_Murata_DFE201610P"   # 2016: the Murata DFE201610E and the Abracon AOTA-B201610
FP_LED = "LED_SMD:LED_0402_1005Metric"
FP_TP = "z80r:TestPoint_Pad_D0.8mm"
FP_JP = "z80r:SolderJumper-2_P0.9mm_Open_Pad0.6x1.0mm"


def net(sig):
    """make_lpf signal -> net name: a[0] -> A0, mreq_n -> MREQ_N."""
    return sig.upper().replace("[", "").replace("]", "")


class Part:
    def __init__(self, sheet, ref, lib, name, value, footprint, pins, desc=""):
        self.sheet, self.ref, self.lib, self.name = sheet, ref, lib, name
        self.value, self.footprint, self.pins, self.desc = value, footprint, pins, desc


class Model:
    # the references that the placement study and docs/cost.md fix
    FIXED = {"R1", "R2", "R3", "R4", "D1", "L1", "L2", "L3", "L4", "X1", "X2", "J1", "P1",
             "JP1", "JP2"}

    def __init__(self):
        self.parts = []
        self.count = {}

    def add(self, sheet, ref, lib, name, value, footprint, pins, desc=""):
        if any(p.ref == ref for p in self.parts):
            raise SystemExit("make_sch: two parts are %s" % ref)
        self.parts.append(Part(sheet, ref, lib, name, value, footprint, pins, desc))

    def auto(self, prefix):
        n = self.count.get(prefix, 0) + 1
        while (any(p.ref == "%s%d" % (prefix, n) for p in self.parts)
               or "%s%d" % (prefix, n) in self.FIXED):
            n += 1
        self.count[prefix] = n
        return "%s%d" % (prefix, n)

    def r(self, sheet, value, a, b, ref=None):
        self.add(sheet, ref or self.auto("R"), "Device", "R_Small", value, FP_R, {"1": a, "2": b})

    def c(self, sheet, value, a, b="GND"):
        fp = (FP_C_BIG if value in ("10uF", "22uF", "4.7uF") else
              FP_C_HV if "VBUS" in (a, b) else FP_C)
        self.add(sheet, self.auto("C"), "Device", "C_Small", value, fp, {"1": a, "2": b})

    def l(self, sheet, ref, value, a, b):
        self.add(sheet, ref, "Device", "L_Small", value, FP_L, {"1": a, "2": b})

    def tp(self, sheet, n):
        self.add(sheet, self.auto("TP"), "Connector", "TestPoint", n, FP_TP, {"1": n})


# --------------------------------------------------------------------- the model

def build():
    m = Model()

    # ================================================================ bus
    # P1: the 40 socket pins, numbered as the DIP-40 Z80
    dip = {1: "Z_A11", 2: "Z_A12", 3: "Z_A13", 4: "Z_A14", 5: "Z_A15", 6: "Z_CLK",
           7: "Z_D4", 8: "Z_D3", 9: "Z_D5", 10: "Z_D6", 11: "+5V", 12: "Z_D2",
           13: "Z_D7", 14: "Z_D0", 15: "Z_D1", 16: "Z_INT_N", 17: "Z_NMI_N",
           18: "Z_HALT_N", 19: "Z_MREQ_N", 20: "Z_IORQ_N", 21: "Z_RD_N", 22: "Z_WR_N",
           23: "Z_BUSAK_N", 24: "Z_WAIT_N", 25: "Z_BUSRQ_N", 26: "Z_RESET_N",
           27: "Z_M1_N", 28: "Z_RFSH_N", 29: "GND"}
    for i in range(11):
        dip[30 + i] = "Z_A%d" % i
    m.add("bus", "P1", "Connector_Generic", "Conn_02x20_Counter_Clockwise", "Z80 DIP-40",
          "z80r:Z80_DIP-40_SocketPins", {str(k): v for k, v in dip.items()},
          "The 40 pins that go into the Z80 socket")

    def lvc(ref, a, b, dir_, oe, desc):
        pins = {"1": "+5V", "2": dir_, "22": oe, "23": "+3V3", "24": "+3V3",
                "11": "GND", "12": "GND", "13": "GND", "25": "GND"}
        for i in range(8):
            pins[str(3 + i)] = a[i]
            pins[str(21 - i)] = b[i]
        m.add("bus", ref, "z80r", "74LVC4245A_DHVQFN24", "74LVC4245ABQ",
              "z80r:DHVQFN-24-1EP_3.5x5.5mm_P0.5mm", pins, desc)
        m.c("bus", "100nF", "+5V")
        m.c("bus", "100nF", "+3V3")

    # The order of the channels follows the order of the socket pins along
    # the board edge (hardware/pcb/pin_swap.py): the nets to the top edge
    # (pins 1 to 20) on the first channels, the nets to the bottom edge on
    # the last channels.  Thus the nets from the A side to P1 do not cross.
    lvc("U10", ["Z_A7", "Z_A6", "Z_A5", "Z_A4",
                "Z_A3", "Z_A2", "Z_A1", "Z_A0"],
        ["A7", "A6", "A5", "A4",
         "A3", "A2", "A1", "A0"],
        "ADIR", "AOE_N", "A0-A7")
    lvc("U11", ["Z_A15", "Z_A14", "Z_A13", "Z_A12",
                "Z_A11", "Z_A10", "Z_A9", "Z_A8"],
        ["A15", "A14", "A13", "A12",
         "A11", "A10", "A9", "A8"],
        "ADIR", "AOE_N", "A8-A15")
    lvc("U12", ["Z_D1", "Z_D0", "Z_D7", "Z_D2",
                "Z_D6", "Z_D5", "Z_D3", "Z_D4"],
        ["D1", "D0", "D7", "D2",
         "D6", "D5", "D3", "D4"],
        "DDIR", "DOE_N", "D0-D7")
    # the outputs: DIR low (B to A); the spare B inputs to GND
    lvc("U13", ["Z_IORQ_N", "Z_MREQ_N", NC, NC,
                NC, NC, "Z_WR_N", "Z_RD_N"],
        ["IORQ_N", "MREQ_N", "GND", "GND",
         "GND", "GND", "WR_N", "RD_N"],
        "GND", "COE_N", "/MREQ /IORQ /RD /WR")
    lvc("U14", ["Z_HALT_N", NC, NC, NC,
                NC, "Z_RFSH_N", "Z_M1_N", "Z_BUSAK_N"],
        ["HALT_N", "GND", "GND", "GND",
         "GND", "RFSH_N", "M1_N", "BUSAK_N"],
        "GND", "SOE_N", "/M1 /RFSH /HALT /BUSACK")
    # the inputs: DIR high (A to B), always on; the spare A inputs to GND
    lvc("U15", ["Z_NMI_N", "Z_INT_N", "GND", "GND",
                "GND", "Z_RESET_N", "Z_BUSRQ_N", "Z_WAIT_N"],
        ["NMI_N", "INT_N", NC, NC,
         NC, "RESET_N", "BUSRQ_N", "WAIT_N"],
        "+5V", "GND", "/RESET /WAIT /INT /NMI /BUSREQ")
    m.add("bus", "U16", "74xGxx", "74LVC1G17", "74LVC1G17", "Package_TO_SOT_SMD:SOT-353_SC-70-5",
          {"1": NC, "2": "Z_CLK", "3": "GND", "4": "CLK", "5": "+3V3"}, "CLK, Schmitt trigger")
    m.c("bus", "100nF", "+3V3")
    # /OE pull-ups: the translators stay off until the FPGA is configured
    for n in ("AOE_N", "DOE_N", "COE_N", "SOE_N"):
        m.r("bus", "10k", "+3V3", n)
    # bus-side pull-ups: the strobes stay high while U13 and U14 are off
    for n in ("Z_MREQ_N", "Z_IORQ_N", "Z_RD_N", "Z_WR_N", "Z_M1_N", "Z_RFSH_N",
              "Z_HALT_N", "Z_BUSAK_N"):
        m.r("bus", "10k", "+5V", n)
    m.c("bus", "22uF", "+5V")

    # ================================================================ FPGA
    balls = {}
    with open(os.path.join(HERE, "ecp5_csfbga285.csv")) as f:
        for line in f:
            if line.startswith("#") or line.startswith("ball,"):
                continue
            ball, func, bank, dual, diff = line.strip().split(",")
            balls[ball] = (func, bank, dual, diff)
    func_ball = {v[0]: k for k, v in balls.items()}
    fp = {}
    for sig, ball, bank, kind in make_lpf.PINS:
        if sig.startswith("ddr_"):
            continue                     # the DDR3L nets: below, with the pairs
        fp[ball] = net(sig)
    for sig, ball, bank, kind in make_lpf.PINS:
        if not sig.startswith("ddr_"):
            continue
        n = net(sig)
        fp[ball] = n
        if kind == "ddrd":               # the complement ball of the pair
            other = balls[ball][3].split("_OF_")[1]
            fp[func_ball[other]] = n.replace("_P", "_N")
    fp["J1"] = "VREF_DDR"                # VREF1_3: bank 3 has the SSTL inputs
    cfg = {"CCLK": "FLASH_CLK", "PROGRAMN": "PROGRAMN", "INITN": "INITN", "DONE": "DONE",
           "CFG_0": "CFG0", "CFG_1": "CFG1", "CFG_2": "CFG2",
           "TCK": "JTAG_TCK", "TMS": "JTAG_TMS", "TDI": "JTAG_TDI", "TDO": "JTAG_TDO",
           "VCC": "+1V1", "VCCAUX": "+2V5", "VCCIO0": "+3V3", "VCCIO1": "+3V3",
           "VCCIO2": "+3V3", "VCCIO7": "+3V3", "VCCIO8": "+3V3", "VCCIO3": "+1V35",
           "VCCIO6": "+1V35", "GND": "GND", "RESERVED": NC}
    for ball, (func, bank, dual, diff) in balls.items():
        if ball in fp:
            continue
        fp[ball] = cfg[func] if func in cfg else NC
    m.add("fpga", "U1", "z80r", "LFE5U-85F-6MG285C", "LFE5U-85F-6MG285C",
          "z80r:Lattice_csfBGA-285_10x10mm_P0.5mm", fp, "ECP5 FPGA")
    # decoupling, as on the OrangeCrab r0.2.1 (an LFE5U-25F in the same
    # package): pairs of 10 nF and 100 nF at the balls, 5 on VCC, 2 on
    # VCCAUX, 2 on the 1.35 V banks, 3 on the 3.3 V banks (5 banks here: 5),
    # and a bulk capacitor on each rail
    for n, pairs, bulk in (("+1V1", 5, "10uF"), ("+2V5", 2, "4.7uF"), ("+1V35", 2, "4.7uF"),
                           ("+3V3", 5, "10uF")):
        m.c("fpga", bulk, n)
        for _ in range(pairs):
            m.c("fpga", "10nF", n)
            m.c("fpga", "100nF", n)
    # configuration: master SPI (CFG[2:0] = 010), pull-ups on PROGRAMN, INITN, DONE
    m.r("fpga", "10k", "CFG0", "GND")
    m.r("fpga", "10k", "+3V3", "CFG1")
    m.r("fpga", "10k", "CFG2", "GND")
    for n in ("PROGRAMN", "INITN", "DONE"):
        m.r("fpga", "10k", "+3V3", n)
    m.tp("fpga", "PROGRAMN")
    # JTAG (TN1269, ECP5 hardware checklist): 4.7k pull-ups on TDI, TMS, TDO
    # and a 4.7k pull-down on TCK.  The JTAG balls take their supply from
    # VCCIO8 (TN1262): 3.3 V, as side 2 of the isolator.
    for n in ("JTAG_TDI", "JTAG_TMS", "JTAG_TDO"):
        m.r("fpga", "4.7k", "+3V3", n)
    m.r("fpga", "4.7k", "JTAG_TCK", "GND")
    # the configuration flash: the bitstream and the ROM images
    m.add("fpga", "U17", "Memory_Flash", "W25Q128JVP", "W25Q128JVPIQ",
          "Package_SON:WSON-8-1EP_6x5mm_P1.27mm_EP3.4x4.3mm",
          {"1": "FLASH_CS_N", "2": "FLASH_D1", "3": "FLASH_D2", "4": "GND", "5": "FLASH_D0",
           "6": "FLASH_CLK", "7": "FLASH_D3", "8": "+3V3", "9": "GND"}, "128 Mbit QSPI flash")
    m.r("fpga", "10k", "+3V3", "FLASH_CS_N")
    m.c("fpga", "100nF", "+3V3")
    # the 25 MHz oscillator
    m.add("fpga", "X1", "Oscillator", "SiT8008xx-7x-xxE", "SiT8008BI-72-33E-25.000000",
          "Oscillator:Oscillator_SMD_SiT_PQFN-4Pin_2.0x1.6mm",
          {"1": "+3V3", "2": "GND", "3": "CLK25", "4": "+3V3"}, "25 MHz")
    m.c("fpga", "100nF", "+3V3")
    # the two LEDs: on when the FPGA drives the ball high
    for i in range(2):
        mid = "LED%d_A" % i
        m.r("fpga", "1k", "LED%d" % i, mid)
        m.add("fpga", m.auto("D"), "Device", "LED_Small", "LED", FP_LED, {"1": "GND", "2": mid})

    # ================================================================ DDR3L
    ddr = {}
    sym = kilib.load("Memory_RAM", "MT41K256M16LY")
    for unit, num, name, kind, x, y, a in kilib.pins(sym):
        nm = name.replace("~{", "").replace("}", "").replace("V_{", "V").replace("_{", "")
        if nm.startswith("DQ") and nm[2:].isdigit():
            ddr[num] = "DDR_DQ%s" % nm[2:]
        elif nm == "VDD":
            ddr[num] = "DDR_VDD"
        elif nm == "VDDQ":
            ddr[num] = "DDR_VDDQ"
        elif nm in ("VSS", "VSSQ"):
            ddr[num] = "GND"
        elif nm in ("VREFDQ", "VREFCA"):
            ddr[num] = "VREF_DDR"
        elif nm == "NC" or num == "T7":          # T7 is A14: no A14 on a 2 Gbit part
            ddr[num] = NC
        else:
            ddr[num] = {
                "LDQS": "DDR_DQS_P0", "LDQS": "DDR_DQS_P0", "UDQS": "DDR_DQS_P1",
                "LDM": "DDR_DM0", "UDM": "DDR_DM1", "RAS": "DDR_RAS_N", "CAS": "DDR_CAS_N",
                "WE": "DDR_WE_N", "CS": "DDR_CS_N", "CK": "DDR_CLK_P", "CKE": "DDR_CKE",
                "ODT": "DDR_ODT", "RESET": "DDR_RESET_N", "ZQ": "DDR_ZQ", "BA0": "DDR_BA0",
                "BA1": "DDR_BA1", "BA2": "DDR_BA2", "A10/AP": "DDR_A10", "A12/BC": "DDR_A12",
            }.get(nm) or ("DDR_A%s" % nm[1:] if nm.startswith("A") and nm[1:].isdigit() else None)
            if name == "~{LDQS}":
                ddr[num] = "DDR_DQS_N0"
            elif name == "~{UDQS}":
                ddr[num] = "DDR_DQS_N1"
            elif name == "~{CK}":
                ddr[num] = "DDR_CLK_N"
            if ddr[num] is None:
                raise SystemExit("make_sch: DDR3L pin %s %s has no net" % (num, name))
    m.add("ddr", "U5", "Memory_RAM", "MT41K256M16TW", "IS43TR16128DL-125KBLI",
          "Package_BGA:Micron_FBGA-96_8x14mm_Layout9x16_P0.8mm", ddr,
          "DDR3L, 2 Gbit x16 (the 96-ball map of the MT41K256M16TW; A14 not connected)")
    m.r("ddr", "240 1%", "DDR_ZQ", "GND")
    m.r("ddr", "1k 1%", "+1V35", "VREF_DDR", ref="R1")
    m.r("ddr", "1k 1%", "VREF_DDR", "GND", ref="R2")
    m.c("ddr", "100nF", "VREF_DDR")
    m.c("ddr", "1uF", "VREF_DDR")
    m.r("ddr", "10k", "DDR_RESET_N", "GND")         # reset and CKE low at power-up
    m.r("ddr", "10k", "DDR_CKE", "GND")
    m.r("ddr", "51", "DDR_CLK_P", "DDR_CK_T")       # CK: 51 R each side to a capacitor
    m.r("ddr", "51", "DDR_CLK_N", "DDR_CK_T")
    m.c("ddr", "100nF", "DDR_CK_T")
    # VDD and VDDQ each through a 600 R ferrite bead from 1.35 V, with the
    # decoupling of the OrangeCrab r0.2.1: the bulk capacitors on the 1.35 V
    # side, 2 x 100 nF and 2 x 1 uF behind each bead
    m.add("ddr", m.auto("FB"), "Device", "FerriteBead_Small", "600R@100MHz",
          "Inductor_SMD:L_0603_1608Metric", {"1": "+1V35", "2": "DDR_VDD"}, "VDD of the DDR3L")
    m.add("ddr", m.auto("FB"), "Device", "FerriteBead_Small", "600R@100MHz",
          "Inductor_SMD:L_0603_1608Metric", {"1": "+1V35", "2": "DDR_VDDQ"}, "VDDQ of the DDR3L")
    for v, n in (("22uF", "+1V35"), ("22uF", "+1V35"), ("1uF", "+1V35"), ("1uF", "+1V35"),
                 ("100nF", "DDR_VDD"), ("100nF", "DDR_VDD"), ("1uF", "DDR_VDD"), ("1uF", "DDR_VDD"),
                 ("100nF", "DDR_VDDQ"), ("100nF", "DDR_VDDQ"), ("1uF", "DDR_VDDQ"), ("1uF", "DDR_VDDQ")):
        m.c("ddr", v, n)

    # ================================================================ power
    def buck(ref, lref, out, rtop, rbot, desc, couts=1):
        # TLV62569 (SLVSDG1C): VFB = 0.6 V, VOUT = 0.6 V * (1 + RTOP / RBOT),
        # RBOT at most 200k; 6.8 pF feed-forward across RTOP; output
        # capacitors from table 4 for 2.2 uH (2 x 22 uF below 1.2 V)
        sw, fb = "SW_" + out.lstrip("+"), "FB_" + out.lstrip("+")
        m.add("power", ref, "Regulator_Switching", "TLV62569DRL", "TLV62569DRLR",
              "Package_TO_SOT_SMD:SOT-563",
              {"1": fb, "2": "GND", "3": "+5V", "4": sw, "5": "+5V", "6": NC}, desc)
        m.l("power", lref, "2.2uH", sw, out)
        m.r("power", rtop, out, fb)
        m.r("power", rbot, fb, "GND")
        m.c("power", "6.8pF", out, fb)
        m.c("power", "10uF", "+5V")
        for _ in range(couts):
            m.c("power", "22uF", out)
    buck("U18", "L1", "+3V3", "453k", "100k", "3.3 V: 0.6 * (1 + 453/100) = 3.32 V")
    buck("U19", "L2", "+1V1", "100k", "120k", "1.1 V: 0.6 * (1 + 100/120) = 1.10 V", couts=2)
    buck("U20", "L3", "+1V35", "100k", "80.6k", "1.35 V: 0.6 * (1 + 100/80.6) = 1.344 V")
    m.add("power", "U21", "Regulator_Linear", "TLV75525PDRV", "TLV75525PDRVR",
          "Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm",
          {"1": "+2V5", "2": NC, "3": "GND", "4": "+3V3", "5": NC, "6": "+3V3", "7": "GND"},
          "2.5 V for VCCAUX")
    m.c("power", "1uF", "+3V3")
    m.c("power", "1uF", "+2V5")

    # ================================================================ USB side
    m.add("usb", "J1", "Connector", "USB_C_Receptacle_USB2.0_16P", "USB4105-GF-A",
          "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
          {"A1": "GND_USB", "A12": "GND_USB", "B1": "GND_USB", "B12": "GND_USB",
           "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS", "A5": "CC1", "B5": "CC2",
           "A6": "USB_DP_C", "B6": "USB_DP_C", "A7": "USB_DM_C", "B7": "USB_DM_C",
           "A8": NC, "B8": NC, "SH": "GND_USB"}, "USB-C")
    m.r("usb", "5.1k", "CC1", "GND_USB", ref="R3")
    m.r("usb", "5.1k", "CC2", "GND_USB", ref="R4")
    m.add("usb", "D1", "Power_Protection", "USBLC6-2SC6", "USBLC6-2SC6",
          "Package_TO_SOT_SMD:SOT-23-6",
          {"1": "USB_DP_C", "6": "USB_DP_C", "3": "USB_DM_C", "4": "USB_DM_C",
           "5": "VBUS", "2": "GND_USB"}, "USB ESD")
    m.r("usb", "27", "USB_DP_C", "USB_DP")
    m.r("usb", "27", "USB_DM_C", "USB_DM")
    m.add("usb", "U6", "Regulator_Linear", "TLV75533PDBV", "TLV75533PDBVR",
          "Package_TO_SOT_SMD:SOT-23-5",
          {"1": "VBUS", "2": "GND_USB", "3": "VBUS", "4": NC, "5": "+3V3_USB"}, "3.3 V, USB side")
    m.c("usb", "1uF", "VBUS", "GND_USB")
    m.c("usb", "1uF", "+3V3_USB", "GND_USB")
    # the RP2354A (docs/board_pins.md)
    gpio = {0: "JTAG_TCK_U", 1: "JTAG_TMS_U", 2: "JTAG_TDI_U", 3: "JTAG_TDO_U",
            8: "UART_TX_U", 9: "CORE_RST_N_U", 10: "DONE_U", 11: "UART_RX_U",
            12: "EFUSE_EN", 13: "EFUSE_FLT_N", 26: "CC1", 27: "CC2"}
    rp = {}
    sym = kilib.load("MCU_RaspberryPi", "RP2354A")
    for unit, num, name, kind, x, y, a in kilib.pins(sym):
        g = name.split("/")[0]
        if g.startswith("GPIO"):
            rp[num] = gpio.get(int(g[4:]), NC)
        else:
            rp[num] = {"IOVDD": "+3V3_USB", "DVDD": "+1V1_USB", "VREG_VIN": "+3V3_USB",
                       "VREG_AVDD": "VREG_AVDD", "VREG_LX": "VREG_LX", "VREG_FB": "+1V1_USB",
                       "VREG_PGND": "GND_USB", "ADC_AVDD": "+3V3_USB", "USB_OTP_VDD": "+3V3_USB",
                       "QSPI_IOVDD": "+3V3_USB", "GND": "GND_USB", "XIN": "CLK12", "XOUT": NC,
                       "RUN": "RUN", "SWCLK": "SWCLK", "SWDIO": "SWDIO", "USB_DP": "USB_DP",
                       "USB_DM": "USB_DM", "~{QSPI_SS}": "QSPI_SS"}.get(name, NC)
    m.add("usb", "U2", "MCU_RaspberryPi", "RP2354A", "RP2354A",
          "Package_DFN_QFN:QFN-60-1EP_7x7mm_P0.4mm_EP3.4x3.4mm", rp, "USB microcontroller")
    m.l("usb", "L4", "3.3uH", "VREG_LX", "+1V1_USB")
    m.r("usb", "33", "+3V3_USB", "VREG_AVDD")
    m.c("usb", "4.7uF", "VREG_AVDD", "GND_USB")
    m.c("usb", "4.7uF", "+3V3_USB", "GND_USB")
    m.c("usb", "4.7uF", "+1V1_USB", "GND_USB")
    for _ in range(6):
        m.c("usb", "100nF", "+3V3_USB", "GND_USB")
    for _ in range(3):
        m.c("usb", "100nF", "+1V1_USB", "GND_USB")
    m.r("usb", "10k", "+3V3_USB", "RUN")
    m.r("usb", "1k", "QSPI_SS", "BOOTSEL")
    for n in ("RUN", "SWCLK", "SWDIO"):
        m.tp("usb", n)
    # the BOOTSEL button, as on the Pico 2: held at power-up, the boot ROM
    # starts the USB boot loader; the firmware reads it at run time
    # (docs/recovery.md).  On the top side: the only side that is reachable
    # with the module in the socket.
    m.add("usb", "SW1", "Switch", "SW_Push", "C&K KXT311LHS",
          "Button_Switch_SMD:SW_SPST_CK_KXT3", {"1": "BOOTSEL", "2": "GND_USB"},
          "BOOTSEL and recovery button, 3.0 x 2.0 mm, top actuated")
    m.r("usb", "4.7k", "+3V3_USB", "UART_TX_U")       # high while the RP2354A boots
    m.r("usb", "4.7k", "+3V3_USB", "CORE_RST_N_U")
    m.add("usb", "X2", "Oscillator", "SiT8008xx-7x-xxE", "SiT8008BI-72-33E-12.000000",
          "Oscillator:Oscillator_SMD_SiT_PQFN-4Pin_2.0x1.6mm",
          {"1": "+3V3_USB", "2": "GND_USB", "3": "CLK12", "4": "+3V3_USB"}, "12 MHz")
    m.c("usb", "100nF", "+3V3_USB", "GND_USB")
    # the isolators (docs/board_pins.md)
    def iso(ref, name, value, a, b):
        m.add("usb", ref, "Isolator", name, value, "Package_SO:QSOP-16_3.9x4.9mm_P0.635mm",
              {"1": "+3V3_USB", "2": "GND_USB", "8": "GND_USB", "7": "+3V3_USB",
               "3": a[0], "4": a[1], "5": a[2], "6": a[3],
               "16": "+3V3", "9": "GND", "15": "GND", "10": "+3V3",
               "14": b[0], "13": b[1], "12": b[2], "11": b[3]}, "digital isolator")
        m.c("usb", "100nF", "+3V3_USB", "GND_USB")
        m.c("usb", "100nF", "+3V3")
    iso("U3", "Si8641BA-B-IU", "Si8641BA-B-IU",
        ["JTAG_TCK_U", "JTAG_TMS_U", "JTAG_TDI_U", "JTAG_TDO_U"],
        ["JTAG_TCK", "JTAG_TMS", "JTAG_TDI", "JTAG_TDO"])
    iso("U4", "Si8642EA-B-IU", "Si8642EA-B-IU",
        ["UART_TX_U", "CORE_RST_N_U", "DONE_U", "UART_RX_U"],
        ["UART_RX", "CORE_RST_N", "DONE", "UART_TX"])
    # the USB power option (docs/usb_power.md): eFuse and two solder jumpers
    m.add("usb", "U22", "z80r", "TPS259470ARPW", "TPS259470ARPWR",
          "z80r:TI_VQFN-HR-10_2x2mm_P0.5mm",
          {"5": "VBUS", "6": "+5V_EFUSE", "1": "EFUSE_EN", "2": "EFUSE_OVLO", "7": "EFUSE_DVDT",
           "8": "GND_USB", "4": "EFUSE_FLT_N", "3": NC, "9": "EFUSE_ILM", "10": NC},
          "eFuse: limit 1.5 A (RILM 2.21k), OVLO 5.8 V")
    m.r("usb", "100k", "EFUSE_EN", "GND_USB")          # off until the RP2354A turns it on
    m.r("usb", "383k", "VBUS", "EFUSE_OVLO")           # OVLO: 1.2 V * (1 + 383/100) = 5.8 V
    m.r("usb", "100k", "EFUSE_OVLO", "GND_USB")
    m.r("usb", "2.21k", "EFUSE_ILM", "GND_USB")        # ILIM about 3.33 A k / RILM = 1.5 A
    m.c("usb", "10nF", "EFUSE_DVDT", "GND_USB")
    # EFUSE_FLT_N (open drain) has no resistor: the firmware turns on the
    # pull-up of GPIO 13 (docs/board_pins.md).  The USB end has no space.
    m.add("usb", "JP1", "Jumper", "SolderJumper_2_Open", "JP1 +5V from USB", FP_JP,
          {"1": "+5V_EFUSE", "2": "+5V"}, "Open: no USB power to the Z80 system")
    m.add("usb", "JP2", "Jumper", "SolderJumper_2_Open", "JP2 GND to USB", FP_JP,
          {"1": "GND_USB", "2": "GND"}, "Open: the USB cable is isolated")

    return m


# PWR_FLAG: the rails that no power output pin drives.  Each flag goes on the
# first power symbol (or label) of its net.
FLAGS = ("+5V", "GND", "+3V3", "+1V1", "+1V35", "VREF_DDR", "VBUS", "GND_USB", "+1V1_USB",
         "VREG_AVDD", "DDR_VDD", "DDR_VDDQ")


# --------------------------------------------------------------------- writing

def uid(*names):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "z80r/" + "/".join(names)))


def font(size=1.27):
    return ["effects", ["font", ["size", size, size]]]


def g(v):
    """Round to the 1.27 mm grid."""
    return round(round(v / 1.27) * 1.27, 4)


SHEETS = [("power", "Power"), ("bus", "Bus interface"), ("fpga", "FPGA"),
          ("ddr", "DDR3L"), ("usb", "USB side")]


class Sheet:
    def __init__(self, key, title):
        self.key, self.title = key, title
        self.items = []
        self.libs = {}
        self.x, self.y, self.row_h = 30.0, 40.0, 0.0
        self.width = 380.0                    # A3; layout() picks the paper

    def place(self, w, h):
        if self.x + w > self.width:
            self.x = 30.0
            self.y += self.row_h + 12.0
            self.row_h = 0.0
        at = (g(self.x), g(self.y))
        self.x += w + 8.0
        self.row_h = max(self.row_h, h)
        return at


def load_sym(lib, name):
    if lib == "z80r":
        return kilib.load("z80r", name, ZLIB)
    return kilib.load(lib, name)


def write(model):
    root_uuid = uid("root")
    sheets = {k: Sheet(k, t) for k, t in SHEETS}
    pwr_n = [0]
    pins_out = {}
    flag_at = {}

    # the paper of each sheet: the smallest that holds all its units
    papers = [("A3", 420, 297), ("A2", 594, 420), ("A1", 841, 594), ("A0", 1189, 841)]
    sizes = {k: [] for k, _ in SHEETS}
    for part in model.parts:
        pl = kilib.pins(load_sym(part.lib, part.name))
        for unit in kilib.units(load_sym(part.lib, part.name)):
            up = [p for p in pl if p[0] in (0, unit)]
            xs = [p[4] for p in up] or [0]
            ys = [p[5] for p in up] or [0]
            span = max(xs) - min(xs)
            sizes[part.sheet].append((span + (44 if span > 1 else 22),
                                      max(ys) - min(ys) + (12 if span > 1 else 30)))
    for key, sh in sheets.items():
        for name, pw, ph in papers:
            test = Sheet(key, "")
            test.width = pw - 40
            for w, h in sizes[key]:
                test.place(w, h)
            if test.y + test.row_h < ph - 45:
                break
        sh.paper, sh.width = name, pw - 40

    for part in model.parts:
        sh = sheets[part.sheet]
        sym = load_sym(part.lib, part.name)
        lid = sym[1]
        sh.libs[lid] = sym
        pl = kilib.pins(sym)
        known = {p[1] for p in pl}
        for num in part.pins:
            if num not in known:
                raise SystemExit("make_sch: %s has no pin %s" % (part.ref, num))
        for p in pl:
            if p[1] not in part.pins:
                raise SystemExit("make_sch: %s pin %s (%s) is not in the model" % (part.ref, p[1], p[2]))
        pins_out[part.ref] = {k: v for k, v in part.pins.items()}
        for unit in kilib.units(sym):
            upins = [p for p in pl if p[0] in (0, unit)]
            xs = [p[4] for p in upins] or [0]
            ys = [p[5] for p in upins] or [0]
            # room for the labels: 22 mm on a side with pins
            w = max(xs) - min(xs) + (44 if max(xs) - min(xs) > 1 else 22)
            h = max(ys) - min(ys) + (12 if max(xs) - min(xs) > 1 else 30)
            ax, ay = sh.place(w, h)
            ax, ay = g(ax - min(xs) + 25), g(ay + max(ys) + 6)
            inst = ["symbol", ["lib_id", S.q(lid)], ["at", ax, ay, 0], ["unit", unit],
                    ["exclude_from_sim", "no"], ["in_bom", "no" if part.ref.startswith("#") else "yes"],
                    ["on_board", "no" if part.ref.startswith("#") else "yes"], ["dnp", "no"],
                    ["uuid", S.q(uid(part.ref, str(unit)))]]
            top = ay - max(ys) - 4
            inst.append(["property", S.q("Reference"), S.q(part.ref), ["at", ax, g(top - 2.54), 0], font()])
            inst.append(["property", S.q("Value"), S.q(part.value), ["at", ax, g(top), 0], font()])
            inst.append(["property", S.q("Footprint"), S.q(part.footprint), ["at", ax, ay, 0],
                         ["hide", "yes"], font()])
            inst.append(["property", S.q("Datasheet"), S.q(""), ["at", ax, ay, 0], ["hide", "yes"], font()])
            inst.append(["property", S.q("Description"), S.q(part.desc), ["at", ax, ay, 0],
                         ["hide", "yes"], font()])
            for p in upins:
                inst.append(["pin", S.q(p[1]), ["uuid", S.q(uid(part.ref, "pin", p[1]))]])
            inst.append(["instances", ["project", S.q(PROJECT),
                         ["path", S.q("/%s/%s" % (root_uuid, uid("sheet", sh.key))),
                          ["reference", S.q(part.ref)], ["unit", unit]]]])
            sh.items.append(inst)
            # the pins of this unit: a label, a power symbol or a no-connect
            done = set()
            for p in upins:
                _, num, name, kind, px, py, pa = p
                x, y = g(ax + px), g(ay - py)
                if (x, y) in done:                   # stacked pins: one label
                    continue
                done.add((x, y))
                n = part.pins[num]
                if n is None:
                    sh.items.append(["no_connect", ["at", x, y], ["uuid", S.q(uid(part.ref, "nc", num))]])
                elif n in POWER:
                    if n in FLAGS and n not in flag_at:
                        flag_at[n] = (sh, x, y)
                    pwr_n[0] += 1
                    pref = "#PWR%04d" % pwr_n[0]
                    psym = load_sym("z80r", n)
                    sh.libs[psym[1]] = psym
                    ground = n.startswith("GND")
                    rot = {0: 270, 180: 90, 90: 180, 270: 0}[int(pa)] if not ground else \
                          {0: 90, 180: 270, 90: 0, 270: 180}[int(pa)]
                    sh.items.append(["symbol", ["lib_id", S.q(psym[1])], ["at", x, y, rot], ["unit", 1],
                                     ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
                                     ["dnp", "no"], ["uuid", S.q(uid(pref))],
                                     ["property", S.q("Reference"), S.q(pref), ["at", x, y, 0], ["hide", "yes"], font()],
                                     ["property", S.q("Value"), S.q(n), ["at", x, y, 0], font(1.0)],
                                     ["property", S.q("Footprint"), S.q(""), ["at", x, y, 0], ["hide", "yes"], font()],
                                     ["property", S.q("Datasheet"), S.q(""), ["at", x, y, 0], ["hide", "yes"], font()],
                                     ["pin", S.q("1"), ["uuid", S.q(uid(pref, "1"))]],
                                     ["instances", ["project", S.q(PROJECT),
                                      ["path", S.q("/%s/%s" % (root_uuid, uid("sheet", sh.key))),
                                       ["reference", S.q(pref)], ["unit", 1]]]]])
                else:
                    if n in FLAGS and n not in flag_at:
                        flag_at[n] = (sh, x, y)
                    la = (int(pa) + 180) % 360
                    just = "left" if la in (0, 90) else "right"
                    sh.items.append(["global_label", S.q(n), ["shape", "passive"], ["at", x, y, la],
                                     ["fields_autoplaced", "yes"],
                                     ["effects", ["font", ["size", 1.27, 1.27]], ["justify", just]],
                                     ["uuid", S.q(uid(part.ref, "lbl", num))],
                                     ["property", S.q("Intersheetrefs"), S.q("${INTERSHEET_REFS}"),
                                      ["at", x, y, 0], ["hide", "yes"], font()]]
                                    )

    # the PWR_FLAGs, on the first power symbol (or label) of each net
    flag = load_sym("power", "PWR_FLAG")
    for i, n in enumerate(FLAGS):
        if n not in flag_at:
            raise SystemExit("make_sch: no place for the PWR_FLAG of %s" % n)
        sh, x, y = flag_at[n]
        sh.libs[flag[1]] = flag
        ref = "#FLG%02d" % (i + 1)
        sh.items.append(["symbol", ["lib_id", S.q(flag[1])], ["at", x, y, 0], ["unit", 1],
                         ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
                         ["dnp", "no"], ["uuid", S.q(uid(ref))],
                         ["property", S.q("Reference"), S.q(ref), ["at", x, y, 0], ["hide", "yes"], font()],
                         ["property", S.q("Value"), S.q("PWR_FLAG"), ["at", x, y, 0], ["hide", "yes"], font()],
                         ["property", S.q("Footprint"), S.q(""), ["at", x, y, 0], ["hide", "yes"], font()],
                         ["property", S.q("Datasheet"), S.q(""), ["at", x, y, 0], ["hide", "yes"], font()],
                         ["pin", S.q("1"), ["uuid", S.q(uid(ref, "1"))]],
                         ["instances", ["project", S.q(PROJECT),
                          ["path", S.q("/%s/%s" % (root_uuid, uid("sheet", sh.key))),
                           ["reference", S.q(ref)], ["unit", 1]]]]])

    # the sheet files
    for i, (key, title) in enumerate(SHEETS):
        sh = sheets[key]
        paper = sh.paper
        doc = ["kicad_sch", ["version", 20250610], ["generator", S.q("make_sch")],
               ["generator_version", S.q("10.0")], ["uuid", S.q(uid("sheet", key))],
               ["paper", S.q(paper)],
               ["title_block", ["title", S.q("Z80 replacement module: " + title)],
                ["rev", S.q("A draft")], ["company", S.q("z80replacement")],
                ["comment", 1, S.q("Generated by hardware/schematic/make_sch.py: do not edit by hand")],
                ["comment", 2, S.q("License: CERN-OHL-S-2.0, see LICENSE-HARDWARE")]],
               ["lib_symbols"] + list(sh.libs.values())]
        doc += sh.items
        doc += [["sheet_instances", ["path", S.q("/"), ["page", S.q("1")]]], ["embedded_fonts", "no"]]
        with open(os.path.join(HERE, "%s_%s.kicad_sch" % (PROJECT, key)), "w", encoding="utf-8",
                  newline="\n") as f:
            f.write(S.dump(doc) + "\n")

    # the root sheet: one sheet symbol for each sheet
    root = ["kicad_sch", ["version", 20250610], ["generator", S.q("make_sch")],
            ["generator_version", S.q("10.0")], ["uuid", S.q(root_uuid)], ["paper", S.q("A3")],
            ["title_block", ["title", S.q("Z80 replacement module, full version")],
             ["rev", S.q("A draft")], ["company", S.q("z80replacement")],
             ["comment", 1, S.q("Generated by hardware/schematic/make_sch.py: do not edit by hand")],
             ["comment", 2, S.q("License: CERN-OHL-S-2.0, see LICENSE-HARDWARE")]],
            ["lib_symbols"]]
    for i, (key, title) in enumerate(SHEETS):
        x, y = 40 + (i % 3) * 110, 50 + (i // 3) * 70
        root.append(["sheet", ["at", x, y], ["size", 90, 45], ["exclude_from_sim", "no"],
                     ["in_bom", "yes"], ["on_board", "yes"], ["dnp", "no"],
                     ["stroke", ["width", 0.1524], ["type", "solid"]], ["fill", ["color", 0, 0, 0, 0.0]],
                     ["uuid", S.q(uid("sheet", key))],
                     ["property", S.q("Sheetname"), S.q(title), ["at", x, y - 0.8, 0],
                      ["effects", ["font", ["size", 1.524, 1.524]], ["justify", "left", "bottom"]]],
                     ["property", S.q("Sheetfile"), S.q("%s_%s.kicad_sch" % (PROJECT, key)),
                      ["at", x, y + 45.6, 0], ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "left", "top"]]],
                     ["instances", ["project", S.q(PROJECT),
                      ["path", S.q("/%s" % root_uuid), ["page", S.q(str(i + 2))]]]]])
    root += [["sheet_instances", ["path", S.q("/"), ["page", S.q("1")]]], ["embedded_fonts", "no"]]
    with open(os.path.join(HERE, PROJECT + ".kicad_sch"), "w", encoding="utf-8", newline="\n") as f:
        f.write(S.dump(root) + "\n")
    with open(os.path.join(HERE, PROJECT + ".kicad_pro"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"meta": {"filename": PROJECT + ".kicad_pro", "version": 3},
                   "sheets": [[root_uuid, "Root"]] + [[uid("sheet", k), t] for k, t in SHEETS]}, f, indent=2)
    # the library tables of the project: the KiCad libraries that the parts
    # use, so that ERC finds them with no global tables, and the z80r ones
    syms = sorted({p.lib for p in model.parts} | {"power"})
    with open(os.path.join(HERE, "sym-lib-table"), "w", encoding="utf-8", newline="\n") as f:
        f.write("(sym_lib_table\n  (version 7)\n")
        for lib in syms:
            uri = ("${KIPRJMOD}/z80r.kicad_sym" if lib == "z80r"
                   else "${KICAD10_SYMBOL_DIR}/%s.kicad_sym" % lib)
            f.write('  (lib (name "%s")(type "KiCad")(uri "%s")(options "")(descr ""))\n' % (lib, uri))
        f.write(")\n")
    fps = sorted({p.footprint.split(":")[0] for p in model.parts if p.footprint})
    with open(os.path.join(HERE, "fp-lib-table"), "w", encoding="utf-8", newline="\n") as f:
        f.write("(fp_lib_table\n  (version 7)\n")
        for lib in fps:
            uri = ("${KIPRJMOD}/z80r.pretty" if lib == "z80r"
                   else "${KICAD10_FOOTPRINT_DIR}/%s.pretty" % lib)
            f.write('  (lib (name "%s")(type "KiCad")(uri "%s")(options "")(descr ""))\n' % (lib, uri))
        f.write(")\n")
    with open(os.path.join(HERE, "model.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(pins_out, f, indent=1, sort_keys=True)
    # parts.json: what the PCB generator (hardware/pcb/make_pcb.py) needs.
    # `owner` is the IC that a passive part serves: the last part with a
    # U, X, J or P reference that the model added before it on its sheet.
    parts, owner = [], {}
    for p in model.parts:
        if p.ref.startswith("#"):
            continue
        if p.ref[0] in "UXJP" and not p.ref.startswith("JP"):
            owner[p.sheet] = p.ref
        parts.append({"ref": p.ref, "value": p.value, "footprint": p.footprint,
                      "sheet": p.sheet, "lib_id": "%s:%s" % (p.lib, p.name),
                      "owner": owner.get(p.sheet) if p.ref[0] not in "UXJP" or p.ref.startswith("JP")
                      else None, "desc": p.desc})
    with open(os.path.join(HERE, "parts.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(parts, f, indent=1)
    print("make_sch: %d parts, %d power symbols, %d sheets" % (
        len(model.parts), pwr_n[0], len(SHEETS)))


if __name__ == "__main__":
    write(build())
