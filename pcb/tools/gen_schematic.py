"""
Generator for the KiCad schematic of the RM Young 05103 interface board (rev 0.4).

WARNING: running this script OVERWRITES pcb/*.kicad_sch and pcb/WindBoard.kicad_sym.
Once the schematic is edited in KiCad, the KiCad files are the master, not this script.

Style: components are wired in signal-flow order (left to right), supplies and ground use
power symbols, sheets are connected through hierarchical pins so the root sheet reads as
a block diagram. Geometry is checked by kisch.Sheet.finalize(); connectivity is compared
with KiCad's netlist by check_netlist.py.

Usage:  python gen_schematic.py
"""
from __future__ import annotations

from pathlib import Path

import windsyms
from kisch import Q, RootSheet, Sheet, uid
from kisexpr import SymLibs, dump

PCB = Path(__file__).resolve().parents[1]
KICAD_SYM = r"C:/Program Files/KiCad/10.0/share/kicad/symbols"

FP_R0603 = "Resistor_SMD:R_0603_1608Metric"
FP_R0805 = "Resistor_SMD:R_0805_2012Metric"
FP_R1206 = "Resistor_SMD:R_1206_3216Metric"
FP_R1210 = "Resistor_SMD:R_1210_3225Metric"
FP_C0603 = "Capacitor_SMD:C_0603_1608Metric"
FP_C0805 = "Capacitor_SMD:C_0805_2012Metric"
FP_C1206 = "Capacitor_SMD:C_1206_3216Metric"
FP_C1210 = "Capacitor_SMD:C_1210_3225Metric"
FP_TP = "TestPoint:TestPoint_Pad_D1.5mm"
FP_SOD323 = "Diode_SMD:D_SOD-323"
FP_SOT23 = "Package_TO_SOT_SMD:SOT-23"
# shared values (one BOM line each): every 100 nF is 50 V X7R 0603, every 10 uF is 16 V X5R 0805
C100N = "100nF"
C10U = "10uF"
BAV199_NOTE = ("Nexperia BAV199 (SOT-23, 85 V, low leakage), two diodes in series: pin 1 = A1, "
               "pin 3 = K1/A2, pin 2 = K2 (BAV99 symbol, same pinout)")
IC_FIELDS = ((-4, -3.3, "left"), (-4, -2.5, "left"))
TP_RIGHT = ((2.2, 0, "left"), (4.6, 0, "left"))      # test point rotated to point right


class Design:
    project = "pcb"
    date = "2026-12-05"
    rev = "0.4"
    company = "05103 interface board"

    def __init__(self):
        self.libs = SymLibs(KICAD_SYM)
        self.custom = windsyms.build(self.libs)
        self.libs.add_custom("WindBoard", self.custom)
        self.root_uuid = uid("root")
        self.sheets: list[Sheet] = []
        self.root = RootSheet(self, "05103 wind sensor interface board", paper="A4")

    def symbol(self, lib_id):
        lib, name = lib_id.split(":", 1)
        return self.libs.get(lib, name)

    def embedded(self, lib_id):
        s = self.symbol(lib_id)
        s[1] = Q(lib_id)
        return s

    @staticmethod
    def power_lib(net):
        return {"GND": "power:GND", "Earth": "power:Earth"}.get(net, "WindBoard:" + net)

    def sheet(self, name, file, title):
        s = Sheet(self, name, file, len(self.sheets) + 2, title, paper="A3")
        self.sheets.append(s)
        return s


def R(S, ref, val, at, h=False, fp=FP_R0603, **kw):
    return S.two(ref, "Device:R", val, at, horizontal=h, fp=fp, **kw)


def C(S, ref, val, at, h=False, fp=FP_C0603, **kw):
    return S.two(ref, "Device:C", val, at, horizontal=h, fp=fp, **kw)


def TP(S, ref, val, at, rot=0, fields="lib"):
    return S.part(ref, "Connector:TestPoint", val, at, rot=rot, fp=FP_TP, fields=fields)


