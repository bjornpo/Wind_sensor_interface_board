"""Small engine for writing *wired* KiCad schematics from Python.

Coordinates are in grid units G = 2.54 mm (half units allowed, i.e. the 1.27 mm KiCad
connection grid). Screen convention: x to the right, y downwards.

Usage pattern (see gen_schematic.py):
    r = S.part("R1", "Device:R", "10k", (40, 20))          # place a symbol
    S.wire("NET", u["OUT"], r["1"])                         # orthogonal wire pin -> pin
    S.pwr("GND", r["2"])                                    # power symbol on a pin
    S.hlabel("SIG", (60, 20), "right", "output")            # hierarchical label

finalize() splits wires at every connection point, adds junction dots, and checks the
geometry: every wire group must carry exactly one net name, no pin may be left open, and
no wire may end in the air. The resulting connectivity is written to expected_nets.txt
and compared with KiCad's own netlist by check_netlist.py.
"""
from __future__ import annotations

import math
import uuid
from collections import defaultdict

from kisexpr import Q, child, children

G = 2.54
NS = uuid.UUID("6f1c2a52-58c0-4a4e-9d1e-05103b0a0d02")
VERSION = "20250114"           # KiCad 9 file format; KiCad 10 opens and upgrades it
PAPER = {"A4": (297, 210), "A3": (420, 297)}

GROUND_NETS = {"GND", "Earth"}


class SchematicError(Exception):
    pass


def uid(*parts) -> Q:
    return Q(str(uuid.uuid5(NS, "/".join(str(p) for p in parts))))


def n(v: float) -> str:
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def mm(g: float) -> str:
    return n(g * G)


def snap(v: float, step: float = 0.5) -> float:
    return round(round(v / step) * step, 4)


def font(size=1.27, bold=False, italic=False):
    f = ["font", ["size", n(size), n(size)]]
    if bold:
        f.append(["bold", "yes"])
    if italic:
        f.append(["italic", "yes"])
    return f


def effects(justify=None, hide=False, size=1.27, bold=False, italic=False):
    e = ["effects", font(size, bold, italic)]
    if justify:
        e.append(["justify"] + justify.split())
    if hide:
        e.append(["hide", "yes"])
    return e


# --------------------------------------------------------------------------
# Library-symbol drawing helpers (arguments in screen G units, y down)
# --------------------------------------------------------------------------
def _xy(x, y):
    return ["xy", mm(x), mm(-y)]


def _stroke(width=0.254, dash=False):
    return ["stroke", ["width", n(width)], ["type", "dash" if dash else "default"]]


def _fill(fill="none", color=None):
    if color is not None:
        r, g, b, a = color
        return ["fill", ["type", "color"], ["color", str(r), str(g), str(b), n(a)]]
    return ["fill", ["type", fill]]


def g_poly(pts, width=0.254, fill="none", color=None, dash=False):
    return ["polyline", ["pts"] + [_xy(x, y) for x, y in pts], _stroke(width, dash), _fill(fill, color)]


def g_rect(x0, y0, x1, y1, width=0.254, fill="none", color=None, dash=False):
    return ["rectangle", ["start", mm(x0), mm(-y0)], ["end", mm(x1), mm(-y1)], _stroke(width, dash),
            _fill(fill, color)]


def g_circle(cx, cy, r, width=0.254, fill="none", color=None):
    return ["circle", ["center", mm(cx), mm(-cy)], ["radius", mm(r)], _stroke(width), _fill(fill, color)]


def g_arc(s, m, e, width=0.254):
    return ["arc", ["start", mm(s[0]), mm(-s[1])], ["mid", mm(m[0]), mm(-m[1])], ["end", mm(e[0]), mm(-e[1])],
            _stroke(width), _fill()]


def g_text(s, x, y, size=1.27, just=None, bold=False, italic=False):
    return ["text", Q(s), ["at", mm(x), mm(-y), "0"], effects(just, size=size, bold=bold, italic=italic)]


def g_pin(num, name, etype, x, y, direction, length=2.0, hidden=False):
    """Pin with its connection point at (x, y); `direction` points from the connection
    point into the body: 'right', 'left', 'up' or 'down' (screen sense)."""
    ang = {"right": 0, "up": 90, "left": 180, "down": 270}[direction]
    node = ["pin", etype, "line", ["at", mm(x), mm(-y), str(ang)], ["length", mm(length)]]
    if hidden:
        node.append(["hide", "yes"])
    node += [["name", Q(name), effects()], ["number", Q(num), effects()]]
    return node


