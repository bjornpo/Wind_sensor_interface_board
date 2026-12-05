"""
Energy-bank sizing for the 05103 interface board (MLCC bank, with a
supercapacitor comparison).

For every candidate MLCC and bank top voltage it computes
  * usable charge and energy per capacitor (DC-bias curve integrated, not C*V^2/2)
  * hold-up time for N capacitors, including load, converter and leakage
  * number of capacitors (and cost / area) needed for a target hold-up time
  * charge time with resistor-limited vs. constant-current charging

The bank is discharged from V_top down to the converter's minimum input
voltage. With a voltage-dependent capacitance C(V):
      dQ = C(V) dV ,   dt = N*C(V) dV / ( I_conv(V) + N*I_leak(V) )

Usage:  python capbank.py         (prints tables, writes ../docs/img/*.png)
"""
from __future__ import annotations

import os
import sys

import numpy as np

from energy_model import CONVERTERS, Params, budget, totals
from mlcc_parts import PARTS, PLACEMENT_COST, leak_current

T_TARGET = 15 * 60          # s, required hold-up (user requirement)
T_TARGET_SAFE = 30 * 60     # s, recommended (survives one missed poll)
T_HOT = 65.0                # °C, maximum operating temperature (revised from 80 °C)
V_TOP = 6.2                 # V, recommended bank top voltage (TPS62840: 6.5 V rec. max)

# capacitance de-rating on top of the 25 °C DC-bias curve
#   hot typical : TCC under bias at +65..85 °C is -5..+5 % -> -5 %, ageing -5 %
#   pessimistic : additionally tolerance M (-20 %)
CAP_HOT = 0.95 * 0.95
CAP_WORST = 0.80 * 0.95 * 0.95

# key: (stat, temperature, capacitance factor, leakage level, label)
CORNER_SPEC = {
    "typ25": ("typ", 25.0, 1.0, "lav", "typ 25 °C"),
    "typ65": ("typ", T_HOT, CAP_HOT, "lav", f"typ {T_HOT:.0f} °C"),
    "max65": ("max", T_HOT, CAP_WORST, "middels", f"maks {T_HOT:.0f} °C"),
}


def part_by_name(name):
    return next(p for p in PARTS if p["name"] == name)


def c_of_v(part, v):
    vv, rr = zip(*part["cv"])
    return part["c_nom"] * np.interp(v, vv, rr)


def corners(mcu="STM32U073", comparator="TLV3691"):
    out = {}
    for key, (stat, temp, cap, leak, label) in CORNER_SPEC.items():
        items = budget(stat, temp, Params(), mcu=mcu, comparator=comparator)
        i1, ib = totals(items)
        buck_iq = next(it.current for it in items if it.name.startswith("Buck Iq"))
        out[key] = dict(i1v8=i1, ibank=ib, cap=cap, leak=leak, temp=temp, label=label,
                        buck_iq=buck_iq)
    return out


def _kw(c, leak=None):
    return dict(i1v8=c["i1v8"], ibank=c["ibank"], cap_factor=c["cap"],
                leak=leak or c["leak"], temp=c["temp"], buck_iq=c["buck_iq"])


def _n(n):
    return "lekk." if n is None else str(n)


def bank_current(part, n, v, conv, i1v8, ibank, leak, temp, buck_iq=0.0):
    """Total current drawn from the bank at voltage(s) v."""
    if conv.extra.get("replaces_buck_iq"):
        ibank = ibank - buck_iq
    v = np.atleast_1d(np.asarray(v, dtype=float))
    i_conv = np.array([conv.i_bank(x, i1v8, ibank) for x in v])
    return i_conv + n * leak_current(part, v, leak, temp)


def bank_holdup(part, n, v_top, conv, i1v8, ibank, cap_factor, leak, temp, buck_iq=0.0,
                n_steps=500):
    """Hold-up time [s] for n capacitors charged to v_top."""
    v_min = conv.vin_min
    if v_top <= v_min:
        return 0.0
    v = np.linspace(v_min, v_top, n_steps)
    c = n * c_of_v(part, v) * cap_factor
    i = bank_current(part, n, v, conv, i1v8, ibank, leak, temp, buck_iq)
    integrand = c / i
    return float(np.sum(0.5 * (integrand[1:] + integrand[:-1]) * np.diff(v)))