# ==========================================================================
# POWER
# ==========================================================================
def power_sheet(D):
    P = D.sheet("Power", "power.kicad_sch", "Power: protection, 5 V LDO, charger, MLCC bank, 2.0 V buck")
    P.text("POWER    VIN 9-28 V (24 V battery OK). The logger switches VIN on for ~3 s every 10 min, or leaves it on.\n"
           "Charger: D105 (constant-current regulator, 20 mA, 120 V) sets the charge current at any VIN; U102 caps the bank: "
           "1.193 V x (1 + R104/R106) = 6.62 V, minus D103 = ~6.2 V. R103 (DNP) = resistor alternative to D105.\n"
           "VIN detect: U104 (TLV3691 on VCOMM) drives VIN_DET high above VIN_P 6.75 V and low below 6.65 V "
           "(worst case 6.3-7.1 V, i.e. VIN 6.5-7.6 V). One signal, EXTI on both edges, no current from +2V0.   "
           "U103 TPS62842DGR: VSET 909R = 2.0 V.\n"
           "All 100nF = 50 V X7R 0603, all 10uF = 16 V X5R 0805, resistors 1 % 0603 unless noted (one BOM line per value).\n"
           "R107 / R109 are 0R links for measuring the bank current and the 2.0 V rail current. "
           "No bank monitor: the MCU measures VDD with VREFINT (VDD follows the bank once it is below ~2.1 V).",
           (6, 6), size=1.3)
    # ---------------- input protection
    P.text("INPUT PROTECTION", (6, 15.5), size=1.5, bold=True)
    P.hlabel("VIN_RAW", (10, 20), "left", "input")
    d101 = P.diode("D101", "Device:D_Schottky", "SS16", (22, 20), "right", fp="Diode_SMD:D_SMA",
                   notes="reverse-polarity protection (60 V): blocks a reversed supply")
    d102 = P.diode("D102", "Device:D_TVS", "SMAJ28CA", (18, 23.5), "up", fp="Diode_SMD:D_SMA",
                   notes="TVS 28 V standoff, bidirectional, AHEAD of D101: clamps surges of both polarities; "
                         "a reversed supply (<= 28 V) is not clamped, D101 blocks it")
    fb101 = P.two("FB101", "Device:FerriteBead", "BLM18PG221", (29, 20), horizontal=True,
                  fp="Inductor_SMD:L_0603_1608Metric", notes="Murata BLM18PG221SN1D")
    P.wire("VIN_RAW", (10, 20), d101["A"])
    P.wire("VIN_RAW", (18, 20), d102["A1"])
    P.wire("VIN_D", d101["K"], fb101["1"])
    P.pwr("GND", d102["A2"])
    c101 = C(P, "C101", "4.7uF 50V", (34, 23), fp=FP_C1210,
             notes="X7R 1210; U101 needs >= 2.2 uF effective at 28 V")
    c102 = C(P, "C102", C100N, (40, 23))
    # ---------------- 5 V LDO
    P.text("5 V LDO FOR RS-485 / SDI-12", (54, 15.5), size=1.5, bold=True)
    u101 = P.part("U101", "WindBoard:LDO_SOT223", "ICW1261A50S3GQ1", (62, 21), fields=IC_FIELDS,
                  notes="65 V abs max, 2.3 uA Iq, 150 mA, SOT-223 (tab = GND). Second source, same footprint: "
                        "Microchip MCP1792T-5002H/DB (70 V, 25 uA Iq, 100 mA)")
    P.wire("VIN_P", fb101["2"], u101["IN"])
    for c in (c101, c102):
        P.wire("VIN_P", (c.x, 20), c["1"])
        P.pwr("GND", c["2"])
    P.flag((44, 20))
    TP(P, "TP101", "VIN", (46, 20))
    P.label("VIN_P", (50.5, 20), "right")
    P.pwr("GND", u101["GND"])
    c103 = C(P, "C103", C10U, (71, 23), fp=FP_C0805)
    c104 = C(P, "C104", C100N, (77, 23))
    P.wire("VCOMM", u101["OUT"], (83, 20))
    for c in (c103, c104):
        P.wire("VCOMM", (c.x, 20), c["1"])
        P.pwr("GND", c["2"])
    TP(P, "TP102", "VCOMM", (80, 20))
    P.pwr("VCOMM", (83, 20))
    # ---------------- VIN detect: TLV3691 on VCOMM, VIN_P / 6.74 against VCOMM x 0.236 = 1.18 V
    # rising 6.75 V, falling 6.65 V on VIN_P (built-in 17 mV hysteresis only, R114 DNP); worst case
    # 6.3-7.1 V with 1 % resistors and Vos 22 mV. VCOMM tolerance cancels. All current comes from VIN.
    P.text("VIN DETECT (comparator on VCOMM)", (96, 15.5), size=1.5, bold=True)
    u104 = P.part("U104", "WindBoard:TLV3691", "TLV3691DCKR", (115, 29),
                  fields=((1.5, -3.2, "left"), (1.5, 3.4, "left")), notes="same part as U301")
    r112 = R(P, "R112", "2.2M", (99, 26), h=True, notes="VIN_P to the + input; 9 uA at 24 V")
    r113 = R(P, "R113", "470k", (103, 28.5), fields="l", fp=FP_R0805, notes="same part as R301/R302 (1 %, 0805)")
    c142 = C(P, "C142", "1nF C0G", (108, 28.5), fields="l", notes="same part as C301; tau 0.33 ms")
    r114 = R(P, "R114", "22M DNP", (117.5, 20), h=True, fields="t", dnp=True,
             notes="optional extra hysteresis: 5 V x 2.2M / 22M = 0.5 V on VIN_P (raises the rising threshold)")
    P.label("VIN_P", (95, 26), "left")
    P.wire("VIN_P", (95, 26), r112["1"])
    P.wire("VIN_CMP", r112["2"], (110, 26), (110, 28), u104["+"])
    P.wire("VIN_CMP", (103, 26), r113["1"])
    P.wire("VIN_CMP", (108, 26), c142["1"])
    P.wire("VIN_CMP", (110, 26), (110, 20), r114["1"])
    P.pwr("GND", r113["2"])
    P.pwr("GND", c142["2"])
    # reference from VCOMM
    r116 = R(P, "R116", "2.2M", (97.5, 32.5), h=True, fields="b")
    r117 = R(P, "R117", "680k", (101, 34), fields="r")
    P.pwr("VCOMM", r116["1"])
    P.wire("CMP_REF", r116["2"], r117["1"])
    P.wire("CMP_REF", (101, 32.5), (109, 32.5), (109, 30), u104["-"])
    P.pwr("GND", r117["2"])
    # supply and decoupling
    c143 = C(P, "C143", C100N, (123, 25.5), fields="l")
    P.wire("VCOMM", u104["5"], (115, 24), c143["1"])
    P.pwr("VCOMM", (119, 24))
    P.pwr("GND", c143["2"])
    P.pwr("GND", u104["2"])
    # output: push-pull 0 / 5 V, divided to 2.0 V for PA0 (EXTI both edges); low and unpowered when VIN is off
    r101 = R(P, "R101", "1M", (128.5, 29), h=True, fields="b")
    r102 = R(P, "R102", "680k", (132.5, 31.5))
    P.wire("VIN_OK", u104["4"], (126, 29), r101["1"])
    P.wire("VIN_OK", r114["2"], (126, 20), (126, 29))
    P.wire("VIN_DET", r101["2"], (135, 29))
    P.wire("VIN_DET", (132.5, 29), r102["1"])
    P.hlabel("VIN_DET", (135, 29), "right", "output")
    P.pwr("GND", r102["2"])
    P.text("VIN_DET high = VIN present (VIN_P > 6.75 V),\nlow = VIN gone (< 6.65 V) or no VCOMM.\n"
           "PA0 EXTI on both edges; 0 A from +2V0.", (128, 21.3), size=1.0)
    # ---------------- VIN_SENSE (DNP): optional VIN measurement on ADC_IN7, not used for VIN detect
    r110 = R(P, "R110", "10M DNP", (45, 31), fields="l", dnp=True)
    r111 = R(P, "R111", "680k DNP", (45, 36), fields="l", dnp=True)
    c141 = C(P, "C141", "100nF DNP", (38, 36), fields="l", dnp=True,
             notes="optional VIN measurement (diagnostics), VIN_P = 15.7 x Vadc")
    P.wire("VIN_P", (48, 28), (45, 28), r110["1"])
    P.wire("VIN_SENSE", r110["2"], r111["1"])
    P.wire("VIN_SENSE", (45, 33.5), (38, 33.5), c141["1"])
    P.wire("VIN_SENSE", (38, 33.5), (33, 33.5))
    P.hlabel("VIN_SENSE", (33, 33.5), "left", "output")
    P.pwr("GND", r111["2"])
    P.pwr("GND", c141["2"])
    # ---------------- charger
    P.text("BANK CHARGER (constant current, LDO sets the end voltage)", (50, 34), size=1.5, bold=True)
    d105 = P.diode("D105", "Device:D_Current-regulator", "NSI45020AT1G", (51, 40), "right",
                   fields=((0.5, 1.6, "right"), (0.5, 2.5, "right")),
                   fp="Diode_SMD:D_SOD-123",
                   notes="onsemi CCR 20 mA +/-15 %, 45 V, SOD-123. Copper on the anode and cathode pads; "
                         "a shorted bank at 28 V puts 0.54 W into it")
    r103 = R(P, "R103", "1k DNP", (51, 37.5), h=True, fields="t", fp=FP_R0805, dnp=True,
             notes="resistor alternative to D105 (fit one of them); 0805 only for tests at VIN <= 12 V")
    P.wire("VIN_P", (48, 20), (48, 40), d105["A"])
    P.wire("VIN_P", (48, 37.5), r103["1"])
    P.wire("CHG_IN", r103["2"], (54, 37.5), (54, 40))
    c105 = C(P, "C105", "1uF 50V", (56, 43), fp=FP_C1206, fields="l")
    u102 = P.part("U102", "WindBoard:TPS7A16_DGN", "TPS7A1601A (adj.)", (63, 41), fields=IC_FIELDS,
                  notes="TPS7A1601ADGNR (TPS7A16A: same specs, better EN behaviour); TPS7A1601DGNR also fits")
    P.wire("CHG_IN", d105["K"], u102["IN"])
    P.wire("CHG_IN", (56, 40), c105["1"])
    P.pwr("GND", c105["2"])
    P.flag((55, 40))
    P.wire("CHG_IN", u102["EN"], (57, 42), (57, 40))
    P.nc(u102["PG"], u102["DELAY"])
    P.pwr("GND", u102["GND"])
    r104 = R(P, "R104", "1M", (74, 43))
    r105 = R(P, "R105", "1.69M DNP", (79, 43), dnp=True,
             notes="fit for the Murata DMH supercap option: Vout ~4.6 V")
    r106 = R(P, "R106", "220k", (74, 48))
    c106 = C(P, "C106", C10U, (85, 43), fp=FP_C0805)
    d103 = P.part("D103", "Diode:BAV99", "BAV199", (91, 38), fp=FP_SOT23, fields="t",
                  notes="blocks reverse current from the bank; only diode 1 (pin 1 -> 3) is used. " + BAV199_NOTE)
    P.wire("CHG_OUT", u102["OUT"], (88, 40), d103["1"])
    P.nc(d103["2"])
    for p in (r104["1"], r105["1"], c106["1"]):
        P.wire("CHG_OUT", (p.x, 40), p)
    P.pwr("GND", c106["2"])
    P.wire("CHG_FB", r104["2"], r106["1"])
    P.wire("CHG_FB", r105["2"], (79, 45.5), (74, 45.5))
    P.wire("CHG_FB", u102["FB/DNC"], (71, 41), (71, 45.5), (74, 45.5))
    P.pwr("GND", r106["2"])
    # ---------------- VBANK node + buck
    r107 = R(P, "R107", "0R", (104, 40), h=True, notes="link: measure bank current")
    P.wire("VBANK", d103["3"], r107["1"])
    P.pwr("VBANK", (96, 40))
    P.flag((98.5, 40))
    TP(P, "TP103", "VBANK", (100.5, 40))
    P.text("2.0 V BUCK", (106, 35.5), size=1.5, bold=True)
    c107 = C(P, "C107", C10U, (108, 43), fp=FP_C0805)
    u103 = P.part("U103", "WindBoard:TPS62842_DGR", "TPS62842DGRR", (117, 41), fields=IC_FIELDS)
    P.wire("BUCK_IN", r107["2"], u103["VIN"])
    P.wire("BUCK_IN", (108, 40), c107["1"])
    P.pwr("GND", c107["2"])
    P.flag((110, 40))
    P.wire("BUCK_IN", u103["EN"], (111, 41), (111, 40))
    P.pwr("GND", u103["MODE"])
    P.pwr("GND", u103["GND"])
    r108 = R(P, "R108", "909R", (119, 46.5),
             notes="TPS62842 VSET: 909R = 2.0 V (GND = 1.8 V). Read once at start-up; keep < 100 pF on VSET")
    P.wire("VSET", u103["VSET"], r108["1"])
    P.pwr("GND", r108["2"])
    l101 = P.two("L101", "Device:L", "2.2uH", (126, 40), horizontal=True, fields="t",
                 fp="Inductor_SMD:L_Murata_DFE201610P", notes="Murata DFE201610E-2R2M")
    P.wire("SW", u103["SW"], l101["1"])
    r109 = R(P, "R109", "0R", (137, 40), h=True, notes="link: measure 2.0 V rail current")
    P.wire("BUCK_OUT", l101["2"], r109["1"])
    P.wire("BUCK_OUT", u103["VOS"], (130, 41), (130, 40))
    c108 = C(P, "C108", C10U, (133, 43), fp=FP_C0805)
    P.wire("BUCK_OUT", (133, 40), c108["1"])
    P.pwr("GND", c108["2"])
    c109 = C(P, "C109", C100N, (141, 43))
    P.wire("+2V0", r109["2"], (148, 40))
    P.wire("+2V0", (141, 40), c109["1"])
    P.pwr("GND", c109["2"])
    P.flag((144, 40))
    TP(P, "TP104", "+2V0", (146, 40))
    P.pwr("+2V0", (148, 40))
    # ---------------- MLCC bank
    P.text("MLCC ENERGY BANK  C110-C139: 30 x 47 uF 16 V X5R 1210 (Murata GRM32ER61C476KE15L or Samsung "
           "CL32A476KOJNNNE), ~6.2 V.\n"
           "Back side, >= 5 mm from holes/edges, long side parallel to the short board edge. "
           "J102 = two solder holes (VBANK, GND) for an external test capacitor, e.g. a supercap "
           "(then fit R105).", (96, 49.5), size=1.27)
    P.wire("VBANK", (94, 40), (94, 64))
    for row in range(2):
        yv = 54 + 10 * row
        xs = [96 + 3.5 * k for k in range(15)]
        for k, x in enumerate(xs):
            i = row * 15 + k
            c = C(P, f"C{110 + i}", "47uF 16V", (x, yv + 3), fp=FP_C1210, hide_value=True,
                  notes="Murata GRM32ER61C476KE15L / Samsung CL32A476KOJNNNE, X5R 1210")
            P.wire("VBANK", (x, yv), c["1"])
            P.wire("GND", c["2"], (x, yv + 6))
        P.wire("VBANK", (94, yv), (xs[-1], yv))
        P.wire("GND", (xs[0], yv + 6), (xs[-1], yv + 6))
        P.pwr("GND", (xs[0], yv + 6))
    j102 = P.part("J102", "Connector_Generic:Conn_01x02", "EXT CAP (test)", (152, 56), in_bom=False,
                  fp="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
                  notes="two through-holes: 1 = VBANK, 2 = GND, for an external capacitor during tests")
    P.wire("VBANK", (145, 54), (150, 54), j102["1"])
    P.wire("GND", j102["2"], (150, 60), (145, 60))
    # ---------------- earth options
    ex = -44                        # block sits in the lower-left corner
    P.box(50 + ex, 55, 80 + ex, 76, "EARTH (mounting post, shield) TO GND")
    P.text("R115 fitted: GND bonded to EARTH right at J101, so board, sensor and mast stay\n"
           "at one potential in a lightning surge (short, wide copper; TVS returns go here).\n"
           "Floating variant: leave R115 out.", (50.5 + ex, 57.3), size=1.0)
    parts = [R(P, "R115", "0R", (62 + ex, 67), notes="GND-EARTH bond at the terminal (0603 0R)")]
    P.wire("Earth", (54 + ex, 64), (62 + ex, 64))
    P.wire("GND", (52 + ex, 70), (62 + ex, 70))
    for p in parts:
        top, bot = sorted(p.pins, key=lambda q: q.y)
        P.wire("Earth", (p.x, 64), top)
        P.wire("GND", bot, (p.x, 70))
    P.pwr("Earth", (54 + ex, 64))
    P.flag((56 + ex, 64))
    P.pwr("GND", (52 + ex, 70))
    TP(P, "TP105", "GND", (54 + ex, 70))
    P.flag((55.5 + ex, 70))
    return P


