"""Generate the starting board for pcb.kicad_pcb: outline, mounting holes, mechanical keep-outs,
4-layer stack-up, net classes and the placement of every footprint, from the schematic netlist.

Run with KiCad's own Python (needs the pcbnew module):

    kicad-cli sch export netlist --format kicadxml -o net.xml pcb.kicad_sch
    "C:/Program Files/KiCad/10.0/bin/python.exe" tools/gen_pcb.py net.xml

The script refuses to touch a board that already has tracks or vias, because routing is done by
hand in pcbnew. Pass --force to rebuild anyway (all routing is lost).

Coordinates below are in mm from the top-left corner of the board, seen from the FRONT (the side
with the terminal block, facing the lid). Side "B" = back (facing the enclosure wall), where the
SMD parts sit. Mechanical data come from background/PCB dimensions.txt and the photos; the
screw heads behind the board are only estimated and must be measured. The internal wires are
not a constraint: the whole area between the solder holes and the terminal may be used.
"""
import json
import math
import os
import sys
import xml.etree.ElementTree as ET

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "..", "pcb.kicad_pcb")
PRO = os.path.join(HERE, "..", "pcb.kicad_pro")
FPDIR = os.environ.get("KICAD10_FOOTPRINT_DIR", r"C:/Program Files/KiCad/10.0/share/kicad/footprints")

OX, OY = 100.0, 50.0          # board top-left corner on the drawing sheet (mm)
W, H, R_CORNER = 51.0, 77.0, 3.0
HOLES = {"H1": (3.5, 3.5), "H2": (47.5, 3.5), "H3": (25.5, 73.5)}

# Estimated obstacles behind the board (from 20261202_160113.jpg, +-2 mm). MUST BE MEASURED.
TOP_SCREWS = [(25.5, 2.8), (18.0, 8.5), (33.5, 6.7)]
MID_SCREWS = [(18.6, 45.7), (32.4, 45.7)]
SCREW_HEAD_R = 3.5
# Back-side keep-outs for footprints: the two screw heads in the middle (circles).
MID_SCREW_KEEPOUT_R = 4.5


def mm(v):
    return pcbnew.FromMM(v)


