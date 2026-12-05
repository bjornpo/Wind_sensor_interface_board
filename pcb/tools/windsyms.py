"""Project symbol library "WindBoard" for the 05103 interface board.

Symbols are either copies of KiCad library symbols with the right graphics (comparator
triangle, RS-485 transceiver with driver/receiver drawn inside) or drawn here. All
drawing coordinates are in screen grid units (G = 2.54 mm, y down) via kisch.g_* helpers.
"""
from __future__ import annotations

import copy

from kisch import (Q, g_arc, g_circle, g_pin, g_poly, g_rect, g_text, symdef)
from kisexpr import child, children

TI = "https://www.ti.com/lit/ds/symlink/"


def _rename(sym, old, new):
    s = copy.deepcopy(sym)
    s[1] = Q(new)
    for sub in children(s, "symbol"):
        sub[1] = Q(new + sub[1][len(old):])
    return s


def _set_prop(sym, key, value, hide=None):
    for p in children(sym, "property"):
        if p[1] == key:
            p[2] = Q(value)
            return
    raise KeyError(key)


def _copy(libs, lib, name, new, value, footprint, datasheet, desc):
    s = _rename(libs.get(lib, name), name, new)
    _set_prop(s, "Value", value)
    _set_prop(s, "Footprint", footprint)
    _set_prop(s, "Datasheet", datasheet)
    _set_prop(s, "Description", desc)
    return s


def power_symbol(libs, new_name):
    """Copy of power:+5V renamed (the net name is the value)."""
    base = libs.get("power", "+5V")

    def rename(node):
        if isinstance(node, list):
            return [rename(c) for c in node]
        if isinstance(node, Q) and "+5V" in node:
            return Q(node.replace("+5V", new_name))
        return node
    s = rename(base)
    s[1] = Q(new_name)
    return s


# --------------------------------------------------------------------------
def tlv3691():
    """Comparator triangle with hysteresis mark. TLV3691 DCK (SC70-5) pinout from datasheet
    SBOS694A, section 5: 1 IN+, 2 GND (V-), 3 IN-, 4 OUT (push-pull), 5 VCC."""
    gr = [g_poly([(-3, -3), (3, 0), (-3, 3), (-3, -3)], fill="background"),
          g_rect(-0.3, -0.35, 0.3, 0.35, width=0.2),
          g_poly([(-0.75, 0.35), (-0.3, 0.35)], width=0.2), g_poly([(0.3, -0.35), (0.75, -0.35)], width=0.2)]
    pins = [g_pin("1", "+", "input", -4, -1, "right", 1), g_pin("3", "-", "input", -4, 1, "right", 1),
            g_pin("4", "", "output", 4, 0, "left", 1),
            g_pin("5", "", "power_in", 0, -3, "down", 1.5), g_pin("2", "", "power_in", 0, 3, "up", 1.5)]
    return symdef("TLV3691", "U", "TLV3691", "Package_TO_SOT_SMD:SOT-353_SC-70-5", TI + "tlv3691.pdf",
                  "75 nA nanopower comparator, push-pull output, 17 mV hysteresis, SC70-5 (DCK)", gr, pins,
                  ref_at=(1.5, -3.2), val_at=(1.5, 3.4), ref_just="left", val_just="left", pin_name_offset=0.5)


def max3471(libs):
    """RS-485 transceiver drawn with driver and receiver (Interface_UART:LTC2850xS8 graphics).
    Pinout 1 RO, 2 ~RE, 3 DE, 4 DI, 5 GND, 6 A, 7 B, 8 VCC (standard MAX485 pinout; VERIFY
    against the MAX3471 datasheet before layout)."""
    return _copy(libs, "Interface_UART", "LTC2850xS8", "MAX3471", "MAX3471",
                 "Package_SO:MSOP-8_3x3mm_P0.65mm",
                 "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX3471.pdf",
                 "1.6 uA half-duplex RS-485 transceiver, true fail-safe receiver, 1/8 unit load, 2.5-5.5 V, uMAX-8")