# ==========================================================================
# MCU
# ==========================================================================
def mcu_sheet(D):
    M = D.sheet("MCU", "mcu.kicad_sch", "MCU: STM32L071CZT6, 32.768 kHz LSE, SWD")
    M.text("MCU    STM32L071CZT6 (LQFP48), VDD 2.0 V, BOR enabled (needs >= 1.8 V at power-up).\n"
           "LPTIM1_IN1 = PB5 counts the comparator pulses in Stop mode. LPUART1 = RS-485 (PB10 TX, PB11 RX, PB1 DE).\n"
           "USART2 = SDI-12 (PA2 TX, PA3 RX with TXINV/RXINV; PA3 also EXTI for the break). "
           "PA0 = VIN_DET (EXTI/WKUP1, both edges): high = VIN present (VIN_P > 6.75 V), low = gone (< 6.65 V); "
           "driven from VCOMM, so it costs nothing on +2V0. PA7 = VIN_SENSE (optional, divider DNP).\n"
           "ADC (VREF+ = VDDA in LQFP48): WD_SIG (IN4) / WD_EXC_SENSE (IN1) = pot ratio; VDD via VREFINT = bank "
           "end-of-charge check. PB2 supplies VIO_COMM through R202 (level-shifter A side) only while VIN is present.\n"
           "LSE: start with LSEDRV = high, drop to medium-low after LSERDY. "
           "Keep the footprint U0-compatible: pins 1 and 36 to VDD.", (6, 6), size=1.3)
    u = M.part("U201", "MCU_ST_STM32L0:STM32L071CZTx", "STM32L071CZT6", (80, 55),
               fields=((-6.5, 16.6, "left"), (-6.5, 17.5, "left")))
    # supplies
    for num, x in (("1", 78), ("24", 79), ("48", 80)):
        M.wire("+2V0", u[num], (x, 34))
    M.wire("+2V0", (80, 34), (55, 34))
    M.pwr("+2V0", (55, 34))
    for ref, val, x, fp in (("C201", C100N, 56, FP_C0603), ("C202", C100N, 61.5, FP_C0603),
                            ("C203", C100N, 67, FP_C0603), ("C204", C10U, 72.5, FP_C0805)):
        c = C(M, ref, val, (x, 36.5), fp=fp)
        M.wire("+2V0", (x, 34), c["1"])
        M.pwr("GND", c["2"])
    M.wire("+2V0", u["VDDIO2"], (82, 37), (84, 37))
    M.pwr("+2V0", (84, 37))
    M.wire("+2V0", u["VDDA"], (81, 30), (103, 30))
    for ref, val, x, fp in (("C205", C10U, 87, FP_C0805), ("C206", C100N, 92.5, FP_C0603)):
        c = C(M, ref, val, (x, 32.5), fp=fp)
        M.wire("+2V0", (x, 30), c["1"])
        M.pwr("GND", c["2"])
    M.pwr("+2V0", (103, 30))
    M.wire("GND", u["23"], (80, 73))
    M.wire("GND", u["VSSA"], (81, 72), (80, 72))
    M.pwr("GND", (80, 73))
    # reset, boot
    M.wire("NRST", u["NRST"], (64, 42))
    M.label("NRST", (64, 42), "left")
    c207 = C(M, "C207", C100N, (66, 43.5), fields="l")
    M.pwr("GND", c207["2"])
    M.wire("BOOT0", u["BOOT0"], (70, 44))
    r201 = R(M, "R201", "10k", (70, 45.5), fields="l")
    M.pwr("GND", r201["2"])
    # LSE crystal
    y201 = M.part("Y201", "Device:Crystal", "32.768kHz", (51.5, 56), fields=((-2, -0.5, "right"), (-2, 0.5, "right")),
                  fp="Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm",
                  notes="Abracon ABS07-120-32.768KHZ-T: CL 6 pF, ESR <= 60k. Gain margin at LSEDRV medium-low ~7, "
                        "medium-high ~16 (ST asks >= 5). Alt.: NDK NX3215SE 6 pF (ESR 40k)")
    M.wire("OSC32_IN", u["PC14"], (50, 50), y201["1"])
    M.wire("OSC32_OUT", u["PC15"], (53, 51), y201["2"])
    c208 = C(M, "C208", "6.8pF C0G", (50, 58.5), fields="l")
    c209 = C(M, "C209", "6.8pF C0G", (53, 58.5))
    M.wire("OSC32_IN", y201["1"], c208["1"])
    M.wire("OSC32_OUT", y201["2"], c209["1"])
    M.pwr("GND", c208["2"])
    M.pwr("GND", c209["2"])
    # left-side signals
    for pin, net, shape in (("PB0", "SDI12_OE", "output"), ("PB1", "RS485_DE", "output"),
                            ("PB5", "COMP_OUT", "input"), ("PB10", "RS485_TX", "output"),
                            ("PB11", "RS485_RX", "input")):
        M.wire(net, u[pin], (63, u[pin].y))
        M.hlabel(net, (63, u[pin].y), "left", shape)
    r202 = R(M, "R202", "100R", (68, 55), h=True, fields="b",
             notes="PB2 feeds VIO_COMM: limits the inrush into C402/C405 and protects PB2")
    M.wire("VIO_EN", u["PB2"], r202["2"])
    M.wire("VIO_COMM", r202["1"], (63, 55))
    M.pwr("VIO_COMM", (63, 55), d="left")
    # right-side signals
    for pin, net, shape in (("PA0", "VIN_DET", "input"), ("PA1", "WD_EXC_SENSE", "input"),
                            ("PA2", "SDI12_TX", "output"), ("PA3", "SDI12_RX", "input"),
                            ("PA4", "WD_SIG", "input"), ("PA6", "WD_EXC_DRV", "output"),
                            ("PA7", "VIN_SENSE", "input")):
        M.wire(net, u[pin], (97, u[pin].y))
        M.hlabel(net, (97, u[pin].y), "right", shape)
    M.wire("DBG_TX", u["PA9"], (91, 51))
    TP(M, "TP201", "DBG_TX", (91, 51), rot=270, fields=TP_RIGHT)
    M.wire("DBG_RX", u["PA10"], (91, 52))
    TP(M, "TP202", "DBG_RX", (91, 52), rot=270, fields=TP_RIGHT)
    M.wire("SWDIO", u["PA13"], (91, 55))
    M.label("SWDIO", (91, 55), "right")
    M.wire("SWCLK", u["PA14"], (91, 56))
    M.label("SWCLK", (91, 56), "right")
    M.nc(*(u[p] for p in ("PH0", "PH1", "PC13", "PB3", "PB4", "PB6", "PB7", "PB8", "PB9", "PB12", "PB13",
                          "PB14", "PB15", "PA5", "PA8", "PA11", "PA12", "PA15")))
    # debug connector
    M.box(104, 37, 126, 54, "SWD (Tag-Connect TC2030-NL)", size=1.27)
    j = M.part("J201", "Connector:Conn_ARM_SWD_TagConnect_TC2030-NL", "TC2030-NL", (112, 46),
               fields=((-2.5, 1, "right"), (-2.5, 2, "right")), fp="Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical")
    M.pwr("+2V0", j["VCC"])
    M.pwr("GND", j["GND"])
    for pin, net in (("~{RESET}", "NRST"), ("SWCLK", "SWCLK"), ("SWDIO", "SWDIO")):
        M.label(net, j[pin], "right")
    M.nc(j["SWO"])
    return M


