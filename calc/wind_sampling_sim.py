"""
Monte-Carlo comparison of wind-speed acquisition methods for the RM Young 05103
(propeller, 3 pulses/rev, 0.098 m/s per Hz, distance constant 2.7 m).

Question answered: how well does each acquisition method reproduce the WMO
quantities (10-min mean and the 3-s gust = max of a 3-s running mean evaluated
every 0.25 s)?

Methods compared (all see the same simulated propeller signal):
  A  "count4"  : free-running pulse counter, snapshot every 0.25 s (4 Hz).
                 3-s mean = (N(t) - N(t-3 s)) / 3 s.  No dead time.
  B  "count1"  : same counter, snapshot every 1 s; gust from 3-s running mean
                 evaluated only every 1 s.
  C  "period4" : spot period measurement (last full cycle before the sample
                 instant) every 0.25 s, 12-sample mean for the 3-s value.
  D  "period1" : spot period measurement every 1 s, 3-sample mean.

Reference ("true WMO"): exact (non-quantised) 3-s running mean of the
propeller speed, evaluated every 0.25 s.  "true_fine" evaluates it every
1/32 s, i.e. the practically continuous maximum.

Turbulence: Eurocode EN 1991-1-4 (Kaimal-type) longitudinal spectrum,
z = 10 m, z0 = 0.05 m, synthesised by random-phase FFT.

Usage:  python wind_sampling_sim.py            (writes ../docs/img/*.png)
"""
from __future__ import annotations

import math
import os

import numpy as np

K_MS_PER_HZ = 0.098        # 05103: m/s per Hz (3 cycles/rev, 0.294 m pitch)
DIST_CONST = 2.7           # m, 05103 propeller distance constant
FS = 32.0                  # Hz, simulation grid
DT = 1.0 / FS
T_AVG = 600.0              # s, 10-min averaging period
T_WARM = 120.0             # s, warm-up (propeller state, counter phase)


def eurocode_spectrum(n, u_mean, sigma, L=63.0):
    """One-sided PSD of u' [ (m/s)^2 / Hz ] (EN 1991-1-4 Annex B form)."""
    fl = n * L / u_mean
    sl = 6.8 * fl / (1.0 + 10.2 * fl) ** (5.0 / 3.0)   # n*S/sigma^2
    return sigma ** 2 * sl / n


def synth_wind(u_mean, ti, n_pts, rng):
    """Longitudinal wind speed time series [m/s] on the FS grid."""
    freqs = np.fft.rfftfreq(n_pts, DT)
    df = freqs[1]
    s = np.zeros_like(freqs)
    s[1:] = eurocode_spectrum(freqs[1:], u_mean, ti * u_mean)
    amp = np.sqrt(2.0 * s * df)
    phases = rng.uniform(0, 2 * math.pi, size=freqs.size)
    coef = (n_pts / 2.0) * amp * np.exp(1j * phases)
    coef[0] = 0.0
    u = np.fft.irfft(coef, n=n_pts)
    u *= (ti * u_mean) / max(u.std(), 1e-12)          # exact target sigma
    return np.clip(u_mean + u, 0.0, None)


def propeller(u):
    """First-order response with speed-dependent time constant tau = L/U."""
    up = np.empty_like(u)
    y = u[0]
    for i, x in enumerate(u):
        tau = DIST_CONST / max(y, 0.3)
        y += (x - y) * min(DT / tau, 1.0)
        up[i] = y
    return up


def running_mean_from_phase(phase, idx, win_pts):
    """Exact 3-s mean speed from continuous phase (cycles) at grid indices idx."""
    return (phase[idx] - phase[idx - win_pts]) / (win_pts * DT) * K_MS_PER_HZ