def usable(part, v_top, v_min):
    """Usable charge [C] and energy [J] per part between v_min and v_top (25 °C)."""
    v = np.linspace(v_min, v_top, 600)
    c = c_of_v(part, v)
    q = float(np.sum(0.5 * (c[1:] + c[:-1]) * np.diff(v)))
    e = float(np.sum(0.5 * (c[1:] * v[1:] + c[:-1] * v[:-1]) * np.diff(v)))
    return q, e


def parts_needed(part, v_top, conv, t_target, **kw):
    """Smallest N giving hold-up >= t_target (None if leakage-limited)."""
    lo, hi = 1, 1
    while bank_holdup(part, hi, v_top, conv, **kw) < t_target:
        hi *= 2
        if hi > 4096:
            return None
    while lo < hi:
        mid = (lo + hi) // 2
        if bank_holdup(part, mid, v_top, conv, **kw) >= t_target:
            hi = mid
        else:
            lo = mid + 1
    return lo


def charge_time_r(part, n, v_from, v_to, v_src, r_lim, i_load=0.5e-3, steps=400):
    """Charge time [s] through r_lim from source v_src (LDO out minus diode)."""
    v = np.linspace(v_from, v_to, steps)
    c = n * c_of_v(part, v)
    i = (v_src - v) / r_lim - i_load
    if np.any(i <= 0):
        return float("inf")
    integrand = c / i
    return float(np.sum(0.5 * (integrand[1:] + integrand[:-1]) * np.diff(v)))


def charge_time_cc(part, n, v_from, v_to, i_cc, i_load=0.5e-3, steps=400):
    """Charge time [s] with a constant-current source (CC phase only)."""
    v = np.linspace(v_from, v_to, steps)
    c = n * c_of_v(part, v)
    q = float(np.sum(0.5 * (c[1:] + c[:-1]) * np.diff(v)))
    return q / (i_cc - i_load)


# ---------------------------------------------------------------------------
# Supercapacitor comparison (constant capacitance, constant leakage)
# ---------------------------------------------------------------------------
SUPERCAPS = [
    dict(name="Murata DMH 35 mF 4,5 V (DMHA14R5V353M4ATA0)", c=35e-3, v_top=4.2,
         temp="−40…+85 °C", size="20 × 20 × 0,4 mm", esr="0,3 Ω"),
    dict(name="Seiko CPH3225A 11 mF 3,3 V", c=11e-3, v_top=3.2,
         temp="−20…+60 °C (passer ikke)", size="3,2 × 2,5 × 0,9 mm", esr="160 Ω"),
]


def supercap_table(conv_name="TPS62840 buck", i_cc=25e-3):
    conv = CONVERTERS[conv_name]
    cs = corners()
    print(f"\n=== Superkondensator som energilager ({conv_name}, ned til {conv.vin_min} V)")
    for sc in SUPERCAPS:
        e = 0.5 * sc["c"] * (sc["v_top"] ** 2 - conv.vin_min ** 2)
        t_start = sc["c"] * 2.0 / i_cc
        t_full = sc["c"] * sc["v_top"] / i_cc
        print(f"{sc['name']}: {sc['temp']}, {sc['size']}, ESR {sc['esr']}")
        print(f"   brukbar energi {e*1e3:.0f} mJ; kaldstart til 2 V {t_start:.1f} s, "
              f"helt full {t_full:.1f} s ved {i_cc*1e3:.0f} mA")
        for i_leak in (0.5e-6, 2e-6, 5e-6):
            ts = []
            for key in ("typ25", "typ65", "max65"):
                c = cs[key]
                v = np.linspace(conv.vin_min, sc["v_top"], 300)
                i = np.array([conv.i_bank(x, c["i1v8"], c["ibank"]) for x in v]) + i_leak
                cap = sc["c"] * (0.9 if key != "typ25" else 1.0)
                ts.append(float(np.trapezoid(cap / i, v)) / 3600)
            print(f"   lekkasje {i_leak*1e6:3.1f} µA: drift {ts[0]:5.1f} h (25 °C) / "
                  f"{ts[1]:5.1f} h (typ 65 °C) / {ts[2]:5.1f} h (maks 65 °C)")


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------
def print_corners(mcu="STM32U073"):
    cs = corners(mcu)
    print(f"\nLasthjørner ({mcu}):")
    for c in cs.values():
        print(f"  {c['label']:12s}: {c['i1v8']*1e6:6.2f} µA på 1,8 V, {c['ibank']*1e9:4.0f} nA fra bank, "
              f"kapasitansfaktor {c['cap']:.2f}, lekkasje '{c['leak']}' ved {c['temp']:.0f} °C")