def symdef(name, ref, value, footprint="", datasheet="", desc="", graphics=(), pins=(), ref_at=(0, -1),
           val_at=(0, 1), ref_just=None, val_just=None, pin_name_offset=1.016, hide_pin_names=False,
           hide_pin_numbers=False, in_bom=True, on_board=True, power=False, extra_props=None):
    node = ["symbol", Q(name)]
    if power:
        node.append(["power"])
    if hide_pin_numbers:
        node.append(["pin_numbers", ["hide", "yes"]])
    pn = ["pin_names", ["offset", n(pin_name_offset)]]
    if hide_pin_names:
        pn.append(["hide", "yes"])
    node.append(pn)
    node += [["exclude_from_sim", "no" if in_bom else "yes"], ["in_bom", "yes" if in_bom else "no"],
             ["on_board", "yes" if on_board else "no"]]

    def prop(k, v, at=(0, 0), hide=False, just=None):
        return ["property", Q(k), Q(v), ["at", mm(at[0]), mm(-at[1]), "0"], effects(just, hide=hide)]
    node += [prop("Reference", ref, ref_at, just=ref_just), prop("Value", value, val_at, just=val_just),
             prop("Footprint", footprint, hide=True), prop("Datasheet", datasheet, hide=True),
             prop("Description", desc, hide=True)]
    for k, v in (extra_props or {}).items():
        node.append(prop(k, v, hide=True))
    node.append(["symbol", Q(name + "_0_1")] + list(graphics))
    node.append(["symbol", Q(name + "_1_1")] + list(pins))
    node.append(["embedded_fonts", "no"])
    return node


def lib_pins(sym, unit=1):
    """Pins of a flattened library symbol for one unit (unit 0 = shared)."""
    out = []
    for sub in children(sym, "symbol"):
        parts = sub[1].rsplit("_", 2)
        u = int(parts[-2]) if len(parts) >= 3 and parts[-2].isdigit() else 0
        if u not in (0, unit):
            continue
        for p in children(sub, "pin"):
            at = child(p, "at")
            h = child(p, "hide")
            hidden = ("hide" in p) or (h is not None and (len(h) == 1 or h[1] == "yes"))
            out.append(dict(type=p[1], number=str(child(p, "number")[1]), name=str(child(p, "name")[1]),
                            x=float(at[1]), y=float(at[2]), angle=float(at[3]) if len(at) > 3 else 0.0,
                            hidden=hidden))
    return out


# --------------------------------------------------------------------------
# Placement transform: library mm (y up) -> sheet G (y down)
# --------------------------------------------------------------------------
def tf_vec(lx, ly, rot, mirror):
    if mirror == "x":
        ly = -ly
    elif mirror == "y":
        lx = -lx
    c, s = round(math.cos(math.radians(rot))), round(math.sin(math.radians(rot)))
    return lx * c - ly * s, -(lx * s + ly * c)


def tf_point(lx, ly, X, Y, rot, mirror):
    dx, dy = tf_vec(lx, ly, rot, mirror)
    return round(X + dx / G, 4), round(Y + dy / G, 4)


class Pin:
    __slots__ = ("part", "number", "name", "x", "y", "d", "type", "hidden")

    def __init__(self, part, number, name, x, y, d, etype, hidden):
        self.part, self.number, self.name = part, number, name
        self.x, self.y, self.d, self.type, self.hidden = x, y, d, etype, hidden

    @property
    def pos(self):
        return (self.x, self.y)

    def out(self, k):
        """Point k grid units outward from the pin end."""
        return (self.x + self.d[0] * k, self.y + self.d[1] * k)

    def __repr__(self):
        return f"{self.part.ref}.{self.number}({self.name})@{self.pos}"