# ==========================================================================
# SENSOR
# ==========================================================================
def sensor_sheet(D):
    S = D.sheet("Sensor", "sensor.kicad_sch", "Sensor front-end: wind speed coil, wind direction pot")
    S.text("SENSOR FRONT-END    J301-J306 = solder holes for the six internal 05103 wires (X301 is a drawing of the "
           "sensor, not a PCB part).\n"
           "Coil: R301/R302 + D303 (BAV199, antiparallel) limit the current at high speed (up to ~16 V p-p), C301 + R301/R302 = RC low-pass "
           "~170 Hz; CMP_N biased at VDD/2 (R303/R304);\n"
           "TLV3691 (17 mV hysteresis) gives COMP_OUT, counted by LPTIM1 in Stop mode. ESD on the coil wires: R301/R302 "
           "(0805, pulse rated) limit 8 kV to 17 mA into D303, C302 and the TLV3691 input clamps.\n"
           "Pot: WD_EXC_DRV pulses the excitation only during a measurement (settles in ~30 us); ADC reads WD_SIG and "
           "WD_EXC_SENSE, angle = ratio. R309 pulls the open wiper (5 deg gap) to the excitation.", (6, 6), size=1.3)
    x = S.part("X301", "WindBoard:Sensor_05103", "RM Young 05103 (drawing, not on PCB)", (42, 26),
               fields=((-34, -6.8, "left"), (-34, -5.9, "left")), in_bom=False, on_board=False)
    pads = {}
    for key, ref, val in (("WS+", "J301", "WS red"), ("WS-", "J302", "WS black"), ("WIPER", "J303", "WD green"),
                          ("EXC", "J304", "WD white"), ("REF", "J305", "WD black"), ("EARTH", "J306", "EARTH red")):
        pads[key] = S.part(ref, "WindBoard:WirePad", val, (46, x[key].y),
                           fields=((0.6, -1.7, "left"), (0.6, -0.9, "left")))
    # ---- wind speed
    S.text("WIND SPEED", (47, 21.5), size=1.5, bold=True)
    esd_note = ("0805, pulse rated (e.g. Panasonic ERJ-P06F4703V); limits a hand ESD to <= 17 mA into "
                "D303, C302 and the TLV3691 input clamps (no separate ESD part)")
    r301 = R(S, "R301", "470k", (60, 26), h=True, fp=FP_R0805, notes=esd_note)
    r302 = R(S, "R302", "470k", (60, 33), h=True, fp=FP_R0805, notes=esd_note)
    S.wire("COIL_P", x["WS+"], r301["1"])
    S.wire("COIL_N", x["WS-"], r302["1"])
    c301 = C(S, "C301", "1nF C0G", (65, 29.5))
    d303 = S.part("D303", "Diode:BAV99", "BAV199", (74, 30), fp=FP_SOT23, fields="t",
                  notes="antiparallel pair: pins 1 and 2 to CMP_P, pin 3 to CMP_N. " + BAV199_NOTE)
    u301 = S.part("U301", "WindBoard:TLV3691", "TLV3691DCKR", (93, 29), fields=((1.5, -3.2, "left"), (1.5, 3.4, "left")))
    S.wire("CMP_P", r301["2"], (86, 26), (86, 28), u301["1"])
    S.wire("CMP_N", r302["2"], (86, 33), (86, 30), u301["3"])
    S.wire("CMP_P", (c301.x, 26), c301["1"])
    S.wire("CMP_N", c301["2"], (c301.x, 33))
    S.wire("CMP_P", (71, 26), d303["1"])
    S.wire("CMP_P", (77, 26), d303["2"])
    S.wire("CMP_N", d303["3"], (74, 33))
    r303 = R(S, "R303", "22M", (76, 38), h=True, fields="b")
    S.pwr("+2V0", r303["1"])
    S.wire("CMP_N", (80, 33), (80, 38), r303["2"])
    r304 = R(S, "R304", "22M", (80, 40.5))
    S.wire("CMP_N", (80, 38), r304["1"])
    S.pwr("GND", r304["2"])
    c302 = C(S, "C302", C100N, (84, 40.5))
    S.wire("CMP_N", (80, 38), (84, 38), c302["1"])
    S.pwr("GND", c302["2"])
    S.pwr("+2V0", u301["5"])
    S.pwr("GND", u301["2"])
    S.wire("COMP_OUT", u301["4"], (112, 29))
    S.hlabel("COMP_OUT", (112, 29), "right", "output")
    TP(S, "TP301", "COMP_OUT", (106, 29))
    r305 = R(S, "R305", "10M DNP", (92, 22), h=True, dnp=True, notes="optional extra hysteresis")
    S.wire("COMP_OUT", (100, 29), (100, 22), r305["2"])
    S.wire("CMP_P", r305["1"], (84, 22), (84, 26))
    c303 = C(S, "C303", C100N, (97, 37))
    S.pwr("+2V0", c303["1"])
    S.pwr("GND", c303["2"])
    # ---- wind direction
    S.text("WIND DIRECTION", (47, 45.5), size=1.5, bold=True)
    d305 = S.part("D305", "Device:D_TVS_Dual_AAC", "PESD5V0S2BT", (52, 53), rot=90, fp=FP_SOT23,
                  fields=((-1.2, -1.3, "right"), (-1.2, -0.4, "right")),
                  notes="Nexperia PESD5V0S2BT,215: dual bidirectional 5 V ESD, SOT-23 (pin 3 = GND)")
    esd_a, esd_b = sorted((d305["A1"], d305["A2"]), key=lambda q: q.y)
    r308 = R(S, "R308", "1k", (62, 50), h=True)
    S.wire("POT_WIPER", x["WIPER"], r308["1"])
    S.wire("POT_WIPER", esd_a, (esd_a.x, 50))
    S.pwr("GND", d305["common"])
    S.wire("WD_SIG", r308["2"], (112, 50))
    S.hlabel("WD_SIG", (112, 50), "right", "output")
    c305 = C(S, "C305", "1nF C0G", (67, 52.5))
    S.wire("WD_SIG", (67, 50), c305["1"])
    S.pwr("GND", c305["2"])
    r309 = R(S, "R309", "10M", (57, 53))
    S.wire("POT_WIPER", (57, 50), r309["1"])
    r306 = R(S, "R306", "100R", (64, 56), h=True)
    S.wire("POT_EXC", x["EXC"], r306["1"])
    S.wire("POT_EXC", r309["2"], (57, 56))
    S.wire("POT_EXC", esd_b, (esd_b.x, 56))
    S.wire("WD_EXC_DRV", r306["2"], (112, 56))
    S.hlabel("WD_EXC_DRV", (112, 56), "right", "input")
    r307 = R(S, "R307", "1k", (63, 61), h=True)
    S.wire("POT_EXC", (59, 56), (59, 61), r307["1"])
    S.wire("WD_EXC_SENSE", r307["2"], (112, 61))
    S.hlabel("WD_EXC_SENSE", (112, 61), "right", "output")
    c304 = C(S, "C304", "1nF C0G", (67, 63.5))
    S.wire("WD_EXC_SENSE", (67, 61), c304["1"])
    S.pwr("GND", c304["2"])
    S.wire("GND", x["REF"], (49, 66))
    S.pwr("GND", (49, 66))
    S.wire("Earth", x["EARTH"], (49, 72))
    S.pwr("Earth", (49, 72))
    return S