def txu0101():
    """1-bit fixed-direction level translator A -> BY with output enable, drawn as a buffer.
    SC70-6 (DCK): 1 VCCA, 2 GND, 3 A, 4 BY, 5 OE, 6 VCCB."""
    gr = [g_rect(-3, -4, 3, 4, fill="background"),
          g_poly([(-1, 0.2), (-1, 1.8), (0.8, 1), (-1, 0.2)], width=0.254),
          g_poly([(-1.6, 1), (-1, 1)]), g_poly([(0.8, 1), (1.3, 1)]),
          g_poly([(-1.5, -1), (-0.1, -1), (-0.1, 0.6)])]
    pins = [g_pin("3", "A", "input", -4, 1, "right", 1), g_pin("5", "OE", "input", -4, -1, "right", 1),
            g_pin("4", "BY", "output", 4, 1, "left", 1),
            g_pin("1", "VCCA", "power_in", -2, -5, "down", 1), g_pin("6", "VCCB", "power_in", 2, -5, "down", 1),
            g_pin("2", "GND", "power_in", 0, 5, "up", 1)]
    return symdef("TXU0101", "U", "TXU0101", "Package_TO_SOT_SMD:SOT-363_SC-70-6", TI + "txu0101.pdf",
                  "Single-bit fixed-direction level translator A->B, 3-state output (OE referenced to VCCA), "
                  "Ioff/VCC isolation, SC70-6 (DCK)", gr, pins, ref_at=(-3, -6.3), val_at=(-3, -5.5),
                  ref_just="left", val_just="left")


def tps7a16():
    """60 V 5 uA-Iq LDO, MSOP-8 PowerPAD (DGN): 1 OUT, 2 FB/DNC, 3 PG, 4 GND, 5 EN, 6 NC,
    7 DELAY, 8 IN, 9 thermal pad (stacked on GND). VREF 1.193 V (SBVS171F, 6.5)."""
    gr = [g_rect(-4, -2, 4, 3, fill="background"), g_text("LDO", 0, 0.5, size=1.27, bold=True)]
    pins = [g_pin("8", "IN", "power_in", -5, -1, "right", 1), g_pin("5", "EN", "input", -5, 1, "right", 1),
            g_pin("1", "OUT", "power_out", 5, -1, "left", 1), g_pin("2", "FB/DNC", "input", 5, 0, "left", 1),
            g_pin("3", "PG", "open_collector", 5, 1, "left", 1), g_pin("7", "DELAY", "passive", 5, 2, "left", 1),
            g_pin("4", "GND", "power_in", 0, 4, "up", 1), g_pin("9", "EP", "passive", 0, 4, "up", 1, hidden=True),
            g_pin("6", "NC", "no_connect", -4, 2, "right", 0, hidden=True)]
    return symdef("TPS7A16_DGN", "U", "TPS7A16", "Package_SO:MSOP-8-1EP_3x3mm_P0.65mm_EP1.68x1.88mm",
                  TI + "tps7a16.pdf", "60 V, 100 mA, 5 uA-Iq LDO, MSOP-8 PowerPAD (DGN). Fixed versions: "
                  "pin 2 = DNC. TPS7A1601: Vout = 1.193 V * (1 + R1/R2)", gr, pins,
                  ref_at=(-4, -3.3), val_at=(-4, -2.5), ref_just="left", val_just="left")


def ldo_sot223():
    """3-pin high-voltage LDO in SOT-223 with the pinout 1 VIN, 2 GND (= tab), 3 VOUT. Fits the
    ICW1261A50S3GQ1 (Hefei Aichuang, 65 V abs max, 2.3 uA Iq, 150 mA, AEC-Q100 grade 1; datasheet
    ICW1261-Q1 Rev 1.0, pin configuration page 4) and the Microchip MCP1792T-5002H/DB (70 V abs max,
    25 uA Iq, 100 mA; DS20006229D, Package Types). KiCad footprint SOT-223-3_TabPin2 numbers the tab 2."""
    gr = [g_rect(-4, -2, 4, 3, fill="background"), g_text("LDO", 0, 0.5, size=1.27, bold=True)]
    pins = [g_pin("1", "IN", "power_in", -5, -1, "right", 1), g_pin("3", "OUT", "power_out", 5, -1, "left", 1),
            g_pin("2", "GND", "power_in", 0, 4, "up", 1)]
    return symdef("LDO_SOT223", "U", "LDO_SOT223", "Package_TO_SOT_SMD:SOT-223-3_TabPin2",
                  "https://www.lcsc.com/product-detail/C19271479.html",
                  "High-voltage 3-pin LDO, SOT-223, 1 VIN / 2 GND (tab) / 3 VOUT: ICW1261A50S3GQ1 "
                  "(65 V, 2.3 uA Iq, 150 mA) or Microchip MCP1792T-5002H/DB (70 V, 25 uA Iq, 100 mA)", gr, pins,
                  ref_at=(-4, -3.3), val_at=(-4, -2.5), ref_just="left", val_just="left")