class Part:
    def __init__(self, ref, lib_id, value, at, rot, mirror):
        self.ref, self.lib_id, self.value, self.at, self.rot, self.mirror = ref, lib_id, value, at, rot, mirror
        self.pins: list[Pin] = []
        self.power_net = None       # for power symbols
        self.node = None

    def __getitem__(self, key) -> Pin:
        key = str(key)
        hits = [p for p in self.pins if p.number == key]
        if not hits:
            hits = [p for p in self.pins if p.name == key and not p.hidden]
        if len(hits) != 1:
            raise SchematicError(f"{self.ref}: pin '{key}' not found or ambiguous ({len(hits)})")
        return hits[0]

    @property
    def x(self):
        return self.at[0]

    @property
    def y(self):
        return self.at[1]


# --------------------------------------------------------------------------
# Sheet
# --------------------------------------------------------------------------
class Sheet:
    def __init__(self, design, name, file, page, title, paper="A3"):
        self.d, self.name, self.file, self.page, self.title, self.paper = design, name, file, page, title, paper
        self.sym_uuid = uid("sheet", name)
        self.file_uuid = uid("file", name)
        self.parts: list[Part] = []
        self.items = []                     # texts, labels, graphics
        self.segs = []                      # ((x,y), (x,y), net)
        self.binds = {}                     # Pin -> net
        self.labels = []                    # ((x,y), net)
        self.ncs = []                       # (x,y)
        self.lib_ids = set()
        self.counter = defaultdict(int)

    @property
    def path(self):
        return f"/{self.d.root_uuid}/{self.sym_uuid}"

    # ---------------- placement
    def part(self, ref, lib_id, value, at, rot=0, mirror=None, fp=None, dnp=False, fields="r", hide_value=False,
             hide_ref=False, unit=1, in_bom=True, on_board=True, notes=None, props=None, power=False):
        X, Y = float(at[0]), float(at[1])
        if snap(X) != X or snap(Y) != Y:
            raise SchematicError(f"{ref}: origin {at} off the 1.27 mm grid")
        if mirror and rot:
            raise SchematicError(f"{ref}: mirror only supported with rot 0")
        sym = self.d.symbol(lib_id)
        self.lib_ids.add(lib_id)
        part = Part(ref, lib_id, value, (X, Y), rot, mirror)
        for lp in lib_pins(sym, unit):
            px, py = tf_point(lp["x"], lp["y"], X, Y, rot, mirror)
            if snap(px) != px or snap(py) != py:
                raise SchematicError(f"{ref}.{lp['number']} off grid at {(px, py)}")
            a = math.radians(lp["angle"])
            vx, vy = tf_vec(-math.cos(a), -math.sin(a), rot, mirror)
            part.pins.append(Pin(part, lp["number"], lp["name"], px, py, (round(vx), round(vy)), lp["type"],
                                 lp["hidden"]))
        props_lib = {c[1]: c for c in children(sym, "property")}
        fa = "90" if rot in (90, 270) else "0"
        # KiCad draws field text upright, which mirrors the stored justification on symbols
        # rotated 90 or 180 degrees or mirrored left-right: store the opposite so it renders
        # as requested.
        flip = (rot in (90, 180)) != (mirror == "y")

        def prop(key, val, pos, hide=False, just=None, angle="0"):
            if just and flip:
                just = {"left": "right", "right": "left"}.get(just, just)
            return ["property", Q(key), Q(val), ["at", mm(pos[0]), mm(pos[1]), angle], effects(just, hide=hide)]

        def lib_pos(key):
            p = props_lib.get(key)
            a = child(p, "at") if p is not None else None
            if a is None:
                return (X, Y)
            return tf_point(float(a[1]), float(a[2]), X, Y, rot, mirror)

        if power:
            part.power_net = value
            vpos, vjust = lib_pos("Value"), None
            if rot in (90, 270) and lib_id.startswith("WindBoard:"):     # sideways supply arrow
                side = -1 if rot == 90 else 1
                vpos, vjust = (X + side * 1.6, Y), ("right" if side < 0 else "left")
            fields_nodes = [prop("Reference", ref, lib_pos("Reference"), hide=True, angle=fa),
                            prop("Value", value, vpos, hide=hide_value, angle=fa, just=vjust)]
        else:
            (rp, rj), (vp, vj) = self._field_pos(fields, X, Y, lib_pos)
            fields_nodes = [prop("Reference", ref, rp, hide=hide_ref or ref.startswith("#"), just=rj, angle=fa),
                            prop("Value", value, vp, hide=hide_value, just=vj, angle=fa)]
        if fp is None:
            fp = str(props_lib["Footprint"][2]) if "Footprint" in props_lib else ""
        ds = str(props_lib["Datasheet"][2]) if "Datasheet" in props_lib else ""
        desc = str(props_lib["Description"][2]) if "Description" in props_lib else ""
        fields_nodes += [prop("Footprint", fp, (X, Y), hide=True), prop("Datasheet", ds, (X, Y), hide=True),
                         prop("Description", desc, (X, Y), hide=True)]
        for k, v in ({"Notes": notes} if notes else {}).items():
            fields_nodes.append(prop(k, v, (X, Y), hide=True))
        for k, v in (props or {}).items():
            fields_nodes.append(prop(k, v, (X, Y), hide=True))
        node = ["symbol", ["lib_id", Q(lib_id)], ["at", mm(X), mm(Y), str(rot)]]
        if mirror:
            node.append(["mirror", mirror])
        node += [["unit", str(unit)], ["exclude_from_sim", "no" if in_bom else "yes"],
                 ["in_bom", "no" if (power or not in_bom) else "yes"], ["on_board", "yes" if on_board else "no"],
                 ["dnp", "yes" if dnp else "no"], ["uuid", uid(self.name, "sym", ref)]] + fields_nodes
        for num in sorted({p.number for p in part.pins}, key=lambda s: (len(s), s)):
            node.append(["pin", Q(num), ["uuid", uid(self.name, ref, "pin", num)]])
        node.append(["instances", ["project", Q(self.d.project),
                                   ["path", Q(self.path), ["reference", Q(ref)], ["unit", str(unit)]]]])
        part.node = node
        self.parts.append(part)
        return part

    @staticmethod
    def _field_pos(mode, X, Y, lib_pos):
        """Returns ((ref_pos, ref_just), (val_pos, val_just)) in G."""
        if mode == "r":
            return ((X + 1, Y - 0.5), "left"), ((X + 1, Y + 0.5), "left")
        if mode == "l":
            return ((X - 1, Y - 0.5), "right"), ((X - 1, Y + 0.5), "right")
        if mode == "tb":
            return ((X, Y - 1.3), None), ((X, Y + 1.3), None)
        if mode == "t":
            return ((X, Y - 2.2), None), ((X, Y - 1.2), None)
        if mode == "b":
            return ((X, Y + 1.2), None), ((X, Y + 2.2), None)
        if mode == "lib":
            return (lib_pos("Reference"), None), (lib_pos("Value"), None)
        if isinstance(mode, tuple):         # ((dx, dy, just), (dx, dy, just)) relative to origin
            (rx, ry, rj), (vx, vy, vj) = mode
            return ((X + rx, Y + ry), rj), ((X + vx, Y + vy), vj)
        raise SchematicError(f"unknown field mode {mode}")

    # convenience two-terminal parts ---------------------------------------
    def two(self, ref, lib_id, value, at, horizontal=False, fields=None, **kw):
        """R/C/L/FB/fuse: vertical (pin 1 on top) or horizontal (pin 1 left)."""
        return self.part(ref, lib_id, value, at, rot=90 if horizontal else 0,
                         fields=fields or ("tb" if horizontal else "r"), **kw)

    def diode(self, ref, lib_id, value, at, flow="right", fields=None, **kw):
        """Diode placed so that conventional current anode -> cathode flows in `flow`
        direction ('right', 'left', 'up', 'down'). For TVS/zener shunts use flow='up'
        (cathode on top)."""
        rot = {"left": 0, "right": 180, "up": 270, "down": 90}[flow]
        return self.part(ref, lib_id, value, at, rot=rot,
                         fields=fields or ("tb" if flow in ("left", "right") else "r"), **kw)

    # ---------------- power symbols, flags, labels
    def pwr(self, net, at, d=None, hide_value=None):
        """Power symbol whose pin sits at `at` (Pin or point). d = direction the symbol body
        extends from the pin: 'down' (default for grounds) or 'up' (default for supplies),
        'left' or 'right'."""
        if isinstance(at, Pin):
            self.bind(at, net)
            pt = at.pos
        else:
            pt = at
        ground = net in GROUND_NETS
        d = d or ("down" if ground else "up")
        if ground:
            rot = {"down": 0, "up": 180, "right": 90, "left": 270}[d]
        else:
            rot = {"up": 0, "down": 180, "left": 90, "right": 270}[d]
        self.counter["pwr"] += 1
        ref = f"#PWR{self.page}{self.counter['pwr']:03d}"
        if hide_value is None:
            hide_value = net == "GND"
        return self.part(ref, self.d.power_lib(net), net, pt, rot=rot, power=True, hide_value=hide_value)

    def flag(self, at):
        pt = at.pos if isinstance(at, Pin) else at
        self.counter["flg"] += 1
        ref = f"#FLG{self.page}{self.counter['flg']:02d}"
        f = self.part(ref, "power:PWR_FLAG", "PWR_FLAG", pt, power=True, hide_value=True)
        f.power_net = None          # a flag marks a driver, it does not name the net
        return f

    def hlabel(self, net, at, side="right", shape="input", size=1.27):
        """Hierarchical label at point `at`; the label body extends to `side`."""
        ang, just = (0, "left") if side == "right" else (180, "right")
        pt = at.pos if isinstance(at, Pin) else at
        if isinstance(at, Pin):
            self.bind(at, net)
        self.labels.append((pt, net))
        self.items.append(["hierarchical_label", Q(net), ["shape", shape], ["at", mm(pt[0]), mm(pt[1]), str(ang)],
                           effects(just, size=size), ["uuid", uid(self.name, "hl", net, pt)]])

    def label(self, net, at, side="right"):
        ang, just = (0, "left bottom") if side == "right" else (180, "right bottom")
        pt = at.pos if isinstance(at, Pin) else at
        if isinstance(at, Pin):
            self.bind(at, net)
        self.labels.append((pt, net))
        self.items.append(["label", Q(net), ["at", mm(pt[0]), mm(pt[1]), str(ang)], effects(just),
                           ["uuid", uid(self.name, "l", net, pt)]])

    def nc(self, *pins):
        for p in pins:
            self.ncs.append(p.pos)

    def text(self, s, at, size=1.27, bold=False, italic=False, just="left top"):
        self.items.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", mm(at[0]), mm(at[1]), "0"],
                           effects(just, size=size, bold=bold, italic=italic), ["uuid", uid(self.name, "t", s[:40], at)]])

    def box(self, x0, y0, x1, y1, title=None, size=1.5):
        """Dashed frame grouping a functional block, title inside the top-left corner."""
        self.items.append(["rectangle", ["start", mm(x0), mm(y0)], ["end", mm(x1), mm(y1)],
                           ["stroke", ["width", "0.1524"], ["type", "dash"]], ["fill", ["type", "none"]],
                           ["uuid", uid(self.name, "box", x0, y0)]])
        if title:
            self.text(title, (x0 + 0.5, y0 + 0.5), size=size, bold=True)

    # ---------------- wires
    def bind(self, pin: Pin, net: str):
        old = self.binds.get(pin)
        if old is not None and old != net:
            raise SchematicError(f"{pin} bound to {old} and {net}")
        self.binds[pin] = net

    def wire(self, net, *pts):
        """Orthogonal wire through the given points (Pins or (x, y) tuples). A string 'h' or
        'v' before a point forces the corner of the next leg (horizontal or vertical first)."""
        seq, mode = [], None
        for p in pts:
            if isinstance(p, str):
                mode = p
                continue
            if isinstance(p, Pin):
                self.bind(p, net)
                seq.append(((p.x, p.y), p, mode))
            else:
                seq.append(((float(p[0]), float(p[1])), None, mode))
            mode = None
        for (a, pa, _), (b, pb, m) in zip(seq, seq[1:]):
            path = self._route(a, pa, b, pb, m)
            for s, e in zip(path, path[1:]):
                if s != e:
                    self.segs.append((s, e, net))

    @staticmethod
    def _route(a, pa, b, pb, m):
        if a[0] == b[0] or a[1] == b[1]:
            return [a, b]
        if m == "h":
            return [a, (b[0], a[1]), b]
        if m == "v":
            return [a, (a[0], b[1]), b]
        ha = pa is not None and pa.d[1] == 0
        va = pa is not None and pa.d[0] == 0
        hb = pb is not None and pb.d[1] == 0
        vb = pb is not None and pb.d[0] == 0
        if ha and hb:
            xm = snap((a[0] + b[0]) / 2)
            return [a, (xm, a[1]), (xm, b[1]), b]
        if va and vb:
            ym = snap((a[1] + b[1]) / 2)
            return [a, (a[0], ym), (b[0], ym), b]
        if ha or vb:
            return [a, (b[0], a[1]), b]
        if va or hb:
            return [a, (a[0], b[1]), b]
        return [a, (b[0], a[1]), b]

    # ---------------- finalize / checks
    def extra_points(self):
        """Connection points that act like labels (sheet pins on the root sheet)."""
        return []

    def finalize(self):
        errors = []
        pin_at = defaultdict(list)
        for part in self.parts:
            for p in part.pins:
                pin_at[p.pos].append(p)
        lab_at = defaultdict(list)
        for pt, net in self.labels + self.extra_points():
            lab_at[pt].append(net)
        for s, e, _ in self.segs:
            if s[0] != e[0] and s[1] != e[1]:
                raise SchematicError(f"diagonal wire {s}-{e}")
        cand = set(pin_at) | set(lab_at) | {s for s, _, _ in self.segs} | {e for _, e, _ in self.segs}
        by_x, by_y = defaultdict(list), defaultdict(list)
        for c in cand:
            by_x[c[0]].append(c)
            by_y[c[1]].append(c)
        # split every segment at connection points lying inside it
        segs = {}
        for a, b, net in self.segs:
            if a[1] == b[1]:
                lo, hi = sorted((a[0], b[0]))
                inner = [c for c in by_y[a[1]] if lo < c[0] < hi]
                pts = sorted([a, b] + inner)
            else:
                lo, hi = sorted((a[1], b[1]))
                inner = [c for c in by_x[a[0]] if lo < c[1] < hi]
                pts = sorted([a, b] + inner, key=lambda p: p[1])
            for s, e in zip(pts, pts[1:]):
                key = (min(s, e), max(s, e))
                if key in segs and segs[key] != net:
                    errors.append(f"overlapping wires of {segs[key]} and {net} at {key}")
                segs[key] = net
        self.wires = segs
        # union-find over points
        parent = {}

        def find(x):
            parent.setdefault(x, x)
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb
        ends = defaultdict(int)
        for (s, e) in segs:
            union(s, e)
            ends[s] += 1
            ends[e] += 1
        group_nets = defaultdict(set)
        for (s, e), net in segs.items():
            group_nets[find(s)].add(net)
        for pt, nets in lab_at.items():
            group_nets[find(pt)].update(nets)
        for pt, pins in pin_at.items():
            r = find(pt)
            for p in pins:
                if p.part.power_net:
                    group_nets[r].add(p.part.power_net)
                if p in self.binds:
                    group_nets[r].add(self.binds[p])
        for r, nets in group_nets.items():
            if len(nets) > 1:
                where = sorted(pt for pt in parent if find(pt) == r)[:4]
                errors.append(f"short between nets {sorted(nets)} near {where}")
        ncs = set(self.ncs)
        # junctions, open pins, dangling wire ends
        self.junctions = []
        for pt in cand:
            vis_parts = {p.part.ref for p in pin_at.get(pt, []) if not p.hidden}
            items = ends.get(pt, 0) + len(vis_parts) + len(lab_at.get(pt, []))
            if items >= 3:
                self.junctions.append(pt)
            if pt in ends and ends[pt] == 1 and not pin_at.get(pt) and not lab_at.get(pt):
                errors.append(f"dangling wire end at {pt} ({group_nets.get(find(pt))})")
        for pt, pins in pin_at.items():
            n_items = ends.get(pt, 0) + len({p.part.ref for p in pins}) + len(lab_at.get(pt, []))
            for p in pins:
                if p.type == "no_connect" or pt in ncs:
                    if n_items > 1 and p.type != "no_connect":
                        errors.append(f"{p} marked NC but connected")
                    continue
                if n_items < 2 and not (p.hidden and len(pins) > 1):
                    errors.append(f"open pin {p}")
        for pt in ncs:
            if pt not in pin_at:
                errors.append(f"no-connect flag at {pt} not on a pin")
        # expected netlist
        self.expected = {}
        for pt, pins in pin_at.items():
            nets = group_nets.get(find(pt), set())
            for p in pins:
                if p.part.ref.startswith("#"):
                    continue
                if p.type == "no_connect" or pt in ncs:
                    self.expected[(p.part.ref, p.number)] = "NC"
                else:
                    self.expected[(p.part.ref, p.number)] = next(iter(nets)) if nets else "?"
        if errors:
            raise SchematicError(f"sheet {self.name}:\n  " + "\n  ".join(errors))

    def to_node(self):
        lib_syms = ["lib_symbols"] + [self.d.embedded(l) for l in sorted(self.lib_ids)]
        out = []
        for (s, e), net in sorted(self.wires.items()):
            out.append(["wire", ["pts", ["xy", mm(s[0]), mm(s[1])], ["xy", mm(e[0]), mm(e[1])]],
                        ["stroke", ["width", "0"], ["type", "default"]], ["uuid", uid(self.name, "w", s, e)]])
        for pt in sorted(self.junctions):
            out.append(["junction", ["at", mm(pt[0]), mm(pt[1])], ["diameter", "0"], ["color", "0", "0", "0", "0"],
                        ["uuid", uid(self.name, "j", pt)]])
        for pt in sorted(set(self.ncs)):
            out.append(["no_connect", ["at", mm(pt[0]), mm(pt[1])], ["uuid", uid(self.name, "nc", pt)]])
        return (["kicad_sch", ["version", VERSION], ["generator", Q("eeschema")], ["generator_version", Q("9.0")],
                 ["uuid", self.file_uuid], ["paper", Q(self.paper)],
                 ["title_block", ["title", Q(self.title)], ["date", Q(self.d.date)], ["rev", Q(self.d.rev)],
                  ["company", Q(self.d.company)]],
                 lib_syms] + self.items + [p.node for p in self.parts] + out + self.tail())

    def tail(self):
        return [["embedded_fonts", "no"]]