# ==========================================================================
# COMM
# ==========================================================================
def comm_sheet(D):
    K = D.sheet("Comm", "comm.kicad_sch", "Communication: RS-485 / Modbus (MAX3471) and SDI-12")
    K.text("COMMUNICATION    VIO_COMM = 2.0 V from MCU pin PB2, only on while VCOMM (5 V) is present: "
           "no leakage from the 2.0 V rail into an unpowered 5 V side.\n"
           "RS-485: MAX3471 (1.6 uA with the receiver on, true fail-safe receiver) for continuous-VIN operation. "
           "No bias or termination on the board;\n"
           "R401 only defines the idle state when the bus is not connected. D401 SM712 (-7 / +12 V) clamps A/B; "
           "R408/R409 (10R) keep the surge current in D401. A/B do not survive a miswire to VIN.\n"
           "SDI-12 v1.4 (appendix A): U403 3-state driver, 510R + 7.5 V zener + 1k (short +/-24 V miswire OK), U404 receiver; "
           "data line is idle low. D403 is bidirectional, so a reversed miswire is not shorted.", (6, 6), size=1.3)
    # ---------------- RS-485
    K.text("RS-485 / MODBUS RTU", (26, 17.5), size=1.5, bold=True)
    u402 = K.part("U402", "Logic_LevelTranslator:TXU0304PW", "TXU0304PW", (40, 33),
                  fields=((1.5, 7.5, "left"), (1.5, 8.4, "left")))
    u401 = K.part("U401", "WindBoard:MAX3471", "MAX3471EUA+", (62, 30),
                  fields=((1.5, 6.5, "left"), (1.5, 7.4, "left")))
    K.hlabel("RS485_DE", (26, 30), "left", "input")
    K.wire("RS485_DE", (26, 30), u402["A1"])
    K.hlabel("RS485_TX", (26, 32), "left", "input")
    K.wire("RS485_TX", (26, 32), u402["A2"])
    K.pwr("GND", u402["A3"], d="left")
    K.hlabel("RS485_RX", (26, 36), "left", "output")
    K.wire("RS485_RX", u402["A4Y"], (26, 36))
    K.wire("DE_5V", u402["B1Y"], u401["DE"])
    K.wire("DI_5V", u402["B2Y"], u401["DI"])
    K.nc(u402["B3Y"])
    K.wire("RO_5V", u401["RO"], (50, 28), (50, 36), u402["B4"])
    K.pwr("GND", u401["~{RE}"], d="left")
    r402 = R(K, "R402", "100k", (54, 38.5), notes="keeps the driver off while VIO_COMM is off")
    K.wire("DE_5V", (54, 30), r402["1"])
    K.pwr("GND", r402["2"])
    K.wire("VIO_COMM", u402["V_{CCA}"], (39, 24), (35, 24))
    K.wire("VIO_COMM", u402["OE"], (35, 28), (35, 24))
    K.pwr("VIO_COMM", (35, 24))
    K.wire("VCOMM", u402["V_{CCB}"], (41, 24), (44, 24))
    K.pwr("VCOMM", (44, 24))
    K.pwr("GND", u402["GND"])
    K.pwr("VCOMM", u401["VCC"])
    K.pwr("GND", u401["GND"])
    f401 = R(K, "R408", "10R", (94, 27), h=True, fields="t", notes="series resistor between D401 and U401")
    f402 = R(K, "R409", "10R", (94, 30), h=True, fields="b", notes="series resistor between D401 and U401")
    K.wire("A_PROT", u401["A"], f401["1"])
    K.wire("RS485_A", f401["2"], (100, 27))
    K.hlabel("RS485_A", (100, 27), "right", "bidirectional")
    K.wire("B_PROT", u401["B"], (68, 29), (68, 30), f402["1"])
    K.wire("RS485_B", f402["2"], (100, 30))
    K.hlabel("RS485_B", (100, 30), "right", "bidirectional")
    R(K, "R401", "10k", (72, 28.5), notes="defines A-B = 0 V (fail-safe high) when the bus is open")
    d401 = K.part("D401", "Diode:SM712_SOT23", "SM712", (84, 34), fields="t", fp="Package_TO_SOT_SMD:SOT-23")
    K.wire("B_PROT", (80.5, 30), d401["A1"])
    K.wire("A_PROT", (87.5, 27), d401["A2"])
    K.pwr("GND", d401["common"])
    # ---------------- SDI-12
    K.text("SDI-12", (26, 54.5), size=1.5, bold=True)
    u403 = K.part("U403", "WindBoard:TXU0101", "TXU0101", (40, 66), fields=((1, 4.7, "left"), (1, 5.6, "left")))
    K.hlabel("SDI12_OE", (26, 62), "left", "input")
    K.wire("SDI12_OE", (26, 62), (34, 62), (34, 65), u403["OE"])
    r403 = R(K, "R403", "1M", (30, 64.5), notes="driver off (Hi-Z) while the MCU is in reset")
    K.wire("SDI12_OE", (30, 62), r403["1"])
    K.pwr("GND", r403["2"])
    K.hlabel("SDI12_TX", (26, 70), "left", "input")
    K.wire("SDI12_TX", (26, 70), (35, 70), (35, 67), u403["A"])
    K.wire("VIO_COMM", u403["VCCA"], (38, 59), (35, 59))
    K.pwr("VIO_COMM", (35, 59))
    K.wire("VCOMM", u403["VCCB"], (42, 59), (45, 59))
    K.pwr("VCOMM", (45, 59))
    K.pwr("GND", u403["GND"])
    r404 = R(K, "R404", "510R", (48, 67), h=True, fields="t")
    K.wire("SDI_DRV", u403["BY"], r404["1"])
    d402 = K.diode("D402", "Device:D_Zener", "MMSZ5236B", (52, 68.5), "up", fields="l",
                   fp="Diode_SMD:D_SOD-123", notes="7.5 V zener")
    r405 = R(K, "R405", "220k", (55, 68.5), notes="SDI-12: 160-360k to GND (same part as R106)")
    c406 = C(K, "C406", "3.3nF", (60, 68.5), notes="C0G")
    r406 = R(K, "R406", "1k 0.5W", (69, 67), h=True, fp=FP_R1210,
             notes="1210 thick film 0.5 W: a short 24 V miswire gives 0.27 W (+24 V) or 0.54 W (-24 V)")
    K.wire("SDI_NODE", r404["2"], r406["1"])
    for p in (d402["A"], r405["2"], c406["2"]):
        K.pwr("GND", p)
    d403 = K.diode("D403", "Device:D_TVS", "SMAJ28CA", (75, 68.5), "up", fp="Diode_SMD:D_SMA",
                   notes="TVS 28 V standoff, bidirectional (same part as D102): a +/-24 V miswire is not "
                         "clamped, R406 + D402 take <= 23 mA")
    K.wire("SDI12_DATA", r406["2"], (100, 67))
    K.hlabel("SDI12_DATA", (100, 67), "right", "bidirectional")
    K.pwr("GND", d403["A2"])
    r407 = R(K, "R407", "10k", (65, 72.5))
    K.wire("SDI_NODE", (65, 67), r407["1"])
    u404 = K.part("U404", "WindBoard:TXU0101", "TXU0101", (48, 82), mirror="y",
                  fields=((1, 4.7, "left"), (1, 5.6, "left")))
    K.wire("SDI_RX5V", r407["2"], (65, 83), u404["A"])
    K.wire("VCOMM", u404["VCCA"], (50, 76), (54, 76))
    K.wire("VCOMM", u404["OE"], (54, 81), (54, 76))
    K.pwr("VCOMM", (54, 76))
    K.wire("VIO_COMM", u404["VCCB"], (46, 76), (43, 76))
    K.pwr("VIO_COMM", (43, 76))
    K.pwr("GND", u404["GND"])
    K.hlabel("SDI12_RX", (26, 83), "left", "output")
    K.wire("SDI12_RX", u404["BY"], (26, 83))
    # ---------------- decoupling
    K.text("DECOUPLING (one cap at each supply pin)", (84, 86.5), size=1.27, bold=True)
    for i, (ref, net, note) in enumerate((("C401", "VCOMM", "U401 VCC"), ("C402", "VIO_COMM", "U402 VCCA"),
                                          ("C403", "VCOMM", "U402 VCCB"), ("C404", "VCOMM", "U403/U404 5 V"),
                                          ("C405", "VIO_COMM", "U403/U404 2.0 V"))):
        c = C(K, ref, C100N, (86 + 7 * i, 94), notes=note)
        K.pwr(net, c["1"])
        K.pwr("GND", c["2"])
        if ref == "C402":           # VIO_COMM is driven by MCU pin PB2 through R202
            K.wire("VIO_COMM", c["1"], (c.x - 2, c["1"].y))
            K.flag((c.x - 2, c["1"].y))
    return K