def tps62842():
    """60 nA-Iq buck, HVSSOP-8 (DGR, leaded, hand-solderable): 1 VOS, 2 SW, 3 MODE, 4 VSET, 5 EN, 6 VIN,
    7 NC, 8 GND, 9 thermal pad (stacked on GND). The TPS62840 (1.9 V possible) only comes in SON-8 1.5 x 2 mm
    (DLC) and WCSP; the DGR parts are the TPS62841 (0.8-1.55 V) and TPS62842 (1.8, 2.0, 2.2, 2.4-3.6 V)
    (SLVSEC6D, table 1). Same datasheet, same 60 nA Iq."""
    gr = [g_rect(-4, -2, 4, 3, fill="background"), g_text("BUCK", 0, -1, size=1.27, bold=True)]
    pins = [g_pin("6", "VIN", "power_in", -5, -1, "right", 1), g_pin("5", "EN", "input", -5, 0, "right", 1),
            g_pin("2", "SW", "output", 5, -1, "left", 1), g_pin("1", "VOS", "input", 5, 0, "left", 1),
            g_pin("3", "MODE", "input", -2, 4, "up", 1), g_pin("8", "GND", "power_in", 0, 4, "up", 1),
            g_pin("9", "EP", "passive", 0, 4, "up", 1, hidden=True), g_pin("4", "VSET", "input", 2, 4, "up", 1),
            g_pin("7", "NC", "no_connect", -4, 2, "right", 0, hidden=True)]
    return symdef("TPS62842_DGR", "U", "TPS62842", "Package_SO:HVSSOP-8-1EP_3x3mm_P0.65mm_EP1.57x1.89mm",
                  TI + "tps62840.pdf", "1.8-6.5 V in, 750 mA step-down converter, 60 nA Iq, output set by a "
                  "resistor on VSET (GND = 1.8 V, 909R = 2.0 V), read once at start-up. HVSSOP-8 (DGR): give the "
                  "thermal pad a ~1 mm via so it can be soldered by hand from the other side", gr, pins,
                  ref_at=(-4, -3.3), val_at=(-4, -2.5), ref_just="left", val_just="left")


def wire_pad():
    """Solder hole for one sensor wire."""
    gr = [g_circle(0, -0.85, 0.35), g_circle(0, -0.85, 0.12, fill="outline")]
    pins = [g_pin("1", "1", "passive", 0, 0, "up", 0.5)]
    return symdef("WirePad", "J", "WirePad", "Connector_Wire:SolderWire-0.5sqmm_1x01_D0.9mm_OD2.1mm", "",
                  "Solder hole for one sensor wire (0.9 mm, fits 22 AWG coil and 28 AWG pot wires)", gr, pins, ref_at=(0.6, -1.6), val_at=(0.6, -0.8),
                  ref_just="left", val_just="left", hide_pin_names=True, hide_pin_numbers=True)


# --------------------------------------------------------------------------
# Illustration of the RM Young 05103 transducers. Pins sit at x = 0, body to the left.
# Pin rows (G below WS+): WS+ 0, WS- 7, WIPER 24, EXC 30, REF 40, EARTH 46.
# --------------------------------------------------------------------------
SENSOR_ROWS = {"WS+": 0, "WS-": 7, "WIPER": 24, "EXC": 30, "REF": 40, "EARTH": 46}


