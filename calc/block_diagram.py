"""Draws the system block diagram used in docs/forstudie.md (docs/img/blokkskjema.png)."""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

C_VIN = "#f6d7b0"     # only powered while the logger polls
C_BANK = "#cfe0f5"    # energy storage
C_AON = "#cdebd3"     # always-on 1.8 V domain
C_EXT = "#e6e6e6"     # external / sensor
EDGE = "#333333"


def box(ax, x, y, w, h, text, color, fs=8.5, bold=False):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                       fc=color, ec=EDGE, lw=1.0)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", wrap=True)
    return (x, y, w, h)


def arrow(ax, p0, p1, text="", color=EDGE, both=False, fs=7.5, off=(0, 0.12), ls="-"):
    a = FancyArrowPatch(p0, p1, arrowstyle="<|-|>" if both else "-|>", mutation_scale=10,
                        color=color, lw=1.1, linestyle=ls)
    ax.add_patch(a)
    if text:
        ax.text((p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1], text,
                ha="center", va="bottom", fontsize=fs, color=color)


def main(path):
    fig, ax = plt.subplots(figsize=(14, 7.6))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 7.6)
    ax.axis("off")

    # external terminals
    box(ax, 0.1, 5.9, 1.5, 0.55, "VIN 9–16 V\n(kun ved avspørring)", C_EXT, fs=7.5)
    box(ax, 0.1, 5.15, 1.5, 0.45, "GND", C_EXT, fs=7.5)
    box(ax, 0.1, 3.9, 1.5, 0.55, "RS-485 A / B\n(Modbus RTU)", C_EXT, fs=7.5)
    box(ax, 0.1, 2.9, 1.5, 0.55, "SDI-12 DATA", C_EXT, fs=7.5)
    box(ax, 0.1, 1.75, 1.5, 0.55, "EARTH / skjerm\n(+ potmeter-drain)", C_EXT, fs=7.5)
    ax.text(0.85, 6.75, "Rekkeklemme\n(ekstern kabel)", ha="center", fontsize=8.5, fontweight="bold")

    # input protection and supplies (VIN domain)
    box(ax, 2.1, 5.6, 1.9, 0.95, "Inngangsvern\nPTC + polaritet\n+ TVS (18–20 V)", C_VIN)
    box(ax, 4.5, 6.15, 2.1, 0.7, "LDO 5,0 V\n(V_COMM, kommunikasjon)", C_VIN)
    box(ax, 4.5, 5.0, 2.1, 0.85, "Lader: LDO ≈6,0 V\n+ R_lim 68–100 Ω\n+ lavlekkasjediode", C_VIN)
    arrow(ax, (1.6, 6.15), (2.1, 6.1))
    arrow(ax, (4.0, 6.2), (4.5, 6.45))
    arrow(ax, (4.0, 5.9), (4.5, 5.45))

    # bank + buck
    box(ax, 7.1, 4.95, 1.9, 0.95, "MLCC-bank\nV_BANK ≈ 2–5,5 V\n(N × 16 V X5R 1210)", C_BANK, bold=True)
    box(ax, 9.5, 4.95, 1.8, 0.95, "Nanopower buck\nTPS62840\nIq 60 nA → 1,8 V", C_BANK)
    arrow(ax, (6.6, 5.42), (7.1, 5.42))
    arrow(ax, (9.0, 5.42), (9.5, 5.42))
    box(ax, 7.1, 6.15, 1.9, 0.7, "Bryterstyrt spenningsdeler\n(måling av V_BANK)", C_AON, fs=7.5)
    arrow(ax, (8.05, 5.9), (8.05, 6.15))

    # comm domain
    box(ax, 2.1, 3.7, 1.9, 0.95, "RS-485 THVD2410V\n(±70 V feiltålende,\nVIO 1,8 V)", C_VIN)
    box(ax, 2.1, 2.7, 1.9, 0.85, "SDI-12 (v1.4 vedl. A)\n510 Ω + zener + 510 Ω", C_VIN)
    box(ax, 4.5, 2.9, 2.1, 1.6, "Nivåskift SDI-12\n2 × TXU0101 (Ioff)\n+ GPIO-styrt 1V8_COMM\n(VIO/VCCA)", C_VIN)
    arrow(ax, (1.6, 4.17), (2.1, 4.17), both=True)
    arrow(ax, (1.6, 3.17), (2.1, 3.12), both=True)
    arrow(ax, (4.0, 4.17), (4.5, 4.0), both=True)
    arrow(ax, (4.0, 3.12), (4.5, 3.3), both=True)
    # V_COMM: from the 5 V LDO, down the gap between LDO column and bank, into the translator
    ax.plot([6.6, 6.85, 6.85], [6.5, 6.5, 4.75], color=EDGE, lw=1.1)
    arrow(ax, (6.85, 4.75), (6.45, 4.5))
    ax.text(6.9, 6.0, "V_COMM\n5 V", fontsize=7, va="center")

    # MCU
    box(ax, 7.1, 1.6, 3.2, 2.95,
        "STM32U0 (U073/U083)\nVDD 1,8 V, Stop 2 det meste av tiden\n\n"
        "• LPTIM: frittløpende pulsteller\n• RTC/LSE 32,768 kHz: 4 Hz vekking\n"
        "• ADC 12 bit: ratiometrisk potmeter\n• USART: RS-485 (HW DE)\n"
        "• USART/LPUART: SDI-12 (invertert)\n• 40 kB SRAM: ringbuffer ≥ 12 min", C_AON, fs=8)
    arrow(ax, (6.6, 3.7), (7.1, 3.7), both=True)
    ax.text(6.85, 3.45, "UART ×2", ha="center", fontsize=7)
    arrow(ax, (10.4, 4.95), (9.6, 4.55), text="1,8 V", off=(0.35, -0.05))
    arrow(ax, (8.05, 4.95), (8.05, 4.55), ls="--")
    ax.text(8.15, 4.68, "ADC", fontsize=7)
    arrow(ax, (6.85, 4.75), (7.3, 4.55), ls="--")
    ax.text(7.0, 4.25, "VIN-deteksjon\n(EXTI)", fontsize=6.5, ha="left")

    # sensor front-ends (always-on)
    box(ax, 11.0, 2.75, 1.45, 1.6, "Hastighet:\nbias + diff.-\nklemming + RC\n→ nanopower-\nkomparator\n(hysterese)",
        C_AON, fs=7.5)
    box(ax, 11.0, 0.6, 1.45, 1.75, "Retning:\npulset\neksitasjon,\nforlading,\n2 ADC-kanaler\n(ratiometrisk)",
        C_AON, fs=7.5)
    arrow(ax, (11.0, 3.55), (10.3, 3.4), text="pulser", off=(0, 0.05))
    arrow(ax, (10.3, 1.9), (11.0, 1.6), both=True)
    ax.text(10.65, 2.05, "EXC/ADC", ha="center", fontsize=7)

    # sensor
    box(ax, 12.85, 2.75, 1.05, 1.6, "Spole\n2 kΩ\n(RED,\nWS-BLK)", C_EXT, fs=7.5)
    box(ax, 12.85, 0.6, 1.05, 1.75, "Potmeter\n10 kΩ\n(WHT, GRN,\nWD-BLK)", C_EXT, fs=7.5)
    arrow(ax, (12.85, 3.55), (12.45, 3.55))
    arrow(ax, (12.85, 1.47), (12.45, 1.47), both=True)
    ax.text(13.37, 4.6, "05103\n(interne\nledninger)", ha="center", fontsize=8.5, fontweight="bold")

    # earth
    box(ax, 2.1, 1.5, 1.9, 0.85, "Jord-/surge-sti\nGDT / RC / 0 Ω\n(velges ved EMC-test)", C_EXT, fs=7.5)
    arrow(ax, (1.6, 2.02), (2.1, 1.92))

    # legend
    lx, ly = 0.15, 0.25
    for x, (c, t) in zip([0.15, 4.35, 7.4, 10.3],
                         [(C_VIN, "Spenningssatt kun når loggeren spør (VIN / V_COMM)"),
                          (C_BANK, "Energilager (MLCC-bank) og omformer"),
                          (C_AON, "Alltid på (1,8 V), Stop 2 / µA-nivå"),
                          (C_EXT, "Eksternt / sensor")]):
        ax.add_patch(FancyBboxPatch((x, ly), 0.35, 0.3, boxstyle="round,pad=0.01",
                                    fc=c, ec=EDGE))
        ax.text(x + 0.45, ly + 0.15, t, va="center", fontsize=7.5)

    ax.set_title("Blokkskjema – grensesnittkort for RM Young 05103 (forslag)", fontsize=12)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "..", "docs", "img", "blokkskjema.png")
    main(out)
    print("skrev", out)
