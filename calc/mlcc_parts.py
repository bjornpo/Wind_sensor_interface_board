"""
Candidate MLCCs for the energy bank: DC-bias curves, price, footprint area and
a leakage model.

cv     : (V, C/C_nom) at 25 °C. Murata curves read from the SVG chart on the
         product page (pim.murata.com, 0.5 Vrms, 201 points; values here are
         the 1-V grid). Samsung from product.samsungsem.com chart data.
         Retrieved 2026-12-01. Vendors differ by up to 2x for the "same"
         part, so re-run with the exact MPN that goes on the BOM.
price  : USD per piece at ~1k. INDICATIVE ONLY (not quoted from a
         distributor) - replace with real quotes; all cost results scale with it.
area   : PCB area per part incl. pads and assembly spacing [mm^2].

Leakage model (per capacitor):
    I(V, T) = C_nom * V_r / tau(T) * (V / V_r) ** 3
    tau(T)  = tau25 / 10 ** ((T - 25) / DT_DECADE)
tau25 is the insulation resistance x capacitance product (IR*C) at rated
voltage and 25 °C. Datasheet minimum is only 50 ohm*F (Murata GRM, Samsung
50 MOhm*uF, 1 min at rated voltage) or ~100-500 ohm*F (TDK).

Calibration of level "lav": KYOCERA AVX, "Energy Storage Capacitor Technology
Comparison and Selection", Table 6: 10 x 100 µF 6.3 V X5R 1206 charged to
5.07 V dropped to 4.84 V after 0.5 h at 25 °C (=> ~3-4 nA per part including
dielectric absorption) and to 2.90 V after 72 h. That corresponds to
IR*C ~ 90 000 s in this model. The temperature dependence (DT_DECADE) is
still an ASSUMPTION => measure at 65 °C (docs/forstudie.md, chapter 13).
"""
from __future__ import annotations

import numpy as np

DT_DECADE = 40.0      # °C per decade of leakage increase (assumed, typical BaTiO3)
M_VOLT = 2.0          # extra voltage exponent: I ~ V^3 (field-enhanced conduction)

# IR*C [s] at rated voltage and 25 °C
LEAK_LEVELS = {
    "lav": 100_000.0,      # matches the KYOCERA AVX 25 °C measurement
    "middels": 10_000.0,   # 10x worse (pessimistic)
    "hoy": 1_000.0,        # 100x worse (paranoid)
}

PLACEMENT_COST = 0.01   # USD per placed part (assembly), used in cost/energy plots


def leak_current(part, v, level, temp=25.0):
    v = np.asarray(v, dtype=float)
    if level == "none":
        return np.zeros_like(v)
    tau = LEAK_LEVELS[level] / 10 ** ((temp - 25.0) / DT_DECADE)
    vr = part["v_rated"]
    return part["c_nom"] * vr / tau * (np.clip(v, 0, None) / vr) ** (1.0 + M_VOLT)


def _cv(c_nom_uf, pts):
    """pts: list of (V, C_eff in µF) -> list of (V, ratio)."""
    return [(v, c / c_nom_uf) for v, c in pts]