def table_parts(v_tops, conv_name="TPS62840 buck"):
    conv = CONVERTERS[conv_name]
    cs = corners()
    print(f"\n=== Antall kondensatorer, {conv_name} (Vmin {conv.vin_min} V), STM32U073")
    print(f"{'del':24s} {'Vtopp':>5s} {'E/stk':>8s} {'Ilk25':>7s} {'Ilk65':>7s} "
          f"{'N15/25':>6s} {'N30/25':>6s} {'N15/65':>6s} {'N30/65':>6s} {'N15maks65':>9s} "
          f"{'kost':>6s} {'mm²':>5s}   (kost/areal for N30/65)")
    rows = []
    for part in PARTS:
        for vt in v_tops:
            if vt > part["v_rated"] or vt > 6.5:
                continue
            q, e = usable(part, vt, conv.vin_min)
            n = {}
            for key, ck, t in (("15/25", "typ25", T_TARGET), ("30/25", "typ25", T_TARGET_SAFE),
                               ("15/65", "typ65", T_TARGET), ("30/65", "typ65", T_TARGET_SAFE),
                               ("15max", "max65", T_TARGET)):
                n[key] = parts_needed(part, vt, conv, t, **_kw(cs[ck]))
            il25 = leak_current(part, vt, "lav", 25.0)
            il65 = leak_current(part, vt, "lav", T_HOT)
            nref = n["30/65"]
            cost = nref * (part["price"] + PLACEMENT_COST) if nref else float("nan")
            area = nref * part["area"] if nref else float("nan")
            rows.append(dict(part=part, vt=vt, e=e, n=n, cost=cost, area=area))
            print(f"{part['name']:24s} {vt:5.1f} {e*1e3:7.2f}m {il25*1e9:6.1f}n {il65*1e9:6.0f}n "
                  f"{_n(n['15/25']):>6s} {_n(n['30/25']):>6s} {_n(n['15/65']):>6s} "
                  f"{_n(n['30/65']):>6s} {_n(n['15max']):>9s} {cost:6.2f} {area:5.0f}")
    return rows


def table_leak_sensitivity(part_names, v_top, conv_name="TPS62840 buck"):
    conv = CONVERTERS[conv_name]
    cs = corners()
    levels = ["none", "lav", "middels", "hoy"]
    print(f"\n=== Følsomhet for kondensatorlekkasje, Vtopp = {v_top} V, N for 15 min "
          f"(typ 25 °C / typ {T_HOT:.0f} °C)")
    print(f"{'del':24s} " + " ".join(f"{lab:>14s}" for lab in ["ingen", "lav (målt)",
                                                                 "middels (10×)", "høy (100×)"]))
    for name in part_names:
        part = part_by_name(name)
        cells = []
        for lev in levels:
            n25 = parts_needed(part, v_top, conv, T_TARGET, **_kw(cs["typ25"], leak=lev))
            n65 = parts_needed(part, v_top, conv, T_TARGET, **_kw(cs["typ65"], leak=lev))
            cells.append(f"{_n(n25):>5s} / {_n(n65):<5s}")
        print(f"{name:24s} " + " ".join(f"{c:>14s}" for c in cells))