def P(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


# ------------------------------------------------------------------------------------------------
# Placement: ref -> (x, y, rotation, side). All SMD parts are on the back ("B"); the front only has
# the terminal, the sensor solder holes, the external-capacitor holes, test pads and the TC2030 pads.
# Floor plan, top to bottom:
#   y  0-17  sensor solder holes; right under them the coil front-end (left) and pot circuit (right)
#   y 17-31  the whole MLCC bank (30 x 1210) in one 8 x 4 block
#   y 31-41  terminal J101 and, right under its pins, the surge protection of each line
#   y 41-75  left: VIN detect, charger, buck   centre: MCU, crystal and decoupling
#            right: 5 V LDO, SDI-12, RS-485
# Bank: 1210 lying along x (across the bending when the terminal screws are tightened). Every other
# column is turned 180 deg so equal nets face each other (V G | G V | V G ...): neighbouring pads
# can share one via to the VBANK or GND plane.
# ------------------------------------------------------------------------------------------------
BANK_X = [8.7, 13.5, 18.3, 23.1, 27.9, 32.7, 37.5, 42.3]          # 4.8 mm pitch
BANK_ROWS = [(19.0, range(1, 7)), (22.4, range(8)), (25.8, range(8)), (29.2, range(8))]

PLACE = {
    # ---- front: wire holes, terminal, programming pads, test pads, external capacitor holes
    "J306": (13.0, 4.0, 0, "F"), "J302": (18.0, 4.0, 0, "F"), "J305": (23.0, 4.0, 0, "F"),
    "J303": (28.0, 4.0, 0, "F"), "J304": (33.0, 4.0, 0, "F"), "J301": (38.0, 4.0, 0, "F"),
    "J101": (12.8, 33.0, 0, "F"),
    "J201": (45.5, 71.0, 0, "F"), "J102": (2.0, 69.0, 0, "F"),
    "TP101": (5.0, 45.0, 0, "F"), "TP102": (10.0, 45.0, 0, "F"), "TP103": (15.0, 45.0, 0, "F"),
    "TP104": (20.0, 45.0, 0, "F"), "TP105": (25.0, 45.0, 0, "F"),
    "TP201": (36.0, 45.0, 0, "F"), "TP202": (41.0, 45.0, 0, "F"), "TP301": (46.0, 45.0, 0, "F"),
    # ---- back, top-left: coil front-end (wind speed) under EARTH / WS-BLK. CMP_P runs as a rail at
    #      y ~12.2 and CMP_N at y ~13.9, with C301 and D303 standing across them, so the two
    #      high-impedance nodes never cross. RED comes over from J301 (on the front layer).
    "R301": (15.0, 9.4, 270, "B"), "R302": (21.0, 9.4, 270, "B"),
    "C301": (15.0, 13.0, 270, "B"), "D303": (17.6, 13.0, 270, "B"),
    "U301": (11.8, 13.0, 180, "B"), "C303": (9.0, 12.6, 270, "B"), "R305": (12.4, 10.4, 180, "B"),
    "R303": (14.6, 16.4, 0, "B"), "R304": (17.8, 16.4, 0, "B"), "C302": (21.0, 16.4, 0, "B"),
    # ---- back, top-right: pot circuit (wind direction) right under GRN / WHT
    "D305": (30.5, 8.0, 90, "B"), "R309": (30.5, 11.2, 0, "B"),
    "R308": (26.8, 8.5, 270, "B"), "C305": (26.8, 11.6, 270, "B"),
    "R306": (34.2, 8.5, 270, "B"), "R307": (36.0, 8.5, 270, "B"), "C304": (36.0, 11.6, 270, "B"),
    # ---- back, right under the terminal pins: protection of each field line
    "D101": (6.6, 36.6, 0, "B"), "D102": (15.3, 36.6, 0, "B"), "FB101": (2.2, 40.0, 270, "B"),
    "R408": (22.4, 36.4, 90, "B"), "R409": (28.6, 36.4, 90, "B"), "D401": (25.5, 39.3, 90, "B"),
    "D403": (34.4, 36.6, 0, "B"), "R406": (41.7, 37.0, 180, "B"), "R115": (41.8, 33.0, 0, "B"),
    # ---- back, left: VIN detect (and the optional VIN_SENSE divider)
    "R112": (2.6, 42.6, 0, "B"), "R113": (6.3, 42.7, 0, "B"), "C142": (9.9, 42.6, 0, "B"),
    "R114": (13.0, 42.6, 0, "B"), "R116": (2.6, 44.6, 0, "B"), "U104": (6.6, 45.2, 0, "B"),
    "C143": (10.0, 45.0, 0, "B"), "R101": (12.9, 46.4, 90, "B"), "R117": (2.6, 46.6, 0, "B"),
    "R102": (10.0, 47.6, 0, "B"), "R110": (2.6, 48.6, 0, "B"), "R111": (6.2, 48.6, 0, "B"),
    "C141": (10.0, 49.6, 0, "B"),
    # ---- back, left: bank charger
    "D105": (3.4, 52.6, 180, "B"), "R103": (3.4, 55.2, 0, "B"), "C105": (8.4, 52.6, 0, "B"),
    "U102": (14.6, 53.0, 0, "B"), "R104": (8.6, 56.6, 0, "B"), "R106": (12.2, 56.6, 0, "B"),
    "R105": (15.8, 56.6, 0, "B"), "C106": (3.4, 57.8, 0, "B"), "D103": (7.4, 59.6, 0, "B"),
    # ---- back, lower left: 2.0 V buck, after the TPS6284x layout guide (SLVSEC6D 11.1).
    #      U103 is turned so VIN/EN/GND face left and SW/VOS/VSET face right (towards the MCU):
    #      CIN (C107) stands right across VIN and GND, L101 is right at SW, COUT (C108) sits at the
    #      L101 output above it, and VOS goes straight up to COUT, away from the SW trace.
    "U103": (10.0, 66.0, 180, "B"), "C107": (5.8, 65.7, 90, "B"), "R107": (5.8, 69.0, 90, "B"),
    "L101": (14.3, 65.1, 90, "B"), "C108": (13.0, 62.6, 180, "B"), "R108": (14.3, 68.6, 0, "B"),
    "R109": (17.0, 64.4, 0, "B"), "C109": (17.0, 66.4, 180, "B"),
    # ---- back, centre: MCU with crystal and decoupling
    "U201": (25.5, 58.5, 270, "B"),
    "C201": (20.9, 52.4, 0, "B"), "Y201": (24.7, 51.6, 0, "B"),
    "C208": (23.8, 48.9, 90, "B"), "C209": (26.0, 48.9, 90, "B"),
    "C206": (28.6, 52.0, 0, "B"), "C205": (32.0, 52.2, 0, "B"), "C207": (32.3, 55.0, 0, "B"),
    "R202": (32.3, 59.2, 0, "B"), "C202": (32.3, 61.8, 0, "B"),
    "R201": (18.8, 57.8, 90, "B"), "C203": (21.5, 65.0, 0, "B"), "C204": (25.0, 65.2, 0, "B"),
    # ---- back, right: 5 V LDO for the comm side
    "U101": (42.2, 45.0, 0, "B"), "C101": (48.7, 43.6, 90, "B"), "C103": (48.8, 48.3, 90, "B"),
    "C102": (39.5, 50.0, 0, "B"), "C104": (38.6, 40.0, 0, "B"),
    # ---- back, right: SDI-12
    "U403": (39.4, 52.8, 0, "B"), "U404": (39.4, 56.0, 0, "B"), "R404": (43.4, 52.4, 0, "B"),
    "R407": (43.4, 54.2, 0, "B"), "C404": (43.4, 56.0, 0, "B"), "D402": (47.6, 52.6, 0, "B"),
    "C406": (47.6, 55.0, 0, "B"), "R405": (47.6, 56.8, 0, "B"),
    "C405": (35.8, 54.4, 90, "B"), "R403": (35.8, 57.6, 90, "B"),
    # ---- back, lower right: RS-485
    "U402": (38.6, 62.0, 0, "B"), "U401": (46.8, 61.8, 0, "B"), "C401": (46.8, 58.9, 0, "B"),
    "R401": (46.8, 65.2, 0, "B"), "R402": (43.0, 66.4, 0, "B"),
    "C402": (36.2, 66.2, 0, "B"), "C403": (39.8, 66.2, 0, "B"),
}
_bank = (f"C{n}" for n in range(110, 140))
for y, cols in BANK_ROWS:
    for k in cols:
        PLACE[next(_bank)] = (BANK_X[k], y, 180 * (k % 2), "B")
for ref, (x, y) in HOLES.items():
    PLACE[ref] = (x, y, 0, "F")

LOCKED = {"J101", "J301", "J302", "J303", "J304", "J305", "J306", "H1", "H2", "H3"}

# Net classes (written to pcb.kicad_pro). Field = surge-exposed nets. 0.25 mm is what the 0.65 mm
# pitch IC pins allow; the board must be conformally coated (IPC-2221 B4: 0.13 mm up to 50 V).
NETCLASSES = {
    "Power": dict(track_width=0.5, clearance=0.15, nets=[
        "+2V0", "VBANK", "VCOMM", "/Power/VIN_P", "GND", "Net-(D101-K)", "Net-(D105-K)",
        "Net-(U102-OUT)", "Net-(U103-EN)", "Net-(U103-SW)", "Net-(U103-VOS)"]),
    "Field": dict(track_width=0.4, clearance=0.25, nets=[
        "/Power/VIN_RAW", "/Comm/RS485_A", "/Comm/RS485_B", "/Comm/SDI12_DATA",
        "Earth", "Net-(D401-A1)", "Net-(D401-A2)", "Net-(D402-K)", "Net-(J301-Pad1)",
        "Net-(J302-Pad1)", "Net-(D305-A1)", "Net-(D305-A2)"]),
    "HighZ": dict(track_width=0.2, clearance=0.25, nets=[
        "Net-(D303-A)", "Net-(U301--)", "Net-(U104-+)", "Net-(U104--)", "Net-(U102-FB{slash}DNC)"]),
}


# ------------------------------------------------------------------------------------------------
def read_netlist(path):
    root = ET.parse(path).getroot()
    comps = {}
    for c in root.find("components"):
        fp = c.findtext("footprint") or ""
        if not fp:
            continue
        props = {p.get("name"): p.get("value") for p in c.findall("property")}
        fields = {f.get("name"): f.text or "" for f in c.find("fields")} if c.find("fields") is not None else {}
        fields.pop("Footprint", None)
        sp = c.find("sheetpath")
        comps[c.get("ref")] = dict(
            value=c.findtext("value"), fp=fp, path=sp.get("tstamps") + c.findtext("tstamps"),
            sheetname=props.get("Sheetname", ""), sheetfile=props.get("Sheetfile", ""),
            dnp="dnp" in props, no_bom="exclude_from_bom" in props, fields=fields)
    pins = {}
    for n in root.find("nets"):
        name = n.get("name")
        if name.startswith(("Net-(", "unconnected-(")):
            name = name.replace("/", "{slash}")     # KiCad escapes '/' in pin names inside net names
        for nd in n.findall("node"):
            pins.setdefault(nd.get("ref"), {})[nd.get("pin")] = name
    return comps, pins


def add_shape(board, shape, layer, width=0.1):
    s = pcbnew.PCB_SHAPE(board, shape)
    s.SetLayer(layer)
    s.SetWidth(mm(width))
    board.Add(s)
    return s


def outline(board):
    r, layer = R_CORNER, pcbnew.Edge_Cuts
    for a, b in (((r, 0), (W - r, 0)), ((W, r), (W, H - r)), ((W - r, H), (r, H)), ((0, H - r), (0, r))):
        s = add_shape(board, pcbnew.SHAPE_T_SEGMENT, layer)
        s.SetStart(P(*a)); s.SetEnd(P(*b))
    for cx, cy, a0 in ((r, r, 180), (W - r, r, 270), (W - r, H - r, 0), (r, H - r, 90)):
        pts = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in (a0, a0 + 45, a0 + 90)]
        s = add_shape(board, pcbnew.SHAPE_T_ARC, layer)
        s.SetArcGeometry(P(*pts[0]), P(*pts[1]), P(*pts[2]))


