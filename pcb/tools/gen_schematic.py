"""
Generator for the KiCad schematic of the RM Young 05103 interface board (rev 0.3).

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
FP_R2512 = "Resistor_SMD:R_2512_6332Metric"
FP_C0603 = "Capacitor_SMD:C_0603_1608Metric"
FP_C0805 = "Capacitor_SMD:C_0805_2012Metric"
FP_C1206 = "Capacitor_SMD:C_1206_3216Metric"
FP_C1210 = "Capacitor_SMD:C_1210_3225Metric"
FP_TP = "TestPoint:TestPoint_Pad_D1.5mm"
FP_SOD323 = "Diode_SMD:D_SOD-323"
IC_FIELDS = ((-4, -3.3, "left"), (-4, -2.5, "left"))
TP_RIGHT = ((2.2, 0, "left"), (4.6, 0, "left"))      # test point rotated to point right


class Design:
    project = "pcb"
    date = "2026-12-03"
    rev = "0.3"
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
           "Charger: R103 limits the charge current (27 mA at 28 V, 8 mA at 9 V, works down to ~7.6 V); U102 caps the bank: "
           "1.193 V x (1 + R104/R106) = 6.59 V, minus D103 = ~6.2 V.\n"
           "Bank 0 -> 6.1 V: 1.8 s at 9 V, 0.35 s at 24 V. Refill 5.5 -> 6.1 V: 0.3 s at 9 V.   "
           "U103 TPS62842DGR (leaded): VSET 909R = 2.0 V, read once at start-up (STM32L0 with BOR on needs >= 1.8 V).\n"
           "R107 / R109 are 0R links for measuring the bank current and the 2.0 V rail current. "
           "No bank monitor: the MCU measures VDD with VREFINT (VDD follows the bank once it is below ~2.1 V).",
           (6, 6), size=1.3)
    # ---------------- input protection
    P.text("INPUT PROTECTION", (6, 15.5), size=1.5, bold=True)
    P.hlabel("VIN_RAW", (10, 20), "left", "input")
    f101 = P.two("F101", "Device:Polyfuse", "PTC 100mA 60V", (13.5, 20), horizontal=True,
                 fp="Fuse:Fuse_1812_4532Metric", notes="e.g. Bourns MF-MSMF010-2")
    d101 = P.diode("D101", "Device:D_Schottky", "SS16", (19, 20), "right", fp="Diode_SMD:D_SMA",
                   notes="reverse-polarity protection")
    d102 = P.diode("D102", "Device:D_Zener", "SMBJ28A", (24, 23.5), "up", fp="Diode_SMD:D_SMB",
                   notes="TVS, 28 V standoff (unidirectional)")
    fb101 = P.two("FB101", "Device:FerriteBead", "600R@100MHz", (29, 20), horizontal=True,
                  fp="Inductor_SMD:L_0805_2012Metric")
    P.wire("VIN_RAW", (10, 20), f101["1"])
    P.wire("VIN_F", f101["2"], d101["A"])
    P.wire("VIN_D", d101["K"], fb101["1"])
    P.wire("VIN_D", (24, 20), d102["K"])
    P.pwr("GND", d102["A"])
    c101 = C(P, "C101", "1uF 50V", (34, 23), fp=FP_C1206)
    c102 = C(P, "C102", "100nF 50V", (40, 23))
    # ---------------- 5 V LDO + VIN detect
    P.text("5 V LDO FOR RS-485 / SDI-12, VIN DETECT", (54, 15.5), size=1.5, bold=True)
    u101 = P.part("U101", "WindBoard:TPS7A16_DGN", "TPS7A1650 (5.0 V)", (62, 21), fields=IC_FIELDS,
                  notes="fixed 5.0 V version, pin 2 = DNC")
    P.wire("VIN_P", fb101["2"], u101["IN"])
    for c in (c101, c102):
        P.wire("VIN_P", (c.x, 20), c["1"])
        P.pwr("GND", c["2"])
    P.flag((44, 20))
    TP(P, "TP101", "VIN", (46, 20))
    P.wire("VIN_P", u101["EN"], (55, 22), (55, 20))
    P.nc(u101["FB/DNC"], u101["DELAY"])
    P.pwr("GND", u101["GND"])
    c103 = C(P, "C103", "2.2uF 16V", (71, 23), fp=FP_C0805)
    c104 = C(P, "C104", "100nF", (77, 23))
    r101 = R(P, "R101", "680k", (86, 23))
    r102 = R(P, "R102", "430k", (86, 30))
    P.wire("VCOMM", u101["OUT"], (86, 20), r101["1"])
    for c in (c103, c104):
        P.wire("VCOMM", (c.x, 20), c["1"])
        P.pwr("GND", c["2"])
    TP(P, "TP102", "VCOMM", (80, 20))
    P.pwr("VCOMM", (83, 20))
    # VIN_DET = VCOMM x 0.39 = 1.94 V; U101 PG (open drain, DELAY open) pulls it low as soon as VCOMM < ~90 %
    P.wire("VIN_DET", r101["2"], r102["1"])
    P.wire("VIN_DET", u101["PG"], (68, 22), (68, 27.5), (86, 27.5))
    P.wire("VIN_DET", (86, 26), (92, 26))
    P.hlabel("VIN_DET", (92, 26), "right", "output")
    P.pwr("GND", r102["2"])
    P.text("U101 PG pulls VIN_DET low once VCOMM < ~90 %:\n~0.3 s after VIN is removed while the MCU runs (no extra parts)",
           (52, 28.8), size=1.0)
    # ---------------- charger
    P.text("BANK CHARGER (resistor-limited, LDO sets the end voltage)", (46, 35.5), size=1.5, bold=True)
    r103 = R(P, "R103", "1k 1W", (51, 40), h=True, fp=FP_R2512,
             notes="charge-current limit, pulse rated: max 0.73 W at 28 V into an empty (or shorted) bank")
    P.wire("VIN_P", (48, 20), (48, 40), r103["1"])
    c105 = C(P, "C105", "1uF 50V", (56, 43), fp=FP_C1206, fields="l")
    u102 = P.part("U102", "WindBoard:TPS7A16_DGN", "TPS7A1601 (adj.)", (63, 41), fields=IC_FIELDS)
    P.wire("CHG_IN", r103["2"], u102["IN"])
    P.wire("CHG_IN", (56, 40), c105["1"])
    P.pwr("GND", c105["2"])
    P.flag((54, 40))
    P.wire("CHG_IN", u102["EN"], (57, 42), (57, 40))
    P.nc(u102["PG"], u102["DELAY"])
    P.pwr("GND", u102["GND"])
    r104 = R(P, "R104", "1.1M 1%", (74, 43))
    r105 = R(P, "R105", "1.91M DNP", (79, 43), dnp=True,
             notes="fit for the Murata DMH supercap option: Vout ~4.6 V")
    r106 = R(P, "R106", "243k 1%", (74, 48))
    c106 = C(P, "C106", "2.2uF 16V", (85, 43), fp=FP_C0805)
    d103 = P.diode("D103", "Device:D", "BAS116", (91, 40), "right", fp=FP_SOD323,
                   notes="blocks reverse current from the bank, pA leakage")
    P.wire("CHG_OUT", u102["OUT"], d103["A"])
    for p in (r104["1"], r105["1"], c106["1"]):
        P.wire("CHG_OUT", (p.x, 40), p)
    P.pwr("GND", c106["2"])
    P.wire("CHG_FB", r104["2"], r106["1"])
    P.wire("CHG_FB", r105["2"], (79, 45.5), (74, 45.5))
    P.wire("CHG_FB", u102["FB/DNC"], (71, 41), (71, 45.5), (74, 45.5))
    P.pwr("GND", r106["2"])
    # ---------------- VBANK node + buck
    r107 = R(P, "R107", "0R", (104, 40), h=True, notes="link: measure bank current")
    P.wire("VBANK", d103["K"], r107["1"])
    P.pwr("VBANK", (96, 40))
    P.flag((98.5, 40))
    TP(P, "TP103", "VBANK", (100.5, 40))
    P.text("2.0 V BUCK", (106, 35.5), size=1.5, bold=True)
    c107 = C(P, "C107", "10uF 10V", (108, 43), fp=FP_C0805)
    u103 = P.part("U103", "WindBoard:TPS62842_DGR", "TPS62842DGRR", (117, 41), fields=IC_FIELDS)
    P.wire("BUCK_IN", r107["2"], u103["VIN"])
    P.wire("BUCK_IN", (108, 40), c107["1"])
    P.pwr("GND", c107["2"])
    P.flag((110, 40))
    P.wire("BUCK_IN", u103["EN"], (111, 41), (111, 40))
    P.pwr("GND", u103["MODE"])
    P.pwr("GND", u103["GND"])
    r108 = R(P, "R108", "909R 1%", (119, 46.5),
             notes="TPS62842 VSET: 909R = 2.0 V (GND = 1.8 V). Read once at start-up; keep < 100 pF on VSET")
    P.wire("VSET", u103["VSET"], r108["1"])
    P.pwr("GND", r108["2"])
    l101 = P.two("L101", "Device:L", "2.2uH", (126, 40), horizontal=True, fields="t",
                 fp="Inductor_SMD:L_Murata_DFE201610P", notes="Murata DFE201610E-2R2M")
    P.wire("SW", u103["SW"], l101["1"])
    r109 = R(P, "R109", "0R", (137, 40), h=True, notes="link: measure 2.0 V rail current")
    P.wire("BUCK_OUT", l101["2"], r109["1"])
    P.wire("BUCK_OUT", u103["VOS"], (130, 41), (130, 40))
    c108 = C(P, "C108", "10uF 6.3V", (133, 43), fp=FP_C0805)
    P.wire("BUCK_OUT", (133, 40), c108["1"])
    P.pwr("GND", c108["2"])
    c109 = C(P, "C109", "100nF", (141, 43))
    P.wire("+2V0", r109["2"], (148, 40))
    P.wire("+2V0", (141, 40), c109["1"])
    P.pwr("GND", c109["2"])
    P.flag((144, 40))
    TP(P, "TP104", "+2V0", (146, 40))
    P.pwr("+2V0", (148, 40))
    # ---------------- MLCC bank
    P.text("MLCC ENERGY BANK  C110-C139: 30 x 47 uF 16 V X5R 1210 (Samsung CL32A476MOJNNNE), ~6.2 V.\n"
           "Back side, >= 5 mm from holes/edges, long side parallel to the short board edge. "
           "C140 = Murata DMH supercap option (DNP, fit R105).", (96, 49.5), size=1.27)
    P.wire("VBANK", (94, 40), (94, 64))
    for row in range(2):
        yv = 54 + 10 * row
        xs = [96 + 3.5 * k for k in range(15)]
        if row == 0:
            xs.append(96 + 3.5 * 15)
        for k, x in enumerate(xs):
            i = row * 15 + k
            if k < 15:
                c = C(P, f"C{110 + i}", "47uF 16V", (x, yv + 3), fp=FP_C1210, hide_value=True,
                      notes="Samsung CL32A476MOJNNNE, X5R 1210")
            else:
                c = P.two("C140", "Device:C_Polarized", "DMH 35mF DNP", (x, yv + 3), dnp=True, fp="",
                          notes="Murata DMHA14R5V353M4ATA0, 20x20 mm; fit R105 (4.6 V)")
            P.wire("VBANK", (x, yv), c["1"])
            P.wire("GND", c["2"], (x, yv + 6))
        P.wire("VBANK", (94, yv), (xs[-1], yv))
        P.wire("GND", (xs[0], yv + 6), (xs[-1], yv + 6))
        P.pwr("GND", (xs[0], yv + 6))
    # ---------------- earth options
    ex = -44                        # block sits in the lower-left corner
    P.box(50 + ex, 55, 80 + ex, 76, "EARTH (mounting post, shield) TO GND")
    P.text("R114 + C142 fitted; R115 (0R) or D104 (TVS/GDT) as options after EMC test", (50.5 + ex, 57.3), size=1.0)
    parts = [R(P, "R114", "1M", (57 + ex, 67), fp=FP_R0805), C(P, "C142", "4.7nF 2kV", (62 + ex, 67),
                                                              fp="Capacitor_SMD:C_1808_4520Metric"),
             R(P, "R115", "0R DNP", (68 + ex, 67), fp=FP_R1206, dnp=True),
             P.diode("D104", "Device:D_TVS", "TVS/GDT DNP", (74 + ex, 67), "up", fp="Diode_SMD:D_SMB", dnp=True)]
    P.wire("Earth", (54 + ex, 64), (74 + ex, 64))
    P.wire("GND", (52 + ex, 70), (74 + ex, 70))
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
           "PA0 = VIN_DET (high = VIN present, falls ~0.3 s after VIN goes; confirm a rising edge with the ADC, > 1.6 V).\n"
           "ADC (VREF+ = VDDA in LQFP48): WD_SIG (IN4) / WD_EXC_SENSE (IN1) = pot ratio; VDD via VREFINT = bank "
           "end-of-charge check. PB2 supplies VIO_COMM through R202 (level-shifter A side) only while VIN is present.\n"
           "Keep the footprint U0-compatible: pins 1 and 36 to VDD.", (6, 6), size=1.3)
    u = M.part("U201", "MCU_ST_STM32L0:STM32L071CZTx", "STM32L071CZT6", (80, 55),
               fields=((-6.5, 16.6, "left"), (-6.5, 17.5, "left")))
    # supplies
    for num, x in (("1", 78), ("24", 79), ("48", 80)):
        M.wire("+2V0", u[num], (x, 34))
    M.wire("+2V0", (80, 34), (55, 34))
    M.pwr("+2V0", (55, 34))
    for ref, val, x, fp in (("C201", "100nF", 57, FP_C0603), ("C202", "100nF", 61.5, FP_C0603),
                            ("C203", "100nF", 66, FP_C0603), ("C204", "4.7uF", 70.5, FP_C0805)):
        c = C(M, ref, val, (x, 36.5), fp=fp)
        M.wire("+2V0", (x, 34), c["1"])
        M.pwr("GND", c["2"])
    M.wire("+2V0", u["VDDIO2"], (82, 37), (84, 37))
    M.pwr("+2V0", (84, 37))
    fb = M.two("FB201", "Device:FerriteBead", "BLM18PG221", (96, 30), horizontal=True,
               fp="Inductor_SMD:L_0603_1608Metric")
    M.wire("VDDA", u["VDDA"], (81, 30), fb["1"])
    M.flag((84, 30))
    for ref, val, x in (("C205", "1uF", 87), ("C206", "10nF", 91)):
        c = C(M, ref, val, (x, 32.5))
        M.wire("VDDA", (x, 30), c["1"])
        M.pwr("GND", c["2"])
    M.wire("+2V0", fb["2"], (99, 30))
    M.pwr("+2V0", (99, 30))
    M.wire("GND", u["23"], (80, 73))
    M.wire("GND", u["VSSA"], (81, 72), (80, 72))
    M.pwr("GND", (80, 73))
    # reset, boot
    M.wire("NRST", u["NRST"], (64, 42))
    M.label("NRST", (64, 42), "left")
    c207 = C(M, "C207", "100nF", (66, 43.5), fields="l")
    M.pwr("GND", c207["2"])
    M.wire("BOOT0", u["BOOT0"], (70, 44))
    r201 = R(M, "R201", "10k", (70, 45.5), fields="l")
    M.pwr("GND", r201["2"])
    # LSE crystal
    y201 = M.part("Y201", "Device:Crystal", "32.768kHz", (51.5, 56), fields=((-2, -0.5, "right"), (-2, 0.5, "right")),
                  fp="Crystal:Crystal_SMD_2012-2Pin_2.0x1.2mm", notes="CL = 6 pF, ESR <= 70k (check LSE drive)")
    M.wire("OSC32_IN", u["PC14"], (50, 50), y201["1"])
    M.wire("OSC32_OUT", u["PC15"], (53, 51), y201["2"])
    c208 = C(M, "C208", "8.2pF C0G", (50, 58.5), fields="l")
    c209 = C(M, "C209", "8.2pF C0G", (53, 58.5))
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
                            ("PA4", "WD_SIG", "input"), ("PA6", "WD_EXC_DRV", "output")):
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
                          "PB14", "PB15", "PA5", "PA7", "PA8", "PA11", "PA12", "PA15")))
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
           "Coil: R301/R302 + D303/D304 limit the current at high speed (up to ~16 V p-p), C301 + R301/R302 = RC low-pass "
           "~170 Hz; CMP_N biased at VDD/2 (R303/R304);\n"
           "TLV3691 (17 mV hysteresis) gives COMP_OUT, counted by LPTIM1 in Stop mode. ESD on the coil wires: R301/R302 "
           "(1206, no flash-over) limit 8 kV to 17 mA into D303/D304, C302 and the TLV3691 input clamps.\n"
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
    esd_note = ("1206 so an 8 kV hand-ESD does not flash over the resistor; it limits the ESD current to "
                "<= 17 mA into D303/D304, C302 and the TLV3691 input clamps (no separate ESD part)")
    r301 = R(S, "R301", "470k", (60, 26), h=True, fp=FP_R1206, notes=esd_note)
    r302 = R(S, "R302", "470k", (60, 33), h=True, fp=FP_R1206, notes=esd_note)
    S.wire("COIL_P", x["WS+"], r301["1"])
    S.wire("COIL_N", x["WS-"], r302["1"])
    c301 = C(S, "C301", "1nF C0G", (65, 29.5))
    d303 = S.diode("D303", "Device:D", "BAS116", (71, 29.5), "up", fp=FP_SOD323)
    d304 = S.diode("D304", "Device:D", "BAS116", (77, 29.5), "down", fp=FP_SOD323)
    u301 = S.part("U301", "WindBoard:TLV3691", "TLV3691DCKR", (93, 29), fields=((1.5, -3.2, "left"), (1.5, 3.4, "left")))
    S.wire("CMP_P", r301["2"], (86, 26), (86, 28), u301["1"])
    S.wire("CMP_N", r302["2"], (86, 33), (86, 30), u301["3"])
    for p in (c301, d303, d304):
        top, bot = sorted(p.pins, key=lambda q: q.y)
        S.wire("CMP_P", (p.x, 26), top)
        S.wire("CMP_N", bot, (p.x, 33))
    r303 = R(S, "R303", "22M", (76, 38), h=True, fields="b")
    S.pwr("+2V0", r303["1"])
    S.wire("CMP_N", (80, 33), (80, 38), r303["2"])
    r304 = R(S, "R304", "22M", (80, 40.5))
    S.wire("CMP_N", (80, 38), r304["1"])
    S.pwr("GND", r304["2"])
    c302 = C(S, "C302", "100nF", (84, 40.5))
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
    c303 = C(S, "C303", "100nF", (97, 37))
    S.pwr("+2V0", c303["1"])
    S.pwr("GND", c303["2"])
    # ---- wind direction
    S.text("WIND DIRECTION", (47, 45.5), size=1.5, bold=True)
    d305 = S.diode("D305", "Device:D_TVS", "ESD 5V", (51, 51.5), "up", fp="Diode_SMD:D_0402_1005Metric",
                   notes="TPD1E01B04 (bidirectional ESD); footprint placeholder")
    d306 = S.diode("D306", "Device:D_TVS", "ESD 5V", (51, 57.5), "up", fp="Diode_SMD:D_0402_1005Metric",
                   notes="TPD1E01B04 (bidirectional ESD); footprint placeholder")
    r308 = R(S, "R308", "1k", (62, 50), h=True)
    S.wire("POT_WIPER", x["WIPER"], r308["1"])
    S.pwr("GND", d305["A2"])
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
    S.pwr("GND", d306["A2"])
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
           "F401/F402 trip on a 24-28 V miswire (the MAX3471 itself is not fault protected).\n"
           "SDI-12 v1.4 (appendix A): U403 3-state driver, 510R + 7.5 V zener + 1k (+/-28 V miswire OK), U404 receiver; "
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
    ptc_note = "Bourns MF-MSMF010-2 (as F101): 0.1 A hold, 60 V; trips on a 24-28 V miswire while D401 clamps"
    f401 = K.two("F401", "Device:Polyfuse", "PTC 100mA 60V", (94, 27), horizontal=True, fields="t",
                 fp="Fuse:Fuse_1812_4532Metric", notes=ptc_note)
    f402 = K.two("F402", "Device:Polyfuse", "PTC 100mA 60V", (94, 30), horizontal=True, fields="b",
                 fp="Fuse:Fuse_1812_4532Metric", notes=ptc_note)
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
    r405 = R(K, "R405", "200k", (55, 68.5))
    c406 = C(K, "C406", "3.3nF", (60, 68.5), notes="C0G")
    r406 = R(K, "R406", "1k 1W", (69, 67), h=True, fp=FP_R2512, notes="survives 28 V on the data line")
    K.wire("SDI_NODE", r404["2"], r406["1"])
    for p in (d402["A"], r405["2"], c406["2"]):
        K.pwr("GND", p)
    d403 = K.diode("D403", "Device:D_TVS", "SMAJ30CA", (75, 68.5), "up", fp="Diode_SMD:D_SMA",
                   notes="TVS 30 V standoff, bidirectional: -28 V is blocked, R406 + D402 take 27 mA")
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
        c = C(K, ref, "100nF", (86 + 7 * i, 94), notes=note)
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
    R0.text("RM YOUNG 05103 SMART INTERFACE BOARD - schematic rev 0.3 (generated by pcb/tools/gen_schematic.py)\n"
            "Board 51 x 77 mm, 3 x M3 holes 3.5 mm from the edges: (3.5, 3.5) (47.5, 3.5) (25.5, 73.5); boss 7 mm.\n"
            "SMD parts on the back side (max 6 mm, less at the two box screw heads); front: terminal, wire holes, SWD pads.\n"
            "Design basis: docs/forstudie.md. Symbol descriptions marked VERIFY must be checked before layout.",
            (6, 6), size=1.3)
    j = R0.part("J101", "Connector:Screw_Terminal_01x06", "Field terminal", (12, 40), mirror="y",
                fp="TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-6-5.08_1x06_P5.08mm_Horizontal",
                fields=((0, -4.6, None), (0, -3.7, None)))
    R0.text("J101 (to the logger)\n1  VIN 9-28 V\n2  GND\n3  RS-485 A\n4  RS-485 B\n5  SDI-12 data\n6  EARTH / shield",
            (6, 50), size=1.27)
    pw = R0.block(P, 30, 18, 22, 14, [("VIN_RAW", "left", 3, "input"), ("VIN_DET", "right", 4, "output")])
    km = R0.block(K, 30, 46, 22, 16, [("RS485_A", "left", 3, "bidirectional"), ("RS485_B", "left", 5, "bidirectional"),
                                      ("SDI12_DATA", "left", 7, "bidirectional"), ("RS485_DE", "right", 3, "input"),
                                      ("RS485_TX", "right", 5, "input"), ("RS485_RX", "right", 7, "output"),
                                      ("SDI12_OE", "right", 9, "input"), ("SDI12_TX", "right", 11, "input"),
                                      ("SDI12_RX", "right", 13, "output")])
    mc = R0.block(M, 64, 18, 22, 44, [("VIN_DET", "left", 4, "input"), ("RS485_DE", "left", 31, "output"),
                                      ("RS485_TX", "left", 33, "output"), ("RS485_RX", "left", 35, "input"),
                                      ("SDI12_OE", "left", 37, "output"), ("SDI12_TX", "left", 39, "output"),
                                      ("SDI12_RX", "left", 41, "input"), ("COMP_OUT", "right", 4, "input"),
                                      ("WD_EXC_DRV", "right", 6, "output"), ("WD_EXC_SENSE", "right", 8, "input"),
                                      ("WD_SIG", "right", 10, "input")])
    sn = R0.block(S, 96, 18, 16, 14, [("COMP_OUT", "left", 4, "output"), ("WD_EXC_DRV", "left", 6, "input"),
                                      ("WD_EXC_SENSE", "left", 8, "output"), ("WD_SIG", "left", 10, "output")])
    R0.wire("VIN_DET", pw["VIN_DET"], mc["VIN_DET"])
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