def table_mcu_compare(part_names, v_top, conv_name="TPS62840 buck"):
    conv = CONVERTERS[conv_name]
    print(f"\n=== MCU og komparator, Vtopp = {v_top} V, {conv_name}")
    print(f"{'del':24s} {'variant':28s} {'N15/25':>6s} {'N30/25':>6s} {'N15/65':>6s} "
          f"{'N30/65':>6s} {'N15maks65':>9s}")
    for name in part_names:
        part = part_by_name(name)
        for mcu, comp in (("STM32U073", "TLV3691"), ("STM32U073", "intern"),
                          ("STM32L07x", "TLV3691"), ("STM32L07x+BOR", "TLV3691")):
            cs = corners(mcu, comp)
            vals = [parts_needed(part, v_top, conv, t, **_kw(cs[k]))
                    for k, t in (("typ25", T_TARGET), ("typ25", T_TARGET_SAFE),
                                 ("typ65", T_TARGET), ("typ65", T_TARGET_SAFE),
                                 ("max65", T_TARGET))]
            print(f"{name:24s} {mcu + ' + ' + comp:28s} " +
                  " ".join(f"{_n(v):>6s}" for v in vals[:4]) + f" {_n(vals[4]):>9s}")


def table_charging(part_name, n, v_top=V_TOP):
    p = part_by_name(part_name)
    print(f"\n=== Lading av {n} × {part_name} til {v_top} V (0,5 mA last under avspørring)")
    v_src = v_top + 0.05
    for r in (68.0, 100.0):
        print(f"  R-begrenset {r:.0f} Ω: topp {v_src/r*1e3:3.0f} mA, kaldstart 0→2 V "
              f"{charge_time_r(p, n, 0, 2.0, v_src, r):.2f} s, 0→{v_top-0.1:.1f} V "
              f"{charge_time_r(p, n, 0, v_top - 0.1, v_src, r):.2f} s, påfyll "
              f"{v_top-0.7:.1f}→{v_top-0.1:.1f} V {charge_time_r(p, n, v_top - 0.7, v_top - 0.1, v_src, r):.2f} s")
    for icc in (20e-3, 30e-3):
        print(f"  Konstantstrøm {icc*1e3:.0f} mA:   topp {icc*1e3:3.0f} mA, kaldstart 0→2 V "
              f"{charge_time_cc(p, n, 0, 2.0, icc):.2f} s, 0→{v_top-0.1:.1f} V "
              f"{charge_time_cc(p, n, 0, v_top - 0.1, icc):.2f} s, påfyll "
              f"{v_top-0.7:.1f}→{v_top-0.1:.1f} V {charge_time_cc(p, n, v_top - 0.7, v_top - 0.1, icc):.2f} s")


# Charger in schematic rev 0.2: R103 from VIN in front of the TPS7A1601 (6.59 V) and BAS116.
# Drops in the current path: SS16 ≈0.35 V, LDO dropout ≈0.1 V, BAS116 ≈0.6 V at mA. The LDO
# needs ≥ 3 V on its input to conduct, so while the bank is below ≈2.3 V the resistor sees
# VIN − 0.35 − 3 V.
V_SS16, V_LDO_DO, V_BAS116, V_LDO_MIN = 0.35, 0.1, 0.6, 3.0


def charge_time_vin_r(part, n, v_from, v_to, v_in, r_lim, i_load=0.5e-3, steps=400):
    """Charge time [s] of the bank through r_lim placed in front of the charger LDO."""
    v = np.linspace(v_from, v_to, steps)
    c = n * c_of_v(part, v)
    v_ldo_in = np.maximum(V_LDO_MIN, v + V_BAS116 + V_LDO_DO)
    i = (v_in - V_SS16 - v_ldo_in) / r_lim - i_load
    if np.any(i <= 0):
        return float("inf")
    integrand = c / i
    return float(np.sum(0.5 * (integrand[1:] + integrand[:-1]) * np.diff(v)))