class RootSheet(Sheet):
    """Top-level sheet: sheet symbols with pins plus ordinary parts and wires."""

    def __init__(self, design, title, paper="A4"):
        super().__init__(design, "root", f"{design.project}.kicad_sch", 1, title, paper)
        self.blocks = []
        self.sheet_pins = []            # ((x, y), net)

    @property
    def path(self):
        return f"/{self.d.root_uuid}"

    def block(self, sub: Sheet, x, y, w, h, pins):
        """pins: list of (name, side 'left'|'right', row offset from top in G, shape)."""
        node = ["sheet", ["at", mm(x), mm(y)], ["size", mm(w), mm(h)], ["exclude_from_sim", "no"],
                ["in_bom", "yes"], ["on_board", "yes"], ["dnp", "no"], ["fields_autoplaced", "yes"],
                ["stroke", ["width", "0.1524"], ["type", "solid"]], ["fill", ["color", "255", "255", "225", "1.0000"]],
                ["uuid", sub.sym_uuid],
                ["property", Q("Sheetname"), Q(sub.name), ["at", mm(x), mm(y - 0.3), "0"],
                 effects("left bottom", size=1.8, bold=True)],
                ["property", Q("Sheetfile"), Q(sub.file), ["at", mm(x), mm(y + h + 0.3), "0"],
                 effects("left top", size=1.27)]]
        refs = {}
        for name, side, row, shape in pins:
            px = x if side == "left" else x + w
            py = y + row
            ang, just = (180, "left") if side == "left" else (0, "right")
            node.append(["pin", Q(name), shape, ["at", mm(px), mm(py), str(ang)],
                         ["uuid", uid("root", "sp", sub.name, name)], effects(just)])
            self.sheet_pins.append(((px, py), name))
            refs[name] = (px, py)
        node.append(["instances", ["project", Q(self.d.project),
                                   ["path", Q(f"/{self.d.root_uuid}"), ["page", Q(str(sub.page))]]]])
        self.blocks.append(node)
        return refs

    def extra_points(self):
        return self.sheet_pins

    def to_node(self):
        self.file_uuid = self.d.root_uuid
        node = super().to_node()
        idx = next(i for i, c in enumerate(node) if isinstance(c, list) and c and c[0] == "embedded_fonts")
        node[idx:idx] = self.blocks + [["sheet_instances", ["path", Q("/"), ["page", Q("1")]]]]
        return node

    def tail(self):
        return [["embedded_fonts", "no"]]