def pulse_levels(phase_max, asym):
    """Mechanical phase (in nominal cycles) at which each output pulse occurs.

    asym = (a0, a1, a2) models unequal cycle lengths within one propeller
    revolution (6-pole magnet / coil geometry); sum(asym) must be 0, so every
    third pulse is exactly one revolution later.
    """
    a0, a1, _ = asym
    within = np.array([0.0, 1.0 + a0, 2.0 + a0 + a1])
    n = int(phase_max) + 4
    k = np.arange(n)
    return 3.0 * (k // 3) + within[k % 3]


def one_run(u_mean, ti, rng, asym=(0.0, 0.0, 0.0), t_quant=None):
    """t_quant: timestamp resolution of the period meter (e.g. 1/32768 s)."""
    n_pts = int(2 ** math.ceil(math.log2((T_AVG + T_WARM) * FS)))
    u = synth_wind(u_mean, ti, n_pts, rng)
    up = propeller(u)
    t = np.arange(n_pts) * DT
    f = up / K_MS_PER_HZ                                # nominal pulse rate [Hz]
    phase = np.concatenate(([0.0], np.cumsum(f[:-1] * DT))) + rng.uniform(0, 3)

    i0 = int(T_WARM * FS)
    i1 = i0 + int(T_AVG * FS)
    win = int(3.0 * FS)                                 # 3 s in grid points
    step4 = int(0.25 * FS)
    step1 = int(1.0 * FS)

    idx_fine = np.arange(i0 + win, i1 + 1)
    idx4 = np.arange(i0 + win, i1 + 1, step4)
    idx1 = np.arange(i0 + win, i1 + 1, step1)

    res = {}
    res["mean_true"] = (phase[i1] - phase[i0]) / T_AVG * K_MS_PER_HZ
    res["gust_true_fine"] = running_mean_from_phase(phase, idx_fine, win).max()
    res["gust_true4"] = running_mean_from_phase(phase, idx4, win).max()

    levels = pulse_levels(phase[-1], asym)
    counts = np.searchsorted(levels, phase, side="right").astype(float)  # counter
    res["mean_count"] = (counts[i1] - counts[i0]) / T_AVG * K_MS_PER_HZ
    res["gust_count4"] = ((counts[idx4] - counts[idx4 - win]) / 3.0 * K_MS_PER_HZ).max()
    res["gust_count1"] = ((counts[idx1] - counts[idx1 - win]) / 3.0 * K_MS_PER_HZ).max()

    # spot period measurement: duration of last complete cycle before sample time
    levels = levels[(levels >= phase[0]) & (levels <= phase[-1])]
    tc = np.interp(levels, phase, t)
    if t_quant:
        tc = np.floor(tc / t_quant) * t_quant           # timer-tick timestamps

    def spot_speed(idx):
        ts = t[idx]
        k = np.searchsorted(tc, ts, side="right") - 1   # last crossing <= ts
        ok = k >= 1
        per = np.where(ok, tc[np.clip(k, 1, None)] - tc[np.clip(k - 1, 0, None)], np.inf)
        age = ts - tc[np.clip(k, 0, None)]
        spd = np.where(ok & (per < 2.0) & (age < 2.0), K_MS_PER_HZ / per, 0.0)
        return spd

    sp4 = spot_speed(np.arange(i0, i1 + 1, step4))
    sp1 = spot_speed(np.arange(i0, i1 + 1, step1))
    res["mean_period4"] = sp4.mean()
    k12 = np.convolve(sp4, np.ones(12) / 12, mode="valid")
    k3 = np.convolve(sp1, np.ones(3) / 3, mode="valid")
    res["gust_period4"] = k12.max()
    res["gust_period1"] = k3.max()
    return res


def main(n_runs=150, seed=1, asym=(0.0, 0.0, 0.0), t_quant=None, title=""):
    rng = np.random.default_rng(seed)
    cases = [(2.0, 0.25), (5.0, 0.20), (10.0, 0.18), (20.0, 0.15)]
    rows = []
    for u_mean, ti in cases:
        acc = {}
        for _ in range(n_runs):
            r = one_run(u_mean, ti, rng, asym=asym, t_quant=t_quant)
            for k, v in r.items():
                acc.setdefault(k, []).append(v)
        a = {k: np.array(v) for k, v in acc.items()}
        ref = a["gust_true4"]

        def stats(key, ref_arr=ref):
            e = a[key] - ref_arr
            return e.mean(), math.sqrt((e ** 2).mean())

        row = {
            "U": u_mean, "TI": ti,
            "gust_ref": ref.mean(),
            "gust_factor": (ref / a["mean_true"]).mean(),
            "fine_vs_4Hz": stats("gust_true_fine"),
            "count4": stats("gust_count4"),
            "count1": stats("gust_count1"),
            "period4": stats("gust_period4"),
            "period1": stats("gust_period1"),
            "mean_count": stats("mean_count", a["mean_true"]),
            "mean_period4": stats("mean_period4", a["mean_true"]),
        }
        rows.append(row)

    hdr = ("U[m/s] TI   gust(ref) G-fakt | fin-4Hz   | telling4Hz | telling1Hz "
           "| periode4Hz | periode1Hz | snitt telling | snitt periode4Hz")
    print(f"\n=== {title}")
    print("Feil i 3-s kast (bias / RMS) relativt til eksakt WMO-kast (4 Hz), m/s")
    print(hdr)
    for r in rows:
        def f(p):
            return f"{p[0]:+.3f}/{p[1]:.3f}"
        print(f"{r['U']:5.1f} {r['TI']:.2f} {r['gust_ref']:8.2f} {r['gust_factor']:6.2f} | "
              f"{f(r['fine_vs_4Hz'])} | {f(r['count4'])} | {f(r['count1'])} | "
              f"{f(r['period4'])} | {f(r['period1'])} | {f(r['mean_count'])} | "
              f"{f(r['mean_period4'])}")
    return rows


def plot_example(path, seed=7):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rng = np.random.default_rng(seed)
    u_mean, ti = 8.0, 0.2
    n_pts = int(2 ** math.ceil(math.log2((T_AVG + T_WARM) * FS)))
    u = synth_wind(u_mean, ti, n_pts, rng)
    up = propeller(u)
    t = np.arange(n_pts) * DT
    phase = np.concatenate(([0.0], np.cumsum(up[:-1] / K_MS_PER_HZ * DT)))
    counts = np.floor(phase)
    i0 = int(T_WARM * FS)
    seg = slice(i0, i0 + int(60 * FS))
    win = int(3 * FS)
    idx4 = np.arange(i0 + win, i0 + int(60 * FS), int(0.25 * FS))
    idx1 = np.arange(i0 + win, i0 + int(60 * FS), int(1.0 * FS))
    c4 = (counts[idx4] - counts[idx4 - win]) / 3 * K_MS_PER_HZ
    c1 = (counts[idx1] - counts[idx1 - win]) / 3 * K_MS_PER_HZ
    raw4 = (counts[idx4] - counts[idx4 - 8]) / 0.25 * K_MS_PER_HZ

    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.plot(t[seg] - t[i0], u[seg], color="#c0c0c0", lw=0.8, label="Vind (simulert, 32 Hz)")
    ax.plot(t[seg] - t[i0], up[seg], color="#4a6fa5", lw=1.2, label="Propellhastighet (L = 2,7 m)")
    ax.step(t[idx4] - t[i0], raw4, where="post", color="#e0a040", lw=0.7,
            label="Telling per 0,25 s (±0,39 m/s kvantisering)")
    ax.plot(t[idx4] - t[i0], c4, color="#2a8a4a", lw=1.6, label="3-s glidende snitt, 4 Hz (telling)")
    ax.plot(t[idx1] - t[i0], c1, "o", ms=3.5, color="#b03030", label="3-s glidende snitt, 1 Hz")
    ax.set_xlabel("Tid [s]")
    ax.set_ylabel("Vindhastighet [m/s]")
    ax.set_title("05103: kontinuerlig pulstelling, 8 m/s, turbulensintensitet 20 %")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="lower right", ncol=2)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    here = os.path.dirname(os.path.abspath(__file__))
    img = os.path.join(here, "..", "docs", "img")
    os.makedirs(img, exist_ok=True)
    main(title="Idealisert: symmetriske pulser, eksakte tidsstempler")
    main(asym=(0.02, -0.02, 0.0), t_quant=1 / 32768,
         title="Realistisk: ±2 % ulik periodelengde innen en omdreining (antatt), "
               "tidsstempel med 32 768 Hz LSE")
    plot_example(os.path.join(img, "pulstelling_eksempel.png"))
    print("Figur skrevet til docs/img/pulstelling_eksempel.png")