def circle(board, x, y, r, layer, width=0.1):
    s = add_shape(board, pcbnew.SHAPE_T_CIRCLE, layer, width)
    s.SetCenter(P(x, y)); s.SetEnd(P(x + r, y))


def text(board, s, x, y, layer, size=0.8, thick=0.12, rot=0, just=0, width=None):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(P(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(width or size), mm(size)))
    t.SetTextThickness(mm(thick))
    t.SetTextAngleDegrees(rot)
    if just:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT if just < 0 else pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    if layer in (pcbnew.B_SilkS, pcbnew.B_Fab):
        t.SetMirrored(True)
    board.Add(t)


def polygon_zone(board, pts, layer, name, net=None, rule_area=False):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(mm(OX + x), mm(OY + y))
    z.SetZoneName(name)
    if rule_area:
        z.SetIsRuleArea(True)
        z.SetDoNotAllowFootprints(True)
        z.SetDoNotAllowTracks(False)
        z.SetDoNotAllowVias(False)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowZoneFills(False)
    else:
        z.SetNet(net)
        z.SetMinThickness(mm(0.2))
        z.SetLocalClearance(mm(0.3))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    board.Add(z)
    return z


def circle_pts(x, y, r, n=24):
    return [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def _box(item):
    b = item.GetBoundingBox()
    return (pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()), pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom()))