PARTS = [
    dict(name="100µF 6,3V X5R 1206", c_nom=100e-6, v_rated=6.3, case="1206",
         mpn="Murata GRM31CR60J107MEA8 (alt. Samsung CL31A107MQHNNNE, ≈10 % lavere)",
         cv=_cv(100, [(0, 100), (1, 93.8), (2, 75.9), (3, 57.7), (4, 43.5), (5, 33.5),
                      (6, 26.6), (6.3, 24.9)]),
         price=0.20, area=12.3, source="Murata produktside"),
    dict(name="220µF 6,3V X5R 1210", c_nom=220e-6, v_rated=6.3, case="1210",
         mpn="Murata GRM32ER60J227ME05 (alt. Samsung CL32A227MQVNNNE)",
         cv=_cv(220, [(0, 220), (1, 201.7), (2, 154.7), (3, 112.6), (4, 84.0), (5, 66.0),
                      (6, 53.7), (6.3, 50.4)]),
         price=1.00, area=16.3, source="Murata produktside"),
    dict(name="100µF 10V X5R 1210", c_nom=100e-6, v_rated=10.0, case="1210",
         mpn="Murata GRM32ER61A107ME20 (alt. Samsung CL32A107MPVNNNE, TDK C3225X5R1A107M250AC)",
         cv=_cv(100, [(0, 100), (1, 94.9), (2, 81.7), (3, 67.8), (4, 55.8), (5, 45.9),
                      (6, 38.1), (8, 27.0), (10, 20.0)]),
         price=0.40, area=16.3, source="Murata produktside"),
    dict(name="47µF 10V X5R 1206", c_nom=47e-6, v_rated=10.0, case="1206",
         mpn="Murata GRM31CR61A476ME15 (alt. Samsung CL31A476MPHNNNE)",
         cv=_cv(47, [(0, 47), (1, 43.7), (2, 35.9), (3, 28.3), (4, 22.3), (5, 17.8),
                     (6, 14.4), (8, 9.9), (10, 7.2)]),
         price=0.14, area=12.3, source="Murata produktside"),
    dict(name="47µF 16V X5R 1210", c_nom=47e-6, v_rated=16.0, case="1210",
         mpn="Samsung CL32A476MOJNNNE (Murata GRM32ER61C476ME15 er NRND)",
         cv=_cv(47, [(0, 47), (1, 47.3), (2, 43.4), (3, 37.8), (4, 32.4), (5, 27.6),
                     (6, 23.7), (8, 17.9), (10, 14.0), (12, 11.5), (15, 8.6), (16, 7.9)]),
         price=0.18, area=16.3, source="Samsung produktside"),
    dict(name="47µF 16V X5R 1206", c_nom=47e-6, v_rated=16.0, case="1206",
         mpn="Murata GRM31CR61C476ME44",
         cv=_cv(47, [(0, 47), (1, 46.8), (2, 42.3), (3, 36.0), (4, 29.9), (5, 24.7),
                     (6, 20.5), (8, 14.9), (10, 11.6), (12, 9.7), (15, 8.0), (16, 7.5)]),
         price=0.25, area=12.3, source="Murata produktside"),
    dict(name="22µF 25V X7R 1210", c_nom=22e-6, v_rated=25.0, case="1210",
         mpn="Murata GRM32ER71E226KE15 (alt. Samsung CL32B226KAJNNNE)",
         cv=_cv(22, [(0, 22), (1, 22.7), (2, 22.3), (3, 21.2), (4, 19.5), (5, 17.6),
                     (6, 15.7), (8, 12.5), (10, 10.1), (12, 8.5), (15, 6.9), (20, 5.4),
                     (25, 4.0)]),
         price=0.25, area=16.3, source="Murata produktside"),
    dict(name="22µF 10V X5R 0805", c_nom=22e-6, v_rated=10.0, case="0805",
         mpn="Murata GRM21BR61A226ME44 (Samsung CL21A226MPQNNNE gir ≈35 % mindre ved 5 V!)",
         cv=_cv(22, [(0, 22), (1, 21.5), (2, 18.8), (3, 15.6), (4, 12.6), (5, 10.2),
                     (6, 8.4), (8, 6.1), (10, 4.8)]),
         price=0.05, area=7.7, source="Murata produktside"),
    dict(name="10µF 10V X5R 0603", c_nom=10e-6, v_rated=10.0, case="0603",
         mpn="Murata GRM188R61A106ME69",
         cv=_cv(10, [(0, 10), (1, 8.95), (2, 6.91), (3, 5.16), (4, 3.90), (5, 3.01),
                     (6, 2.37), (8, 1.57), (10, 1.12)]),
         price=0.02, area=4.7, source="Murata produktside"),
    dict(name="47µF 6,3V X7R 1210 soft", c_nom=47e-6, v_rated=6.3, case="1210",
         mpn="Murata GCJ32ER70J476KE01 (soft termination, bil-kvalitet)",
         cv=_cv(47, [(0, 47), (1, 49.3), (2, 44.7), (3, 38.1), (4, 31.6), (5, 26.3),
                     (6, 22.2), (6.3, 21.2)]),
         price=0.45, area=16.3, source="Murata produktside"),
]