def table_charging_vin_r(part_name, n, r_lim=1000.0, v_top=V_TOP, vins=(9.0, 12.0, 24.0, 28.0)):
    p = part_by_name(part_name)
    print(f"\n=== Lading via {r_lim:.0f} Ω foran lader-LDO-en, {n} × {part_name} til {v_top} V (0,5 mA last)")
    for vin in vins:
        i_pk = (vin - V_SS16 - V_LDO_MIN) / r_lim
        i_end = (vin - V_SS16 - V_LDO_DO - V_BAS116 - (v_top - 0.1)) / r_lim
        print(f"  VIN {vin:4.1f} V: topp {i_pk*1e3:4.1f} mA ({i_pk**2*r_lim:.2f} W i R), ved {v_top-0.1:.1f} V "
              f"{i_end*1e3:4.1f} mA, kaldstart 0→2 V {charge_time_vin_r(p, n, 0, 2.0, vin, r_lim):.2f} s, "
              f"0→{v_top-0.1:.1f} V {charge_time_vin_r(p, n, 0, v_top - 0.1, vin, r_lim):.2f} s, påfyll "
              f"{v_top-0.7:.1f}→{v_top-0.1:.1f} V {charge_time_vin_r(p, n, v_top - 0.7, v_top - 0.1, vin, r_lim):.2f} s")
    v_min = v_top - 0.1 + V_SS16 + V_LDO_DO + V_BAS116 + 0.5e-3 * r_lim
    print(f"  Laveste VIN som når {v_top-0.1:.1f} V under 0,5 mA last: {v_min:.1f} V")


# ---------------------------------------------------------------------------
# Plots
# ---------------------------------------------------------------------------
# Charger in schematic rev 0.4: onsemi NSIC2020JBT3G constant-current regulator (CCR) in front of
# the LDO. Normalised I(Vak)/Ireg digitised from the NSIC2020JB/D Figure 2 curve (25 °C); Ireg is
# 20 mA ±15 % (17–23 mA) and rises ~3 mA at −40 °C.
CCR_VAK = np.array([0.0, 0.5, 1.0, 1.15, 1.45, 1.95, 3.2, 7.5, 120.0])
CCR_FRAC = np.array([0.0, 0.495, 0.755, 0.80, 0.85, 0.90, 0.95, 1.0, 1.0])


def ccr_current(v_ak, i_reg=20e-3):
    return i_reg * np.interp(v_ak, CCR_VAK, CCR_FRAC)


def charge_time_vin_ccr(part, n, v_from, v_to, v_in, i_reg=20e-3, i_load=0.5e-3, steps=400):
    """Charge time [s] of the bank through the CCR placed in front of the charger LDO."""
    v = np.linspace(v_from, v_to, steps)
    c = n * c_of_v(part, v)
    v_ldo_in = np.maximum(V_LDO_MIN, v + V_BAS116 + V_LDO_DO)
    i = ccr_current(v_in - V_SS16 - v_ldo_in, i_reg) - i_load
    if np.any(i <= 0):
        return float("inf")
    integrand = c / i
    return float(np.sum(0.5 * (integrand[1:] + integrand[:-1]) * np.diff(v)))


