"""Compare a KiCad XML netlist (kicad-cli sch export netlist --format kicadxml) with the
generator's intended connections (expected_nets.txt).

The comparison is by partition: every group of pins the generator wired together must be
exactly one net in KiCad's netlist. Nets without a label get automatic names in KiCad
("Net-(R103-Pad2)"), so names are only compared where KiCad has a real name.

Usage: check_netlist.py net.xml"""
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

exp_net = {}
exp_groups = defaultdict(set)
for line in (Path(__file__).parent / "expected_nets.txt").read_text(encoding="utf-8").splitlines():
    ref, pin, net = line.split("\t")
    exp_net[(ref, pin)] = net
    if net != "NC":
        exp_groups[net].add((ref, pin))

act_net = {}
act_groups = defaultdict(set)
for net in ET.parse(sys.argv[1]).getroot().iter("net"):
    name = net.get("name")
    for node in net.iter("node"):
        ref, pin = node.get("ref"), node.get("pin")
        if ref.startswith("#"):
            continue
        act_net[(ref, pin)] = name
        if not name.startswith("unconnected-"):
            act_groups[name].add((ref, pin))

errors = []
for net, pins in sorted(exp_groups.items()):
    names = {act_net.get(p) for p in pins}
    if len(names) != 1 or None in names:
        errors.append(f"net {net} is split in KiCad: " + ", ".join(sorted(str(n) for n in names)))
        continue
    name = names.pop()
    if name.startswith("unconnected-"):
        errors.append(f"net {net} is unconnected in KiCad ({name})")
        continue
    extra = act_groups[name] - pins
    if extra:
        errors.append(f"net {net} ({name}) also has {sorted(extra)} in KiCad")
    short = name.rsplit("/", 1)[-1]
    if not name.startswith("Net-(") and short != net:
        errors.append(f"net {net} is named {name} in KiCad")
for key, net in sorted(exp_net.items()):
    if net == "NC" and key in act_net and not act_net[key].startswith("unconnected-"):
        errors.append(f"{key[0]}.{key[1]} should be NC, is on {act_net[key]}")
for key in sorted(set(act_net) - set(exp_net)):
    errors.append(f"pin in KiCad netlist but not generated: {key}")
for net, pins in sorted(exp_groups.items()):
    if len(pins) < 2:
        errors.append(f"single-pin net {net}: {sorted(pins)}")
for e in errors:
    print("ERROR", e)
print(f"checked {len(exp_net)} pins in {len(exp_groups)} nets, errors: {len(errors)}")
sys.exit(1 if errors else 0)
