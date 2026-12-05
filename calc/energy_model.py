"""
Current/energy budget for the always-on part of the 05103 interface board.

Everything is referred to the 1.8 V rail (output of the nano-power buck)
except items with domain="bank", which are drawn directly from the MLCC bank
(buck quiescent current, blocking-diode reverse current). Capacitor leakage is
handled in capbank.py.

Corners: (stat, temperature) with stat "typ" or "max".

Main sources (see docs/forstudie.md for full list):
  STM32U073 datasheet DS14548 Rev 2: Table 40 (Stop 2), Table 45 (wake-up),
  Table 32 (run current at 1.8 V), Table 69/70 (ADC, analog-switch booster),
  Table 79 (COMP), Table 51 (LSE).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

VDD = 1.8  # V, always-on rail

# ---------------------------------------------------------------------------
# Operating scenario
# ---------------------------------------------------------------------------
F_SPEED = 4.0        # Hz, counter snapshot rate (WMO 0.25 s)
F_DIR = 1.0          # Hz, direction (potentiometer) sample rate
F_BANKMON = 1 / 60   # Hz, VDD check with VREFINT (end of bank energy); no bank divider since rev 0.3

# STM32U073 Stop 2, RTC on LSE (low drive), EN_ULP=1, LPCAL=1, VDD = 1.8 V,
# all SRAM retained (DS14548 Table 40). (temperature °C, current A)
STOP2_TYP = [(25, 0.825e-6), (55, 2.40e-6), (85, 9.70e-6)]
STOP2_MAX = [(30, 2.05e-6), (55, 6.05e-6), (85, 24.0e-6)]

# STM32L07x (Cat. 5, 20 kB SRAM) Stop mode, for comparison. ESTIMATE:
# DS10685 Table 37 Stop (no RTC): 0.43/1.00 µA typ/max @25 °C, 2.25/4.90 µA @85 °C,
# plus an assumed RTC+LSE adder of 0.4 µA typ / 0.6 µA max
# (DS10685 Table 5: Stop + RTC + 20 kB RAM = 0.8 µA @1.8 V, 25 °C).
L0_STOP_TYP = [(25, 0.80e-6), (85, 2.65e-6)]
L0_STOP_MAX = [(25, 1.60e-6), (85, 5.50e-6)]

# Same, but with BOR enabled in Stop: DS10685 Table 41 IDD(PVD/BOR) = 0.7 µA @1.8 V, 25 °C
# (assumed +0.8/+1.0 µA at 85 °C typ/max). NB: with BOR enabled the L0 needs VDD >= 1.8 V
# at power-up (BOR0 rising max 1.80 V) -> run the rail at 2.0 V in that case (rev 0.3:
# TPS62842DGR, VSET 909R; hold-up numbers below are still computed at VDD = 1.8 V).
L0_BOR_STOP_TYP = [(25, 1.50e-6), (85, 3.45e-6)]
L0_BOR_STOP_MAX = [(25, 2.50e-6), (85, 6.50e-6)]

# Other vendors (datasheet values, deepest mode with 32 kHz crystal + RTC + RAM kept):
# Renesas RL78/G23 R01DS0395EJ0200 §2.3.2: sub-clock HALT, XT1, RTCLPC=1 (TAU can run
#   from fSUB here): 0.33/2.28 µA (25 °C), 1.76/20.04 µA (85 °C); + LVD ~0.02 µA.
# Renesas RA2L1 R01DS0385EJ0170 Table 2.12: Software Standby, all SRAM, 0.30/2.2 and
#   2.0/20 µA, + RTC low drive 0.11 µA typ (25 °C; assumed constant). LVD NOT included.
# TI MSPM0L2228 SLASF94A §7.5.2: STANDBY1, VDD + VBAT islands, BOR always on, 3.3 V:
#   2.3/3.7 and 4.7/8.3 µA.
RL78_TYP = [(25, 0.35e-6), (85, 1.78e-6)]
RL78_MAX = [(25, 2.30e-6), (85, 20.1e-6)]
RA2L1_TYP = [(25, 0.41e-6), (85, 2.11e-6)]
RA2L1_MAX = [(25, 2.30e-6), (85, 20.2e-6)]
MSPM0L_TYP = [(25, 2.3e-6), (85, 4.7e-6)]
MSPM0L_MAX = [(25, 3.7e-6), (85, 8.3e-6)]

MCU_CURVES = {
    "STM32U073": (STOP2_TYP, STOP2_MAX),
    "STM32L07x": (L0_STOP_TYP, L0_STOP_MAX),
    "STM32L07x+BOR": (L0_BOR_STOP_TYP, L0_BOR_STOP_MAX),
    "RL78/G23": (RL78_TYP, RL78_MAX),
    "RA2L1": (RA2L1_TYP, RA2L1_MAX),
    "MSPM0L2228": (MSPM0L_TYP, MSPM0L_MAX),
}


def loginterp(points, t):
    """Log-linear interpolation/extrapolation (leakage ~ exponential in T)."""
    pts = sorted(points)
    if t <= pts[0][0]:
        (t0, y0), (t1, y1) = pts[0], pts[1]
    elif t >= pts[-1][0]:
        (t0, y0), (t1, y1) = pts[-2], pts[-1]
    else:
        for (t0, y0), (t1, y1) in zip(pts[:-1], pts[1:]):
            if t0 <= t <= t1:
                break
    return y0 * math.exp((t - t0) / (t1 - t0) * math.log(y1 / y0))


def leak_scale(t, t_ref=25.0, doubling=10.0):
    """Generic junction-leakage scaling: x2 per `doubling` °C."""
    return 2.0 ** ((t - t_ref) / doubling)


@dataclass
class Item:
    name: str
    current: float        # A (average)
    domain: str = "1v8"   # "1v8" or "bank"
    note: str = ""


@dataclass
class Params:
    # --- MCU wake-up (Stop 2 -> run, flash, MSI 24 MHz: 12 us typ / 16.5 us max)
    t_wake: float = 12e-6
    t_wake_max: float = 16.5e-6
    i_wake: float = 1.5e-3            # current during wake-up (U0 not specified;
                                      # STM32L412 Table 43: ~1.5 mA)
    t_isr_speed: float = 15e-6        # read LPTIM twice, store, re-enter Stop 2
    i_run: float = 1.3e-3             # ~24 MHz range 1 from flash, 1.8 V (Table 32)
    # --- direction sample (1 Hz)
    t_boost: float = 120e-6           # analog-switch booster start (240 us max)
    i_boost: float = 150e-6           # booster current (250 uA max)
    i_sleep_wait: float = 0.15e-3     # CPU in Sleep at 4 MHz while waiting
    t_adc_active: float = 40e-6       # ADC regulator 20 us + 2-3 conversions
    i_adc: float = 0.2e-3             # ADC analog + digital during conversion
    r_pot_min: float = 8e3            # 10 kOhm +/-20 %
    t_exc: float = 60e-6              # excitation on-time per sample
    # --- speed front end (TLV3691, SBOS694A: 75 nA typ, 150 nA max 25 °C,
    #     200 nA max -40..125 °C; built-in hysteresis 17 mV)
    i_comp_typ: float = 75e-9
    i_comp_typ80: float = 100e-9      # assumed typical at 80 °C
    i_comp_max: float = 200e-9
    r_bias_total: float = 44e6        # 2 x 22 MOhm bias divider
    i_lptim_dyn: float = 20e-9        # LPTIM + I/O toggling at up to 1 kHz (estimate)
    # --- leakage on 1.8 V rail at 25 °C (scaled with temperature)
    i_esd_25: float = 1e-9            # low-leakage ESD/TVS on the biased 1.8 V nets
    i_misc_25: float = 10e-9          # PCB, decoupling caps, I/O, pull resistors
    misc_doubling: float = 15.0       # °C per doubling for the misc bucket
    # --- bank side: TPS62840 (SLVSEC6D) Iq 60 nA typ at 25 °C. At 85 °C the 1 µA
    #     efficiency falls from 81 % to 61 % (Fig. 17) => ~0.26 µA input-referred;
    #     max over -40..85 °C: IQ_VIN 360 nA + IQ_VOS 170 nA.
    i_buck_q: float = 60e-9
    i_buck_q_typ80: float = 200e-9
    i_buck_q_max: float = 450e-9
    i_diode_25: float = 0.05e-9       # BAV199/BAS116-class reverse current at ~5 V


def budget(stat="typ", temp=25.0, p: Params = Params(), mcu="STM32U073",
           comparator="TLV3691") -> list[Item]:
    mx = stat == "max"
    k_t = leak_scale(temp)
    items: list[Item] = []
    curve_typ, curve_max = MCU_CURVES[mcu]
    i_stop = loginterp(curve_max if mx else curve_typ, temp)
    items.append(Item("MCU Stop 2 + RTC/LSE + LPTIM + SRAM", i_stop,
                      note=f"{mcu}, 1,8 V (se kilder i hodet av fila)"))
    t_wake = p.t_wake_max if mx else p.t_wake
    q_wake = p.i_wake * t_wake
    q_speed = q_wake + p.i_run * p.t_isr_speed
    items.append(Item(f"Vekking {F_SPEED:g} Hz (les teller, lagre)",
                      q_speed * F_SPEED * (1.3 if mx else 1.0),
                      note=f"≈{q_speed*1e9:.0f} nC per vekking"))
    i_pot = VDD / p.r_pot_min
    t_boost = 2 * p.t_boost if mx else p.t_boost
    i_boost = 250e-6 if mx else p.i_boost
    q_dir = (q_wake + i_boost * t_boost + p.i_sleep_wait * t_boost
             + (p.i_run + p.i_adc) * p.t_adc_active + i_pot * p.t_exc)
    items.append(Item(f"Retningsmåling {F_DIR:g} Hz (booster, ADC, pulset potmeter)",
                      q_dir * F_DIR, note=f"≈{q_dir*1e9:.0f} nC per måling"))
    items.append(Item("VDD-måling med VREFINT (1/min)", q_dir * F_BANKMON))
    if comparator == "intern":
        # STM32U0 COMP ultra-low-power mode: 400 nA typ / 600 nA max (DS14548 Table 79)
        items.append(Item("Komparator intern COMP1 (ULP)", 600e-9 if mx else 400e-9))
    else:
        if mx:
            i_comp = p.i_comp_max
        else:
            i_comp = p.i_comp_typ + (p.i_comp_typ80 - p.i_comp_typ) * max(0.0, (temp - 25) / 55)
        items.append(Item("Komparator TLV3691", i_comp))
    items.append(Item("Bias-deler komparator (2 x 22 MΩ)", VDD / p.r_bias_total))
    items.append(Item("LPTIM-telling/IO-toggling (vindavh.)", p.i_lptim_dyn if mx else 0.2 * p.i_lptim_dyn))
    items.append(Item("ESD-/TVS-lekkasje 1,8 V-nett", p.i_esd_25 * k_t * (3 if mx else 1)))
    items.append(Item("Diverse lekkasje (PCB, avkopling)",
                      p.i_misc_25 * leak_scale(temp, doubling=p.misc_doubling) * (3 if mx else 1)))
    if mx:
        i_q = p.i_buck_q_max
    else:
        i_q = loginterp([(25, p.i_buck_q), (80, p.i_buck_q_typ80)], temp)
    items.append(Item("Buck Iq TPS62840 (fra bank)", i_q, domain="bank"))
    items.append(Item("Blokkeringsdiode, revers (fra bank)", p.i_diode_25 * k_t * (10 if mx else 1),
                      domain="bank"))
    return items


def totals(items: list[Item]):
    i1v8 = sum(it.current for it in items if it.domain == "1v8")
    ibank = sum(it.current for it in items if it.domain == "bank")
    return i1v8, ibank


# ---------------------------------------------------------------------------
# Converter models: bank current as a function of bank voltage
# ---------------------------------------------------------------------------
@dataclass
class Converter:
    name: str
    vin_min: float
    vin_max: float
    kind: str                 # "buck", "ldo", "direct"
    k_sw: float = 0.0         # buck switching/conduction loss fraction at light load
    iq: float = 0.0           # quiescent current drawn from bank (A), on top of budget
    extra: dict = field(default_factory=dict)

    def i_bank(self, v_bank, i_1v8, i_bank_items):
        """Current drawn from the bank at bank voltage v_bank."""
        if self.kind == "buck":
            p_in = VDD * i_1v8 * (1.0 + self.k_sw)
            return p_in / v_bank + self.iq + i_bank_items
        if self.kind == "ldo":
            return i_1v8 + self.iq + i_bank_items
        if self.kind == "direct":
            return i_1v8 + i_bank_items
        raise ValueError(self.kind)


# For "TPS62840 buck" the Iq is already part of the budget (domain "bank").
# The LDO/direct/LTC3388 variants replace it: their iq is added and the budget's
# buck-Iq item is subtracted in capbank.py via `replaces_buck_iq`.
CONVERTERS = {
    # k_sw = 0.14 reproduces SLVSEC6D Fig. 16: 77 % @1 µA and 86.5 % @10 µA (5 V -> 1.8 V)
    "TPS62840 buck": Converter("TPS62840 buck", vin_min=1.95, vin_max=6.0, kind="buck",
                               k_sw=0.14),
    "TPS7A02 LDO": Converter("TPS7A02 LDO", vin_min=1.85, vin_max=6.0, kind="ldo",
                             iq=25e-9, extra={"replaces_buck_iq": True}),
    "Direkte (ingen regulator)": Converter("Direkte", vin_min=1.75, vin_max=3.6, kind="direct",
                                           extra={"replaces_buck_iq": True}),
    "LTC3388 buck (bred Vin)": Converter("LTC3388 buck", vin_min=2.8, vin_max=18.0, kind="buck",
                                         k_sw=0.15, iq=0.72e-6,
                                         extra={"replaces_buck_iq": True}),
}

CORNERS = [("typ", 25.0), ("typ", 50.0), ("typ", 65.0), ("max", 65.0)]


# ---------------------------------------------------------------------------
# Continuous supply (VIN permanently on): input current from VIN.
# Linear regulators => input current = output current + Iq, independent of VIN.
# ---------------------------------------------------------------------------
def print_continuous_vin(vin=(12.0, 24.0, 28.0), temp=25.0, mcu="STM32U073",
                         rs485="MAX3471"):
    i1, ib = totals(budget("typ", temp, mcu=mcu))
    v_bank = 6.2
    i_mcu_bank = VDD * i1 * 1.14 / v_bank + ib          # what the bank needs, via charger
    rows = [
        ("Lader-LDO Iq (TPS7A1601A)", 5e-6),
        ("Vedlikeholdsstrøm til bank (MCU, buck, lekkasje)", i_mcu_bank + 20e-9),
        ("LDO 5 V Iq (ICW1261, 2,3 µA typ / 3 µA maks)", 2.3e-6),
    ]
    # VIN detect (rev 0.4): TLV3691 (U104) on VCOMM. VIN_P (= VIN - 0.3 V) via 2.2M into the + input
    # (470k to GND, no external hysteresis), reference VCOMM x 680k / 2.88M, output high
    # (VIN present) into 1M + 680k to PA0. Everything comes from VIN; nothing from the bank.
    def _vin_det(v):
        # input divider 2.2M / 470k from VIN_P, reference 2.2M / 680k and output 1M / 680k from VCOMM,
        # TLV3691 75 nA. R114 (hysteresis) is DNP.
        ra, rb, vc = 2.2e6, 470e3, 5.0
        vp = v - 0.3
        return vp / (ra + rb) + vc / 2.88e6 + vc / 1.68e6 + 0.075e-6
    vin_det = {v: _vin_det(v) for v in vin}
    if rs485 == "MAX3471":
        rows.append(("RS-485 MAX3471, mottaker på (1,6 µA @3,6 V; ~3 µA @5 V)", 3e-6))
        rows.append(("Nivåskift TXU0304 (RS-485)", 1e-6))
    else:
        rows.append(("RS-485 THVD2410V, kun mottaker (1,8 mA typ @5 V)", 1.8e-3))
    rows.append(("SDI-12: 2 × TXU0101 (typ ≪ maks 1,5 µA)", 1e-6))
    rows.append(("TVS på VIN, lekkasje ved 24 V (anslag)", 0.5e-6))
    print(f"\nKontinuerlig VIN, {temp:.0f} °C, {mcu}, {rs485}: inngangsstrøm (typ)")
    tot = 0.0
    for name, i in rows:
        tot += i
        print(f"  {name:58s} {i*1e6:8.2f} µA")
    name = "VIN-deteksjon: TLV3691 på VCOMM med delere"
    print(f"  {name:58s} " + " / ".join(f"{vin_det[v]*1e6:.1f}" for v in vin)
          + " µA ved " + "/".join(f"{v:.0f}" for v in vin) + " V")
    print(f"  {'SUM':58s} " + ", ".join(f"{v:.0f} V: {(tot + vin_det[v])*1e6:.1f} µA = "
                                      f"{(tot + vin_det[v])*v*1e3:.2f} mW" for v in vin))
    return tot + vin_det[vin[-1]]

# ---------------------------------------------------------------------------
# Alternative architecture: Standby + SRAM2 retention, external pulse counter
# (LPTIM does not run in Standby; wake-up is a reset). DS14548 Table 41.
# ---------------------------------------------------------------------------
STBY_RTC_TYP = [(25, 160e-9), (55, 360e-9), (85, 1400e-9)]
STBY_RTC_MAX = [(30, 400e-9), (55, 900e-9), (85, 3500e-9)]
SRAM2_TYP = [(25, 89e-9), (55, 190e-9), (85, 605e-9)]
SRAM2_MAX = [(30, 225e-9), (55, 470e-9), (85, 1500e-9)]
Q_WAKE_STOP2 = 1.5e-3 * 12e-6 + 1.3e-3 * 15e-6     # ~38 nC
Q_WAKE_STBY = 1.5e-3 * 62e-6 + 1.3e-3 * 40e-6      # ~145 nC (reset + minimal init)
I_EXT_COUNTER = 50e-9                              # external counter logic, typ (assumed)


def print_mcu_mode_comparison(temps=(25, 40, 55, 70, 80)):
    print("\nMCU-relatert strøm ved 4 Hz vekking, 1,8 V (typ / maks):")
    print(f"{'T [°C]':>7s} {'U073 Stop 2 + LPTIM':>22s} {'U073 Standby+SRAM2+ekst.teller':>32s}"
          f" {'L07x Stop + LPTIM (anslag)':>28s}")
    for t in temps:
        s_typ = loginterp(STOP2_TYP, t) + Q_WAKE_STOP2 * F_SPEED
        s_max = loginterp(STOP2_MAX, t) + Q_WAKE_STOP2 * F_SPEED * 1.3
        b_typ = loginterp(STBY_RTC_TYP, t) + loginterp(SRAM2_TYP, t) + Q_WAKE_STBY * F_SPEED + I_EXT_COUNTER
        b_max = (loginterp(STBY_RTC_MAX, t) + loginterp(SRAM2_MAX, t) + Q_WAKE_STBY * F_SPEED * 1.3
                 + 3 * I_EXT_COUNTER)
        l_typ = loginterp(L0_STOP_TYP, t) + Q_WAKE_STOP2 * F_SPEED
        l_max = loginterp(L0_STOP_MAX, t) + Q_WAKE_STOP2 * F_SPEED * 1.3
        print(f"{t:7.0f} {s_typ*1e6:11.2f} / {s_max*1e6:6.2f} µA {b_typ*1e6:20.2f} / {b_max*1e6:5.2f} µA"
              f" {l_typ*1e6:16.2f} / {l_max*1e6:5.2f} µA")


def print_budget(p: Params = Params()):
    tabs = {c: budget(c[0], c[1], p) for c in CORNERS}
    names = [it.name for it in tabs[CORNERS[0]]]
    hdr = f"{'Post':52s}" + "".join(f"{s+' '+str(int(t))+'°C':>12s}" for s, t in CORNERS)
    print(hdr)
    for k, name in enumerate(names):
        row = f"{name:52s}"
        for c in CORNERS:
            row += f"{tabs[c][k].current*1e9:10.0f}nA"
        dom = tabs[CORNERS[0]][k].domain
        print(row + ("  (bank)" if dom == "bank" else "") + "  " + tabs[CORNERS[0]][k].note)
    row1 = f"{'SUM 1,8 V-skinne':52s}"
    row2 = f"{'SUM direkte fra bank':52s}"
    row3 = f"{'Effekt 1,8 V-skinne':52s}"
    for c in CORNERS:
        i1, ib = totals(tabs[c])
        row1 += f"{i1*1e6:10.2f}µA"
        row2 += f"{ib*1e9:10.0f}nA"
        row3 += f"{i1*VDD*1e6:10.2f}µW"
    print(row1)
    print(row2)
    print(row3)


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print_budget()
    print("\nMed intern komparator (COMP1 ULP) i stedet for TLV3691:")
    for stat, t in CORNERS:
        i1, _ = totals(budget(stat, t, comparator="intern"))
        i0, _ = totals(budget(stat, t))
        print(f"  {stat} {t:.0f} °C: {i1*1e6:.2f} µA (mot {i0*1e6:.2f} µA med TLV3691)")
    print_mcu_mode_comparison(temps=(25, 40, 50, 65))
    print_continuous_vin(temp=25.0)
    print_continuous_vin(temp=65.0)
    print_continuous_vin(temp=25.0, rs485="THVD2410V")