# ==========================================================================
# ROOT (block diagram)
# ==========================================================================
def root_sheet(D, P, M, S, K):
    R0 = D.root
    R0.text("RM YOUNG 05103 SMART INTERFACE BOARD - schematic rev 0.4 (generated by pcb/tools/gen_schematic.py)\n"
            "Board 51 x 77 mm, 3 x M3 holes 3.5 mm from the edges: (3.5, 3.5) (47.5, 3.5) (25.5, 73.5); boss 7 mm.\n"
            "All SMD parts on the back side (max 6 mm, less at the two box screw heads); front: terminal, wire holes, "
            "SWD and test pads.\n"
            "Design basis: docs/forstudie.md. Symbol descriptions marked VERIFY must be checked before layout.",
            (6, 6), size=1.3)
    j = R0.part("J101", "Connector:Screw_Terminal_01x06", "Field terminal", (12, 40), mirror="y",
                fp="TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-6-5.08_1x06_P5.08mm_Horizontal",
                fields=((0, -4.6, None), (0, -3.7, None)))
    R0.text("J101 (to the logger)\n1  VIN 9-28 V\n2  GND\n3  RS-485 A\n4  RS-485 B\n5  SDI-12 data\n6  EARTH / shield",
            (6, 50), size=1.27)
    pw = R0.block(P, 30, 18, 22, 14, [("VIN_RAW", "left", 3, "input"), ("VIN_DET", "right", 4, "output"),
                                      ("VIN_SENSE", "right", 6, "output")])
    km = R0.block(K, 30, 46, 22, 16, [("RS485_A", "left", 3, "bidirectional"), ("RS485_B", "left", 5, "bidirectional"),
                                      ("SDI12_DATA", "left", 7, "bidirectional"), ("RS485_DE", "right", 3, "input"),
                                      ("RS485_TX", "right", 5, "input"), ("RS485_RX", "right", 7, "output"),
                                      ("SDI12_OE", "right", 9, "input"), ("SDI12_TX", "right", 11, "input"),
                                      ("SDI12_RX", "right", 13, "output")])
    mc = R0.block(M, 64, 18, 22, 44, [("VIN_DET", "left", 4, "input"), ("VIN_SENSE", "left", 6, "input"),
                                      ("RS485_DE", "left", 31, "output"),
                                      ("RS485_TX", "left", 33, "output"), ("RS485_RX", "left", 35, "input"),
                                      ("SDI12_OE", "left", 37, "output"), ("SDI12_TX", "left", 39, "output"),
                                      ("SDI12_RX", "left", 41, "input"), ("COMP_OUT", "right", 4, "input"),
                                      ("WD_EXC_DRV", "right", 6, "output"), ("WD_EXC_SENSE", "right", 8, "input"),
                                      ("WD_SIG", "right", 10, "input")])
    sn = R0.block(S, 96, 18, 16, 14, [("COMP_OUT", "left", 4, "output"), ("WD_EXC_DRV", "left", 6, "input"),
                                      ("WD_EXC_SENSE", "left", 8, "output"), ("WD_SIG", "left", 10, "output")])
    R0.wire("VIN_DET", pw["VIN_DET"], mc["VIN_DET"])
    R0.wire("VIN_SENSE", pw["VIN_SENSE"], mc["VIN_SENSE"])
    for name in ("RS485_DE", "RS485_TX", "RS485_RX", "SDI12_OE", "SDI12_TX", "SDI12_RX"):
        R0.wire(name, km[name], mc[name])
    for name in ("COMP_OUT", "WD_EXC_DRV", "WD_EXC_SENSE", "WD_SIG"):
        R0.wire(name, mc[name], sn[name])
    R0.wire("VIN_RAW", j["1"], (22, 38), (22, 21), pw["VIN_RAW"])
    R0.wire("GND", j["2"], (17, 39))
    R0.pwr("GND", (17, 39), d="right")
    R0.wire("RS485_A", j["3"], (26, 40), (26, 49), km["RS485_A"])
    R0.wire("RS485_B", j["4"], (25, 41), (25, 51), km["RS485_B"])
    R0.wire("SDI12_DATA", j["5"], (24, 42), (24, 53), km["SDI12_DATA"])
    R0.wire("Earth", j["6"], (16, 43), (16, 45))
    R0.pwr("Earth", (16, 45))
    for k in range(3):
        R0.part(f"H{k + 1}", "Mechanical:MountingHole", "M3", (40 + 10 * k, 74), fields="r",
                fp="MountingHole:MountingHole_3.2mm_M3", in_bom=False)
    R0.text("Mounting holes (no electrical connection; the boss is plastic)", (38, 70.5), size=1.0)