def table_charging_vin_ccr(part_name, n, v_top=V_TOP, vins=(9.0, 12.0, 24.0, 28.0)):
    p = part_by_name(part_name)
    print(f"\n=== Lading via CCR NSIC2020JB (20 mA ±15 %) foran lader-LDO-en, {n} × {part_name} til {v_top} V "
          f"(0,5 mA last)")
    for vin in vins:
        v_ak0 = vin - V_SS16 - V_LDO_MIN
        i_end = ccr_current(vin - V_SS16 - V_LDO_DO - V_BAS116 - (v_top - 0.1)) * 1e3
        ts = [charge_time_vin_ccr(p, n, 0, v_top - 0.1, vin, ir) for ir in (23e-3, 20e-3, 17e-3)]
        print(f"  VIN {vin:4.1f} V: maks {v_ak0 * 23e-3:.2f} W i CCR, ved {v_top-0.1:.1f} V {i_end:4.1f} mA, "
              f"kaldstart 0→2 V {charge_time_vin_ccr(p, n, 0, 2.0, vin):.2f} s, "
              f"0→{v_top-0.1:.1f} V {ts[1]:.2f} s ({ts[0]:.2f}–{ts[2]:.2f} s), påfyll "
              f"{v_top-0.7:.1f}→{v_top-0.1:.1f} V {charge_time_vin_ccr(p, n, v_top - 0.7, v_top - 0.1, vin):.2f} s")
    # lowest VIN that still feeds 0.5 mA (MCU stop + converters) at full bank, and 3 mA (MCU running)
    for i_l in (0.5e-3, 3e-3):
        v_ak = float(np.interp(i_l / 17e-3, CCR_FRAC[:8], CCR_VAK[:8]))
        v_min = v_top - 0.1 + V_SS16 + V_LDO_DO + V_BAS116 + v_ak
        print(f"  Laveste VIN som holder banken på {v_top-0.1:.1f} V med {i_l*1e3:.1f} mA last: {v_min:.1f} V")


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def plot_cv(path):
    plt = _plt()
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for part in PARTS:
        vv = np.linspace(0, part["v_rated"], 100)
        ax[0].plot(vv, c_of_v(part, vv) / part["c_nom"] * 100, label=part["name"])
        ax[1].plot(vv, c_of_v(part, vv) * 1e6, label=part["name"])
    ax[0].set_xlabel("DC-spenning [V]")
    ax[0].set_ylabel("Gjenværende kapasitans [%]")
    ax[1].set_xlabel("DC-spenning [V]")
    ax[1].set_ylabel("Effektiv kapasitans [µF]")
    for a in ax:
        a.grid(alpha=0.3)
    ax[1].set_xlim(0, 16)
    ax[1].legend(fontsize=7)
    fig.suptitle("MLCC DC-bias ved 25 °C (produsentdata, se mlcc_parts.py)")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_energy_per_part(path, conv_name="TPS62840 buck"):
    plt = _plt()
    conv = CONVERTERS[conv_name]
    fig, ax = plt.subplots(1, 3, figsize=(14, 4.2))
    for part in PARTS:
        vmax = min(part["v_rated"], 6.4)
        vt = np.linspace(conv.vin_min + 0.05, vmax, 60)
        e = np.array([usable(part, x, conv.vin_min)[1] for x in vt])
        ax[0].plot(vt, e * 1e3, label=part["name"])
        ax[1].plot(vt, e * 1e3 / (part["price"] + PLACEMENT_COST), label=part["name"])
        ax[2].plot(vt, e * 1e6 / part["area"], label=part["name"])
    ax[0].set_ylabel("Brukbar energi per stk [mJ]")
    ax[1].set_ylabel("mJ per USD (indikativ pris + montering)")
    ax[2].set_ylabel("µJ per mm² kortareal")
    for a in ax:
        a.set_xlabel(f"Bankspenning, topp [V]  (ned til {conv.vin_min} V)")
        a.axvline(V_TOP, color="k", lw=0.7, ls=":")
        a.grid(alpha=0.3)
    ax[0].legend(fontsize=7)
    fig.suptitle(f"Brukbar energi per kondensator ned til {conv.vin_min} V ({conv_name}), "
                 f"25 °C, uten lekkasje. Stiplet: anbefalt topp {V_TOP} V")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_holdup_vs_n(path, part_name, v_top, conv_name="TPS62840 buck", n_max=60):
    plt = _plt()
    part = part_by_name(part_name)
    conv = CONVERTERS[conv_name]
    cs = corners()
    ns = np.arange(1, n_max + 1)
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    colors = {"typ25": "#2a6fb0", "typ65": "#d07020", "max65": "#b03030"}
    for key in ("typ25", "typ65", "max65"):
        c = cs[key]
        t = [bank_holdup(part, int(n), v_top, conv, **_kw(c)) / 60 for n in ns]
        ax.plot(ns, t, color=colors[key], label=f"{c['label']}, lekkasje '{c['leak']}'")
        t_hi = [bank_holdup(part, int(n), v_top, conv, **_kw(c, leak="hoy")) / 60 for n in ns]
        ax.plot(ns, t_hi, "--", color=colors[key], alpha=0.6, label=f"{c['label']}, lekkasje 'høy' (100×)")
    ax.axhline(15, color="k", lw=0.8)
    ax.axhline(30, color="k", lw=0.8, ls=":")
    ax.text(n_max * 0.98, 15.5, "15 min", ha="right", fontsize=7)
    ax.text(n_max * 0.98, 30.5, "30 min", ha="right", fontsize=7)
    ax.set_xlabel(f"Antall kondensatorer ({part_name})")
    ax.set_ylabel("Drift uten ekstern strøm [min]")
    ax.set_ylim(0, 120)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, loc="upper left")
    ax.set_title(f"Drift vs. antall, V_topp = {v_top} V, {conv_name}, STM32U073")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_discharge(path, part_name, n, v_top, conv_name="TPS62840 buck"):
    plt = _plt()
    part = part_by_name(part_name)
    conv = CONVERTERS[conv_name]
    cs = corners()
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    colors = {"typ25": "#2a6fb0", "typ65": "#d07020", "max65": "#b03030"}
    for key in ("typ25", "typ65", "max65"):
        c = cs[key]
        v = np.linspace(v_top, conv.vin_min, 300)
        t = [0.0]
        for a, b in zip(v[:-1], v[1:]):
            vm = 0.5 * (a + b)
            cap = n * c_of_v(part, vm) * c["cap"]
            i = bank_current(part, n, vm, conv, c["i1v8"], c["ibank"], c["leak"], c["temp"],
                             c["buck_iq"])[0]
            t.append(t[-1] + cap * (a - b) / i)
        ax.plot(np.array(t) / 60, v, color=colors[key], label=f"{c['label']} ({t[-1]/60:.0f} min)")
    ax.axvline(10, color="k", lw=0.8, ls=":")
    ax.text(10.3, v_top - 0.2, "neste avspørring\n(normalt)", fontsize=7, va="top")
    ax.set_xlabel("Tid etter at ekstern strøm forsvant [min]")
    ax.set_ylabel("Bankspenning [V]")
    ax.set_xlim(0, 180)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    ax.set_title(f"Utlading: {n} × {part_name}, {conv_name}, STM32U073")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    here = os.path.dirname(os.path.abspath(__file__))
    img = os.path.join(here, "..", "docs", "img")
    os.makedirs(img, exist_ok=True)
    rec = "47µF 16V X5R 1210"
    print_corners()
    table_parts([5.5, V_TOP])
    table_leak_sensitivity(["100µF 6,3V X5R 1206", "100µF 10V X5R 1210", rec,
                            "22µF 25V X7R 1210"], V_TOP)
    table_mcu_compare(["100µF 10V X5R 1210", rec], V_TOP)
    for n in (20, 30):
        table_charging(rec, n)
    table_charging_vin_r(rec, 30)
    table_charging_vin_ccr(rec, 30)
    supercap_table()
    p = part_by_name(rec)
    conv = CONVERTERS["TPS62840 buck"]
    for vt in (5.5, V_TOP, 6.4):
        print(f"{rec} @ {vt} V: brukbar energi {usable(p, vt, conv.vin_min)[1]*1e3:.2f} mJ/stk")
    for n in (20, 30):
        cs = corners()
        ts = [bank_holdup(p, n, V_TOP, conv, **_kw(cs[k])) / 60 for k in ("typ25", "typ65", "max65")]
        print(f"{n} × {rec} @ {V_TOP} V, U073: typ25 {ts[0]:.0f} min, typ65 {ts[1]:.0f} min, "
              f"maks65 {ts[2]:.0f} min")
    plot_cv(os.path.join(img, "mlcc_dcbias.png"))
    plot_energy_per_part(os.path.join(img, "mlcc_energi_per_del.png"))
    plot_holdup_vs_n(os.path.join(img, "holdup_vs_antall.png"), rec, V_TOP)
    plot_discharge(os.path.join(img, "utlading.png"), rec, 30, V_TOP)