def _hit(a, boxes, m):
    return any(a[0] - m < b[2] and b[0] < a[2] + m and a[1] - m < b[3] and b[1] < a[3] + m for b in boxes)


def place_refs(board, fab_only=()):
    """Greedy silkscreen reference placement: try each side of the courtyard (horizontal, then
    vertical, then smaller text) and take the first spot that hits no pad, silk or other text and,
    if possible, no other courtyard. References that find no spot go to the Fab layer."""
    sides = {"F": (pcbnew.F_SilkS, pcbnew.F_Mask, pcbnew.F_CrtYd, pcbnew.F_Fab),
             "B": (pcbnew.B_SilkS, pcbnew.B_Mask, pcbnew.B_CrtYd, pcbnew.B_Fab)}
    hard = {s: [] for s in sides}
    court = {}
    for s, (silk, mask, crt, _) in sides.items():
        for fp in board.GetFootprints():
            hard[s] += [_box(p) for p in fp.Pads() if p.IsOnLayer(mask)]
            hard[s] += [_box(g) for g in fp.GraphicalItems() if g.GetLayer() == silk]
        hard[s] += [_box(d) for d in board.GetDrawings() if d.GetLayer() == silk]
    for fp in board.GetFootprints():
        crt = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
        bs = [_box(g) for g in fp.GraphicalItems() if g.GetLayer() == crt] or [_box(fp)]
        court[fp.GetReference()] = (min(b[0] for b in bs), min(b[1] for b in bs),
                                    max(b[2] for b in bs), max(b[3] for b in bs))
    edge = (OX + 0.4, OY + 0.4, OX + W - 0.4, OY + H - 0.4)

    def area(fp):
        c = court[fp.GetReference()]
        return (c[2] - c[0]) * (c[3] - c[1])

    todo = sorted(board.GetFootprints(), key=area, reverse=True)
    fab = [fp for fp in todo if fp.GetReference() in fab_only or fp.GetReference().startswith("H")]
    todo = [fp for fp in todo if fp not in fab]
    flipped = {fp.GetReference(): fp.IsFlipped() for fp in board.GetFootprints()}
    for strict in (True, False):
        left = []
        for fp in todo:
            ref = fp.GetReference()
            s = "B" if fp.IsFlipped() else "F"
            r = fp.Reference()
            c = court[ref]
            cx, cy = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
            others = [b for k, b in court.items() if k != ref and flipped[k] == fp.IsFlipped()] if strict else []
            done = False
            for ang in (0, 90):
                r.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
                r.SetTextThickness(mm(0.15))
                r.SetTextAngleDegrees(ang)
                r.SetPosition(pcbnew.VECTOR2I(mm(cx), mm(cy)))
                bb = _box(r)
                w, h = bb[2] - bb[0], bb[3] - bb[1]
                for g in (0.05, 0.5, 1.0):
                    xs = (cx, c[0] + w / 2, c[2] - w / 2)          # centred, left-aligned, right-aligned
                    ys = (cy, c[1] + h / 2, c[3] - h / 2)
                    cands = [(x, c[1] - g - h / 2) for x in xs] + [(x, c[3] + g + h / 2) for x in xs] + \
                            [(c[0] - g - w / 2, y) for y in ys] + [(c[2] + g + w / 2, y) for y in ys]
                    for px, py in cands:
                        t = (px - w / 2, py - h / 2, px + w / 2, py + h / 2)
                        if t[0] < edge[0] or t[1] < edge[1] or t[2] > edge[2] or t[3] > edge[3]:
                            continue
                        if _hit(t, hard[s], 0.15) or _hit(t, others, 0.0):
                            continue
                        r.SetPosition(pcbnew.VECTOR2I(mm(px), mm(py)))
                        hard[s].append(t)
                        done = True
                        break
                    if done:
                        break
                if done:
                    break
            if not done:
                left.append(fp)
        todo = left
    for fp in todo + fab:
        r = fp.Reference()
        r.SetLayer(sides["B" if fp.IsFlipped() else "F"][3])
        r.SetTextSize(pcbnew.VECTOR2I(mm(0.5), mm(0.5)))
        r.SetTextThickness(mm(0.08))
        r.SetPosition(fp.GetPosition())
    return [fp.GetReference() for fp in todo]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    if not args:
        sys.exit(__doc__)
    comps, pins = read_netlist(args[0])

    if os.path.exists(PCB) and len(pcbnew.LoadBoard(PCB).GetTracks()) and not force:
        sys.exit("pcb.kicad_pcb already has tracks/vias; run with --force to rebuild (routing is lost)")
    board = pcbnew.NewBoard(PCB)                # fresh board, bound to pcb.kicad_pro

    # ---- stack-up and rules: 4 layers, 1.6 mm (SIG / PWR / GND / SIG). The GND plane sits next to
    # the back, where the circuit is. KiCad fills in the default dielectric stack-up for 4 layers
    # when Board Setup is opened.
    board.SetCopperLayerCount(4)
    board.GetDesignSettings().SetBoardThickness(mm(1.6))
    board.SetLayerName(pcbnew.In1_Cu, "In1.PWR")
    board.SetLayerName(pcbnew.In2_Cu, "In2.GND")

    outline(board)

    # ---- nets
    netinfo = {}
    for name in sorted({n for p in pins.values() for n in p.values()}):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni

    # ---- footprints
    missing = []
    for ref, c in sorted(comps.items()):
        lib, name = c["fp"].split(":")
        fp = pcbnew.FootprintLoad(f"{FPDIR}/{lib}.pretty", name)
        if fp is None:
            sys.exit(f"footprint not found: {c['fp']}")
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        fp.SetPath(pcbnew.KIID_PATH(c["path"]))
        for attr, val in (("SetSheetname", c["sheetname"]), ("SetSheetfile", c["sheetfile"])):
            if hasattr(fp, attr):
                getattr(fp, attr)(val)
        for fname, fval in c["fields"].items():
            fp.SetField(fname, fval)
        for f in fp.GetFields():
            if f.GetName() not in ("Reference", "Value"):
                f.SetVisible(False)
                f.SetLayer(pcbnew.F_Fab)
        if c["dnp"]:
            fp.SetDNP(True)
        fp.SetExcludedFromBOM(c["no_bom"])      # library test points / wire pads default to "excluded"
        board.Add(fp)
        for pad in fp.Pads():
            net = pins.get(ref, {}).get(pad.GetNumber())
            if net:
                pad.SetNet(netinfo[net])
        if ref not in PLACE:
            missing.append(ref)
            x, y, rot, side = 60.0, 5.0 + 3 * len(missing), 0, "F"
        else:
            x, y, rot, side = PLACE[ref]
        fp.SetPosition(P(x, y))
        if side == "B":
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot)
        refx = fp.Reference()
        refx.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        refx.SetTextThickness(mm(0.12))
        if ref in LOCKED:
            fp.SetLocked(True)
    if missing:
        print("NOT PLACED (parked right of the board):", " ".join(missing))

    # ---- back-side keep-outs (footprints only; tracks and vias may pass)
    for i, (x, y) in enumerate(MID_SCREWS):
        polygon_zone(board, circle_pts(x, y, MID_SCREW_KEEPOUT_R), pcbnew.B_Cu,
                     f"KEEPOUT screw head {i + 1} (estimate)", rule_area=True)

    # ---- inner GND plane
    gnd = netinfo["GND"]
    inset = 0.5
    polygon_zone(board, [(inset, inset), (W - inset, inset), (W - inset, H - inset), (inset, H - inset)],
                 pcbnew.In2_Cu, "GND plane", net=gnd)

    # ---- mechanical notes (Dwgs.User): estimated obstacles behind the board
    layer = pcbnew.Dwgs_User
    for x, y in TOP_SCREWS + MID_SCREWS:
        circle(board, x, y, SCREW_HEAD_R, layer)
    for x, y in HOLES.values():
        circle(board, x, y, 3.5, layer)          # boss, back side
    text(board, "Obstacles behind the board are estimated from a photo: measure before layout", 25.5, -3.0,
         layer, size=1.0, thick=0.1)
    text(board, "Back: all SMD, max 6 mm (3-4 mm at the screw heads). Front: terminal, solder holes, TC2030",
         25.5, -1.5, layer, size=1.0, thick=0.1)

    # ---- silkscreen labels (front)
    F = pcbnew.F_SilkS
    for x, s in zip((13, 18, 23, 28, 33, 38), ("EARTH", "WS-BLK", "WD-BLK", "GRN", "WHT", "RED")):
        text(board, s, x, 6.3, F, size=0.8, thick=0.15, width=0.65)
    for i, s in enumerate(("VIN", "GND", "A", "B", "SDI-12", "EARTH")):
        text(board, s, 12.8 + 5.08 * i, 39.6, F, size=0.9, thick=0.15)
    text(board, "05103 interface rev 0.4", 14.0, 75.0, F, size=1.0, thick=0.15)
    text(board, "SWD", 41.0, 71.0, F, size=0.8, thick=0.12, rot=90)
    jx, jy = PLACE["J102"][:2]
    text(board, "EXT C", jx + 2.9, jy + 1.27, F, size=0.8, thick=0.15, width=0.65, rot=90)
    text(board, "+", jx, jy - 2.3, F, size=0.8, thick=0.15)

    # test points get a function label instead of the reference (reference on Fab)
    tp_label = {"TP101": "VIN", "TP102": "5V", "TP103": "BANK", "TP104": "2V0", "TP105": "GND",
                "TP201": "PA9", "TP202": "PA10", "TP301": "CMP"}
    for ref, s in tp_label.items():
        x, y = PLACE[ref][:2]
        text(board, s, x, y + 1.8, F, size=0.8, thick=0.15, width=0.65)

    bank = [f"C{110 + i}" for i in range(30)]
    unplaced = place_refs(board, fab_only=bank + list(tp_label))
    if unplaced:
        print("references moved to Fab (no room on silk):", " ".join(sorted(unplaced)))

    pcbnew.SaveBoard(PCB, board)               # zones are filled by: kicad-cli pcb drc --refill-zones --save-board

    # ---- net classes in the project file
    with open(PRO, encoding="utf-8") as f:
        pro = json.load(f)
    ns = pro.setdefault("net_settings", {})
    default = next(c for c in ns["classes"] if c["name"] == "Default")
    default.update(clearance=0.15, track_width=0.2)   # 0.65 mm pitch parts (HVSSOP) have 0.15 mm gaps
    classes = [default]
    patterns = []
    for name, d in NETCLASSES.items():
        c = dict(default)
        c.update(name=name, track_width=d["track_width"], clearance=d["clearance"])
        classes.append(c)
        patterns += [{"netclass": name, "pattern": n} for n in d["nets"]]
    ns["classes"] = classes
    ns["netclass_patterns"] = patterns
    with open(PRO, "w", encoding="utf-8") as f:
        json.dump(pro, f, indent=2)
    print(f"placed {len(comps) - len(missing)} footprints, {len(netinfo)} nets -> {os.path.normpath(PCB)}")


if __name__ == "__main__":
    main()