# ==========================================================================
def write_lib(D):
    node = ["kicad_symbol_lib", ["version", "20241209"], ["generator", Q("kicad_symbol_editor")],
            ["generator_version", Q("9.0")]] + list(D.custom.values())
    (PCB / "WindBoard.kicad_sym").write_text(dump(node) + "\n", encoding="utf-8")
    table = ('(sym_lib_table\n\t(version 7)\n\t(lib (name "WindBoard")(type "KiCad")'
             '(uri "${KIPRJMOD}/WindBoard.kicad_sym")(options "")(descr "05103 board project symbols"))\n)\n')
    (PCB / "sym-lib-table").write_text(table, encoding="utf-8")


def main():
    D = Design()
    P, M, S, K = power_sheet(D), mcu_sheet(D), sensor_sheet(D), comm_sheet(D)
    root_sheet(D, P, M, S, K)
    expected = {}
    for sh in D.sheets + [D.root]:
        sh.finalize()
        expected.update(sh.expected)
    for sh in D.sheets:
        (PCB / sh.file).write_text(dump(sh.to_node()) + "\n", encoding="utf-8")
    (PCB / D.root.file).write_text(dump(D.root.to_node()) + "\n", encoding="utf-8")
    write_lib(D)
    with open(PCB / "tools" / "expected_nets.txt", "w", encoding="utf-8") as f:
        for (ref, pin), net in sorted(expected.items()):
            f.write(f"{ref}\t{pin}\t{net}\n")
    parts = {r for r, _ in expected}
    print("sheets:", ", ".join(s.file for s in D.sheets), "| components:", len(parts),
          "| wires:", sum(len(s.wires) for s in D.sheets + [D.root]))


if __name__ == "__main__":
    main()
