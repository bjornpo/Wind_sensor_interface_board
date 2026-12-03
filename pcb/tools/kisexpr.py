"""Minimal KiCad S-expression reader/writer and symbol-library helpers.

Used by gen_schematic.py. Strings are kept as Q (quoted), atoms as plain str.
"""
from __future__ import annotations

import copy
import os


class Q(str):
    """A quoted string atom."""


def parse(text: str):
    i, n = 0, len(text)
    stack = [[]]
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
        elif c == "(":
            stack.append([])
            i += 1
        elif c == ")":
            node = stack.pop()
            stack[-1].append(node)
            i += 1
        elif c == '"':
            i += 1
            buf = []
            while text[i] != '"':
                if text[i] == "\\":
                    buf.append(text[i:i + 2])
                    i += 2
                else:
                    buf.append(text[i])
                    i += 1
            i += 1
            stack[-1].append(Q("".join(buf)))
        else:
            j = i
            while j < n and text[j] not in ' \t\r\n()"':
                j += 1
            stack[-1].append(text[i:j])
            i = j
    return stack[0][0]


def _atom(a) -> str:
    if isinstance(a, Q):
        return '"' + a.replace("\n", "\\n") + '"'
    if isinstance(a, float):
        s = f"{a:.4f}".rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return str(a)


def dump(node, indent: int = 0) -> str:
    if not isinstance(node, list):
        return _atom(node)
    simple = all(not isinstance(c, list) for c in node)
    tab = "\t" * indent
    if simple:
        return tab + "(" + " ".join(_atom(c) for c in node) + ")"
    out = tab + "(" + " ".join(_atom(c) for c in node if not isinstance(c, list))
    head_done = False
    parts = []
    for c in node:
        if isinstance(c, list):
            parts.append(dump(c, indent + 1))
    # keep leading atoms on the first line, nested lists on their own lines
    return out + "\n" + "\n".join(parts) + "\n" + tab + ")"


def child(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key:
            return c
    return None


def children(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


# --------------------------------------------------------------------------
# Symbol libraries
# --------------------------------------------------------------------------
class SymLibs:
    def __init__(self, sym_dir: str):
        self.dir = sym_dir
        self.cache: dict[str, dict] = {}

    def _load(self, lib: str) -> dict:
        if lib not in self.cache:
            path = os.path.join(self.dir, lib + ".kicad_sym")
            with open(path, encoding="utf-8") as f:
                tree = parse(f.read())
            self.cache[lib] = {c[1]: c for c in tree if isinstance(c, list) and c and c[0] == "symbol"}
        return self.cache[lib]

    def add_custom(self, lib: str, symbols: dict):
        self.cache.setdefault(lib, {}).update(symbols)

    def get(self, lib: str, name: str):
        """Flattened copy of symbol `name` (resolves `extends`)."""
        node = self._load(lib)[name]
        ext = child(node, "extends")
        if not ext:
            return copy.deepcopy(node)
        base_name = ext[1]
        base = self.get(lib, base_name)
        props = children(node, "property")
        new = ["symbol", Q(name)]
        for c in base[2:]:
            if isinstance(c, list) and c[0] == "property":
                continue
            if isinstance(c, list) and c[0] == "symbol":
                continue
            new.append(c)
        new += props
        for c in base[2:]:
            if isinstance(c, list) and c[0] == "symbol":
                sub = copy.deepcopy(c)
                sub[1] = Q(name + sub[1][len(base_name):])
                new.append(sub)
        return new


def symbol_pins(sym):
    """List of pins of a flattened symbol: dicts with number, name, x, y, angle, unit, type."""
    pins = []
    for sub in children(sym, "symbol"):
        parts = sub[1].rsplit("_", 2)
        unit = int(parts[-2]) if len(parts) >= 3 and parts[-2].isdigit() else 0
        for p in children(sub, "pin"):
            at = child(p, "at")
            nm = child(p, "name")
            nu = child(p, "number")
            pins.append(dict(type=p[1], number=str(nu[1]), name=str(nm[1]), x=float(at[1]),
                             y=float(at[2]), angle=float(at[3]) if len(at) > 3 else 0.0,
                             unit=unit))
    return pins
