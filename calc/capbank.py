"""
MLCC energy-bank sizing for the 05103 interface board.

For every candidate MLCC and bank top voltage it computes
  * usable charge and energy per capacitor (DC-bias curve integrated, not C*V^2/2)
  * hold-up time for N capacitors, including load, converter and leakage
  * number of capacitors (and cost / area) needed for a target hold-up time

The bank is discharged from V_top down to the converter's minimum input
voltage. With a voltage-dependent capacitance C(V):
      dQ = C(V) dV ,   dt = N*C(V) dV / ( I_conv(V) + N*I_leak(V) )
I_conv(V) is the current the converter draws from the bank to deliver the
1.8 V load (energy_model.py), I_leak(V) the leakage of one capacitor
(mlcc_parts.py).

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

# capacitance de-rating on top of the 25 °C DC-bias curve
#   hot typical : TCC under bias at +85 °C is -5..+5 % (TDK/Samsung data) -> -5 %,
#                 x ageing over life (-5 %, X5R ~1-6 %/decade-hour)
#   pessimistic : additionally tolerance M (-20 %)
#   (cold end: TCC under bias at -40..-55 °C is -8..-17 %, but the load is far
#    lower there, so cold is not the sizing corner)
CAP_HOT = 0.95 * 0.95
CAP_WORST = 0.80 * 0.95 * 0.95

CORNER_SPEC = {
    "typ25": ("typ", 25.0, 1.0, "typ25", "typ 25 °C"),
    "typ80": ("typ", 80.0, CAP_HOT, "hot80", "typ 80 °C"),
    "max80": ("max", 80.0, CAP_WORST, "hot80", "maks 80 °C"),
}


def part_by_name(name):
    return next(p for p in PARTS if p["name"] == name)


def c_of_v(part, v):
    vv, rr = zip(*part["cv"])
    return part["c_nom"] * np.interp(v, vv, rr)


def corners(mcu="STM32U073"):
    out = {}
    for key, (stat, temp, cap, leak, label) in CORNER_SPEC.items():
        items = budget(stat, temp, Params(), mcu=mcu)
        i1, ib = totals(items)
        buck_iq = next(it.current for it in items if it.name.startswith("Buck Iq"))
        out[key] = dict(i1v8=i1, ibank=ib, cap=cap, leak=leak, label=label, buck_iq=buck_iq)
    return out


def _kw(c, leak=None):
    return dict(i1v8=c["i1v8"], ibank=c["ibank"], cap_factor=c["cap"],
                leak_corner=leak or c["leak"], buck_iq=c["buck_iq"])


def _n(n):
    return "lekk." if n is None else str(n)


def bank_current(part, n, v, conv, i1v8, ibank, leak_corner, buck_iq=0.0):
    """Total current drawn from the bank at voltage(s) v."""
    if conv.extra.get("replaces_buck_iq"):
        ibank = ibank - buck_iq
    v = np.atleast_1d(np.asarray(v, dtype=float))
    i_conv = np.array([conv.i_bank(x, i1v8, ibank) for x in v])
    return i_conv + n * leak_current(part, v, leak_corner)


def bank_holdup(part, n, v_top, conv, i1v8, ibank, cap_factor, leak_corner, buck_iq=0.0,
                n_steps=500):
    """Hold-up time [s] for n capacitors charged to v_top."""
    v_min = conv.vin_min
    if v_top <= v_min:
        return 0.0
    v = np.linspace(v_min, v_top, n_steps)
    c = n * c_of_v(part, v) * cap_factor
    i = bank_current(part, n, v, conv, i1v8, ibank, leak_corner, buck_iq)
    integrand = c / i
    return float(np.sum(0.5 * (integrand[1:] + integrand[:-1]) * np.diff(v)))


def usable(part, v_top, v_min):
    """Usable charge [C] and energy [J] per part between v_min and v_top (25 °C)."""
    v = np.linspace(v_min, v_top, 600)
    c = c_of_v(part, v)
    q = float(np.sum(0.5 * (c[1:] + c[:-1]) * np.diff(v)))
    e = float(np.sum(0.5 * (c[1:] * v[1:] + c[:-1] * v[:-1]) * np.diff(v)))
    return q, e


def parts_needed(part, v_top, conv, t_target, i1v8, ibank, cap_factor, leak_corner,
                 buck_iq=0.0):
    """Smallest N giving hold-up >= t_target (None if leakage-limited)."""
    kw = dict(i1v8=i1v8, ibank=ibank, cap_factor=cap_factor, leak_corner=leak_corner,
              buck_iq=buck_iq)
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


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------
def print_corners():
    cs = corners()
    print("\nLasthjørner (fra energy_model.py):")
    for k, c in cs.items():
        print(f"  {c['label']:12s}: {c['i1v8']*1e6:6.2f} µA på 1,8 V-skinnen, "
              f"{c['ibank']*1e9:5.0f} nA direkte fra bank, kapasitansfaktor {c['cap']:.2f}, "
              f"lekkasjehjørne {c['leak']}")


def table_parts(v_tops, conv_name="TPS62840 buck"):
    conv = CONVERTERS[conv_name]
    cs = corners()
    print(f"\n=== Antall kondensatorer, omformer: {conv_name} (Vmin {conv.vin_min} V), "
          f"lekkasje 'middels'")
    hdr = (f"{'del':24s} {'Vtopp':>5s} {'Q/stk':>7s} {'E/stk':>8s} {'Ilk25':>7s} {'Ilk80':>7s} "
           f"{'N15/25':>6s} {'N15/80':>6s} {'N30/25':>6s} {'N30/80':>6s} {'N15maks80':>9s} "
           f"{'kost':>6s} {'mm²':>6s}")
    print(hdr + "   (kost/areal for N15/80)")
    rows = []
    for part in PARTS:
        for vt in v_tops:
            if vt > part["v_rated"] or vt > conv.vin_max:
                continue
            q, e = usable(part, vt, conv.vin_min)
            n = {}
            for key, tt in (("15/25", ("typ25", T_TARGET)), ("15/80", ("typ80", T_TARGET)),
                            ("30/25", ("typ25", T_TARGET_SAFE)), ("30/80", ("typ80", T_TARGET_SAFE)),
                            ("15max80", ("max80", T_TARGET))):
                n[key] = parts_needed(part, vt, conv, tt[1], **_kw(cs[tt[0]]))
            il25 = leak_current(part, np.array([vt]), "typ25")[0]
            il80 = leak_current(part, np.array([vt]), "hot80")[0]
            nref = n["15/80"]
            cost = nref * (part["price"] + PLACEMENT_COST) if nref else float("nan")
            area = nref * part["area"] if nref else float("nan")
            rows.append(dict(part=part, vt=vt, q=q, e=e, n=n, cost=cost, area=area,
                             il25=il25, il80=il80))
            print(f"{part['name']:24s} {vt:5.1f} {q*1e6:6.0f}µC {e*1e3:7.2f}mJ "
                  f"{il25*1e9:6.1f}n {il80*1e9:6.0f}n "
                  f"{_n(n['15/25']):>6s} {_n(n['15/80']):>6s} {_n(n['30/25']):>6s} "
                  f"{_n(n['30/80']):>6s} {_n(n['15max80']):>9s} {cost:6.2f} {area:6.0f}")
    return rows


def table_leak_sensitivity(part_names, v_top, conv_name="TPS62840 buck"):
    """How the required number of capacitors depends on the (uncertain) leakage."""
    conv = CONVERTERS[conv_name]
    cs = corners()
    levels = [("ingen", "none", "none"), ("lav", "low25", "low80"),
              ("middels", "typ25", "hot80"), ("høy", "high25", "high80")]
    print(f"\n=== Følsomhet for kondensatorlekkasje, Vtopp = {v_top} V, {conv_name}, "
          f"N for {T_TARGET/60:.0f} min (typ 25 °C / typ 80 °C)")
    print(f"{'del':24s} " + " ".join(f"{lab:>16s}" for lab, _, _ in levels))
    for name in part_names:
        part = part_by_name(name)
        cells = []
        for _, l25, l80 in levels:
            n25 = parts_needed(part, v_top, conv, T_TARGET, **_kw(cs["typ25"], leak=l25))
            n80 = parts_needed(part, v_top, conv, T_TARGET, **_kw(cs["typ80"], leak=l80))
            cells.append(f"{_n(n25):>6s} / {_n(n80):<6s}")
        print(f"{name:24s} " + " ".join(f"{c:>16s}" for c in cells))


def table_mcu_compare(part_names, v_top, conv_name="TPS62840 buck"):
    """Required N for each MCU family (Stop-mode leakage dominates when hot)."""
    conv = CONVERTERS[conv_name]
    print(f"\n=== MCU-valgets betydning, Vtopp = {v_top} V, {conv_name}, lekkasje middels")
    print(f"{'del':24s} {'MCU':10s} {'N15/25':>6s} {'N30/25':>6s} {'N15/80':>6s} {'N30/80':>6s} "
          f"{'N15maks80':>9s}")
    for name in part_names:
        part = part_by_name(name)
        for mcu in ("STM32U073", "STM32L07x"):
            cs = corners(mcu)
            vals = [parts_needed(part, v_top, conv, t, **_kw(cs[k]))
                    for k, t in (("typ25", T_TARGET), ("typ25", T_TARGET_SAFE), ("typ80", T_TARGET),
                                 ("typ80", T_TARGET_SAFE), ("max80", T_TARGET))]
            print(f"{name:24s} {mcu:10s} " + " ".join(f"{_n(v):>6s}" for v in vals[:4])
                  + f" {_n(vals[4]):>9s}")


def table_converters(part_name, n, v_tops):
    part = part_by_name(part_name)
    cs = corners()
    print(f"\n=== Omformer-sammenligning, {n} stk {part_name} (lekkasje middels)")
    print(f"{'omformer':28s} {'Vtopp':>5s} {'Vmin':>5s} {'typ25':>9s} {'typ80':>9s} {'maks80':>9s}")
    for cname, conv in CONVERTERS.items():
        for vt in v_tops:
            if vt > conv.vin_max or vt > part["v_rated"] or vt <= conv.vin_min:
                continue
            ts = [bank_holdup(part, n, vt, conv, **_kw(cs[k])) / 60 for k in ("typ25", "typ80", "max80")]
            print(f"{cname:28s} {vt:5.1f} {conv.vin_min:5.2f} "
                  + " ".join(f"{t:7.1f} m" for t in ts))


def charge_time(part, n, v_from, v_to, v_src, r_lim, cap_factor=1.0, i_load=1e-3, steps=400):
    """Charge time [s] through r_lim from a source v_src (LDO output minus diode drop)."""
    v = np.linspace(v_from, v_to, steps)
    c = n * c_of_v(part, v) * cap_factor
    i = (v_src - v) / r_lim - i_load
    if np.any(i <= 0):
        return float("inf")
    integrand = c / i
    return float(np.sum(0.5 * (integrand[1:] + integrand[:-1]) * np.diff(v)))


# ---------------------------------------------------------------------------
# Plots
# ---------------------------------------------------------------------------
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
        vmax = min(part["v_rated"], conv.vin_max)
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
        a.grid(alpha=0.3)
    ax[0].legend(fontsize=7)
    fig.suptitle(f"Brukbar energi per kondensator ned til {conv.vin_min} V ({conv_name}), "
                 f"25 °C, uten lekkasje")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_holdup_vs_n(path, part_name, v_top, conv_name="TPS62840 buck", n_max=80):
    plt = _plt()
    part = part_by_name(part_name)
    conv = CONVERTERS[conv_name]
    cs = corners()
    ns = np.arange(1, n_max + 1)
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    colors = {"typ25": "#2a6fb0", "typ80": "#d07020", "max80": "#b03030"}
    for key in ("typ25", "typ80", "max80"):
        c = cs[key]
        t = [bank_holdup(part, int(n), v_top, conv, **_kw(c)) / 60 for n in ns]
        ax.plot(ns, t, color=colors[key], label=f"{c['label']}, lekkasje middels")
        t_hi = [bank_holdup(part, int(n), v_top, conv,
                            **_kw(c, leak="high25" if key == "typ25" else "high80")) / 60 for n in ns]
        ax.plot(ns, t_hi, "--", color=colors[key], alpha=0.6, label=f"{c['label']}, lekkasje høy")
    ax.axhline(15, color="k", lw=0.8)
    ax.axhline(30, color="k", lw=0.8, ls=":")
    ax.text(n_max * 0.98, 15.5, "15 min", ha="right", fontsize=7)
    ax.text(n_max * 0.98, 30.5, "30 min", ha="right", fontsize=7)
    ax.set_xlabel(f"Antall kondensatorer ({part_name})")
    ax.set_ylabel("Drift uten ekstern strøm [min]")
    ax.set_ylim(0, 120)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, loc="upper left")
    ax.set_title(f"Drift vs. antall kondensatorer, V_topp = {v_top} V, {conv_name}")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_discharge(path, part_name, n, v_top, conv_name="TPS62840 buck"):
    plt = _plt()
    part = part_by_name(part_name)
    conv = CONVERTERS[conv_name]
    cs = corners()
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    colors = {"typ25": "#2a6fb0", "typ80": "#d07020", "max80": "#b03030"}
    for key in ("typ25", "typ80", "max80"):
        c = cs[key]
        v = np.linspace(v_top, conv.vin_min, 300)
        t = [0.0]
        for a, b in zip(v[:-1], v[1:]):
            vm = 0.5 * (a + b)
            cap = n * c_of_v(part, vm) * c["cap"]
            i = bank_current(part, n, vm, conv, c["i1v8"], c["ibank"], c["leak"], c["buck_iq"])[0]
            t.append(t[-1] + cap * (a - b) / i)
        ax.plot(np.array(t) / 60, v, color=colors[key], label=c["label"])
    ax.axvline(10, color="k", lw=0.8, ls=":")
    ax.text(10.3, v_top - 0.2, "neste avspørring\n(normalt)", fontsize=7, va="top")
    ax.set_xlabel("Tid etter at ekstern strøm forsvant [min]")
    ax.set_ylabel("Bankspenning [V]")
    ax.set_xlim(0, 120)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    ax.set_title(f"Utlading: {n} × {part_name}, {conv_name}, lekkasje middels")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    here = os.path.dirname(os.path.abspath(__file__))
    img = os.path.join(here, "..", "docs", "img")
    os.makedirs(img, exist_ok=True)
    print_corners()
    table_parts([3.3, 5.0, 5.5, 6.0])
    cand = ["100µF 6,3V X5R 1206", "100µF 10V X5R 1210", "47µF 16V X5R 1210",
            "22µF 25V X7R 1210", "22µF 10V X5R 0805"]
    table_leak_sensitivity(cand, 5.5)
    table_mcu_compare(["100µF 10V X5R 1210", "47µF 16V X5R 1210"], 5.5)
    table_converters("100µF 10V X5R 1210", 40, [3.3, 3.6, 5.0, 5.5, 6.0])
    # charge time: LDO 6.0 V, diode ~0.5 V -> 5.5 V source, 68/100 ohm limit, 1 mA MCU load
    p = part_by_name("100µF 10V X5R 1210")
    for n in (20, 40, 80):
        for r in (68.0, 100.0):
            t_cold = charge_time(p, n, 0.0, 5.2, 5.5, r)
            t_top = charge_time(p, n, 4.6, 5.2, 5.5, r)
            print(f"Ladetid {n} stk, R={r:.0f} Ω: 0→5,2 V {t_cold:5.2f} s, 4,6→5,2 V {t_top:5.2f} s, "
                  f"maks strøm {5.5/r*1e3:.0f} mA")
    plot_cv(os.path.join(img, "mlcc_dcbias.png"))
    plot_energy_per_part(os.path.join(img, "mlcc_energi_per_del.png"))
    plot_holdup_vs_n(os.path.join(img, "holdup_vs_antall.png"), "47µF 16V X5R 1210", 5.5,
                     n_max=120)
    plot_discharge(os.path.join(img, "utlading.png"), "47µF 16V X5R 1210", 60, 5.5)
    for mcu in ("STM32U073", "STM32L07x"):
        cs = corners(mcu)
        p = part_by_name("47µF 16V X5R 1210")
        conv = CONVERTERS["TPS62840 buck"]
        for n in (25, 60):
            ts = [bank_holdup(p, n, 5.5, conv, **_kw(cs[k])) / 60 for k in ("typ25", "typ80", "max80")]
            print(f"{mcu}: {n} x 47µF 16V @5,5 V -> typ25 {ts[0]:.0f} min, typ80 {ts[1]:.1f} min, "
                  f"maks80 {ts[2]:.1f} min")