def sensor_05103():
    N_COL, S_COL, GRAY = (230, 70, 70, 0.75), (70, 110, 230, 0.75), (120, 120, 120, 1)
    gr = [g_rect(-34, -5, -2, 50.5, width=0.3, dash=True),
          g_text("WIND SPEED", -33.3, -3.6, size=1.27, bold=True, just="left"),
          g_text("WIND DIRECTION", -33.3, 13.6, size=1.27, bold=True, just="left")]
    # --- propeller (edge-on) on the shaft, with the 6-pole magnet and the pickup coil
    gr += [g_poly([(-33.2, 3.5), (-31.6, 2.8), (-31.6, 4.2), (-33.2, 3.5)], fill="outline"),
           g_poly([(-31, -2.2), (-30.5, 0.5), (-30.3, 3.5), (-30.5, 6.5), (-31, 9.2), (-31.5, 6.5), (-31.7, 3.5),
                   (-31.5, 0.5), (-31, -2.2)], color=GRAY),
           g_text("propeller", -31, 10.4, size=1.0),
           g_poly([(-30.3, 3.5), (-13.6, 3.5)], width=0.6)]
    x0, w = -25.0, 4 / 3
    for i in range(6):
        pole = "N" if i % 2 == 0 else "S"
        gr.append(g_rect(x0 + i * w, 1.6, x0 + (i + 1) * w, 5.4, width=0.2, color=N_COL if pole == "N" else S_COL))
        gr.append(g_text(pole, x0 + (i + 0.5) * w, 2.5, size=1.0, bold=True))
    gr.append(g_text("6-pole magnet, turns with the propeller", -21, 0.6, size=1.0))
    for i in range(4):
        y = 1 + 1.25 * i
        gr.append(g_arc((-11, y), (-11.7, y + 0.625), (-11, y + 1.25)))
    gr += [g_poly([(-11, 1), (-11, 0), (-2, 0)]), g_poly([(-11, 6), (-11, 7), (-2, 7)]),
           g_text("fixed pickup coil, 2 kohm", -9.7, 3.5, size=1.0, just="left"),
           g_text("AC sine, 3 cycles per revolution", -27.5, 7.6, size=1.0, just="left"),
           g_text("0.098 m/s per Hz, 80 mV p-p at low speed", -27.5, 8.8, size=1.0, just="left"),
           g_text("red", -5.5, -0.5, size=1.0), g_text("black", -5.5, 6.5, size=1.0)]
    # --- vane, shaft (mechanical, dashed) and potentiometer
    gr += [g_poly([(-22, 16), (-5, 16)], width=0.45), g_circle(-22.6, 16, 0.6, fill="outline"),
           g_poly([(-9, 16), (-6.5, 12.6), (-5, 12.6), (-5, 16), (-9, 16)], color=GRAY),
           g_text("vane", -17, 14.9, size=1.0),
           g_poly([(-14, 16), (-14, 24)], width=0.3, dash=True),
           g_text("shaft", -13.6, 20, size=1.0, just="left"),
           g_poly([(-14, 24), (-14, 28.6)]),
           g_poly([(-14.45, 28.2), (-13.55, 28.2), (-14, 29.4), (-14.45, 28.2)], fill="outline"),
           g_rect(-20, 29.5, -8, 30.5, width=0.254, fill="background"),
           g_poly([(-14, 24), (-2, 24)]), g_poly([(-8, 30), (-2, 30)]),
           g_poly([(-20, 30), (-22, 30), (-22, 40), (-2, 40)]),
           g_text("10 kohm conductive-plastic pot", -20.6, 32.2, size=1.0, just="left"),
           g_text("355 deg electrical; in the 5 deg gap", -20.6, 33.5, size=1.0, just="left"),
           g_text("the wiper is open (floats)", -20.6, 34.8, size=1.0, just="left"),
           g_text("green", -5.5, 23.5, size=1.0), g_text("white", -5.5, 29.5, size=1.0),
           g_text("black", -5.5, 39.5, size=1.0)]
    # --- mounting post to EARTH GND
    gr += [g_rect(-32, 43, -28, 49.6, width=0.254, color=(160, 160, 160, 0.6)),
           g_poly([(-28, 46), (-2, 46)]),
           g_text("antistatic mounting post", -27.4, 47.4, size=1.0, just="left"),
           g_text("red (EARTH GND)", -6.5, 45.5, size=1.0)]
    pins = [g_pin(str(i + 1), nm, "passive", 0, y, "left", 2)
            for i, (nm, y) in enumerate(SENSOR_ROWS.items())]
    return symdef("Sensor_05103", "X", "RM Young 05103", "", "https://www.youngusa.com/product/wind-monitor/",
                  "Illustration of the 05103 transducers (propeller/magnet/coil, vane/pot, mounting post). "
                  "Not a PCB part.", gr, pins, ref_at=(-34, -6.8), val_at=(-34, -5.9), ref_just="left",
                  val_just="left", hide_pin_names=True, hide_pin_numbers=True, in_bom=False, on_board=False)


def build(libs):
    syms = {"TLV3691": tlv3691(), "MAX3471": max3471(libs), "TXU0101": txu0101(),
            "TPS7A16_DGN": tps7a16(), "LDO_SOT223": ldo_sot223(), "TPS62842_DGR": tps62842(), "WirePad": wire_pad(),
            "Sensor_05103": sensor_05103()}
    for pn in ("+2V0", "VBANK", "VCOMM", "VIO_COMM"):
        syms[pn] = power_symbol(libs, pn)
    return syms
