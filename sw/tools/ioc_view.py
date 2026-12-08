"""Visualises the CubeMX set-up of the board MCU from the .ioc file.

Reads sw/WindBoard/WindBoard.ioc (the single hardware definition) and writes:

- docs/img/mcu_pinout.png   LQFP48 pinout, coloured by function
- docs/img/mcu_klokker.png  clock tree: sources, frequencies and users
- docs/mcu_oppsett.md       tables for pins, clocks, peripherals, DMA and interrupts,
                            plus what the firmware changes at run time

Pin positions come from the CubeMX database (db/mcu/<Mcu.Name>.xml).

Usage (from the repo root):
    python sw/tools/ioc_view.py [--ioc PATH] [--db PATH] [--out-dir docs]
"""
import argparse
import os
import re
import xml.etree.ElementTree as ET

try:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
except ImportError:  # the tables in the report are still written
    plt = None

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULT_IOC = os.path.join(REPO, "sw", "WindBoard", "WindBoard.ioc")
DEFAULT_DB_DIR = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "STM32CubeMX",
                              "db", "mcu")

EDGE = "#333333"

# Function classes: (key, Norwegian legend text, colour)
CLASSES = {
    "adc": ("Analog inngang (ADC)", "#cdebd3"),
    "comm": ("UART: AF med VIN, analog uten", "#cfe0f5"),
    "out": ("Utgang", "#f6d7b0"),
    "exti": ("Inngang med avbrudd (EXTI)", "#f3c4c4"),
    "timer": ("Tellerinngang (LPTIM1)", "#e2d1f0"),
    "debug": ("SWD", "#fff2a8"),
    "osc": ("Krystall (LSE)", "#d9d9d9"),
    "power": ("Forsyning, reset, BOOT0", "#ffffff"),
    "free": ("Ubrukt: analog", "#f2f2f2"),
}

# What the firmware changes after the CubeMX init (see sw/app). Shown in the report.
RUNTIME = [
    ("PA2, PA3, PB1, PB10, PB11", "AF med VIN. Analog uten VIN", "power_comm_enable/disable (power.c)"),
    ("PB2 VIO_EN", "Høy med VIN, lav uten", "power.c"),
    ("PB0 SDI12_OE", "Lav, høy bare mens kortet sender på SDI-12", "trinn 5"),
    ("PA4 WD_SIG", "Kort utgang høy (forlading) før hver retningsmåling", "trinn 3"),
    ("HSI16", "På med VIN (UART-klokke), av uten", "power.c"),
    ("LSE", "Starter på high drive, settes til medium-low etter start", "power_init (power.c)"),
    ("PWR", "ULP og FWU på. Regulator i lavstrøm i Stop. Vekking på MSI", "power_init (power.c)"),
    ("Flash", "Av i Sleep (SLEEP_PD)", "power_init (power.c)"),
    ("CPU", "Stop uten VIN, Sleep med VIN (variant A)", "power_wait (power.c)"),
    # CubeMX LL templates that do not apply the .ioc setting (fixed in USER CODE)
    ("RTC vekketimer", "Teller 4095, avbrudd og EXTI-linje 20 settes i USER CODE", "rtc.c"),
    ("ADC", "Interne kanaler og ADC-regulator av til måling", "adc.c, trinn 3"),
    ("LPTIM1", "ARR = 0xFFFF og start av telleren", "trinn 2"),
    ("LPUART1", "Slås på i power_comm_enable (malen gjør det ikke)", "power.c"),
]

# Clock rows shown in the report: (RCC key, Norwegian name)
CLOCK_ROWS = [
    ("SYSCLKFreq_VALUE", "SYSCLK (MSI)"),
    ("AHBFreq_Value", "AHB (CPU, DMA)"),
    ("APB1Freq_Value", "APB1 (TIM6, LPUART1-register, USART2-register)"),
    ("APB2Freq_Value", "APB2 (ADC)"),
    ("MSI_VALUE", "MSI"),
    ("HSI16_VALUE", "HSI16"),
    ("LSI_VALUE", "LSI"),
    ("RTCFreq_Value", "RTC"),
    ("LPTIMFreq_Value", "LPTIM1"),
    ("USART2Freq_Value", "USART2 kjerneklokke"),
    ("LPUARTFreq_Value", "LPUART1 kjerneklokke"),
    ("WatchDogFreq_Value", "IWDG"),
]


def natural(name):
    """PA2 before PA13."""
    m = re.match(r"P([A-Z])(\d+)", name)
    return (m.group(1), int(m.group(2))) if m else (name, 0)


def parse_ioc(path):
    """Returns the .ioc as a dict. CubeMX escapes ':' and '#' in values."""
    cfg = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            cfg[key] = val.replace("\\:", ":").replace("\\#", "#")
    return cfg


def load_pins(db_xml):
    """Returns [(position, name, type)] from the CubeMX MCU database."""
    root = ET.parse(db_xml).getroot()
    ns = {"m": root.tag.split("}")[0].strip("{")} if root.tag.startswith("{") else {}
    pins = []
    for p in root.iter(("{%s}Pin" % ns["m"]) if ns else "Pin"):
        pos = p.get("Position")
        if pos and pos.isdigit():
            pins.append((int(pos), p.get("Name"), p.get("Type")))
    return sorted(pins)


def pin_class(signal, ptype):
    if ptype in ("Power", "Reset", "Boot"):
        return "power"
    if not signal:
        return "free"
    s = signal.upper()
    if s.startswith("ADC_IN") or s.startswith("ADCX_IN"):
        return "adc"
    if s.startswith(("USART", "LPUART")):
        return "comm"
    if s == "GPIO_OUTPUT":
        return "out"
    if s.startswith(("GPXTI", "GPIO_EXTI")):
        return "exti"
    if s.startswith("LPTIM"):
        return "timer"
    if s.startswith("SYS_SW"):
        return "debug"
    if s.startswith("RCC_OSC32"):
        return "osc"
    return "free"


def pin_rows(cfg, pins):
    rows = []
    for pos, name, ptype in pins:
        signal = cfg.get(name + ".Signal", "")
        label = cfg.get(name + ".GPIO_Label", "")
        rows.append({
            "pos": pos,
            "name": name,
            "short": name.split("-")[0].split(" ")[0],
            "type": ptype,
            "signal": signal,
            "label": label,
            "cls": pin_class(signal, ptype),
            "pull": cfg.get(name + ".GPIO_PuPd", ""),
            "state": cfg.get(name + ".PinState", ""),
            "exti": cfg.get(name + ".GPIO_ModeDefaultEXTI", ""),
        })
    return rows


# ---------------------------------------------------------------- pinout figure

def draw_pinout(cfg, rows, path):
    n = len(rows)
    side = n // 4
    fig, ax = plt.subplots(figsize=(13, 13))
    ax.set_xlim(-9, 9)
    ax.set_ylim(-9, 9)
    ax.set_aspect("equal")
    ax.axis("off")

    body = 6.0
    ax.add_patch(Rectangle((-body / 2, -body / 2), body, body, fc="#3a3a3a", ec=EDGE))
    ax.add_patch(plt.Circle((-body / 2 + 0.4, body / 2 - 0.4), 0.15, color="#bbbbbb"))
    ax.text(0, 0.3, cfg.get("Mcu.UserName", "MCU"), ha="center", va="center", color="white",
            fontsize=14, fontweight="bold")
    ax.text(0, -0.3, cfg.get("Mcu.Package", ""), ha="center", va="center", color="white",
            fontsize=11)

    pitch = body / side
    for r in rows:
        i = (r["pos"] - 1) % side
        s = (r["pos"] - 1) // side
        off = -body / 2 + pitch * (i + 0.5)
        color = CLASSES[r["cls"]][1]
        text = r["short"]
        extra = r["label"] or (r["signal"] if r["cls"] not in ("power", "free") else "")
        if extra and extra != r["short"]:
            text = f"{r['short']}  {extra}"
        lead = 0.55
        # LQFP: pin 1 top of the left side, counter-clockwise.
        if s == 0:      # left, top to bottom
            x, y, w, h = -body / 2 - lead, body / 2 - pitch * (i + 1) + 0.08, lead, pitch - 0.16
            ax.text(x - 0.1, y + h / 2, text, ha="right", va="center", fontsize=8,
                    bbox=dict(fc=color, ec=EDGE, lw=0.5, boxstyle="round,pad=0.2"))
            ax.text(x + lead / 2, y + h / 2, str(r["pos"]), ha="center", va="center", fontsize=6)
        elif s == 1:    # bottom, left to right
            x, y, w, h = off - pitch / 2 + 0.08, -body / 2 - lead, pitch - 0.16, lead
            ax.text(x + w / 2, y - 0.1, text, ha="center", va="top", fontsize=8, rotation=90,
                    bbox=dict(fc=color, ec=EDGE, lw=0.5, boxstyle="round,pad=0.2"))
            ax.text(x + w / 2, y + lead / 2, str(r["pos"]), ha="center", va="center", fontsize=6)
        elif s == 2:    # right, bottom to top
            x, y, w, h = body / 2, -body / 2 + pitch * i + 0.08, lead, pitch - 0.16
            ax.text(x + lead + 0.1, y + h / 2, text, ha="left", va="center", fontsize=8,
                    bbox=dict(fc=color, ec=EDGE, lw=0.5, boxstyle="round,pad=0.2"))
            ax.text(x + lead / 2, y + h / 2, str(r["pos"]), ha="center", va="center", fontsize=6)
        else:           # top, right to left
            x, y, w, h = body / 2 - pitch * (i + 1) + 0.08, body / 2, pitch - 0.16, lead
            ax.text(x + w / 2, y + lead + 0.1, text, ha="center", va="bottom", fontsize=8,
                    rotation=90, bbox=dict(fc=color, ec=EDGE, lw=0.5, boxstyle="round,pad=0.2"))
            ax.text(x + w / 2, y + lead / 2, str(r["pos"]), ha="center", va="center", fontsize=6)
        ax.add_patch(Rectangle((x, y), w, h, fc="#c8c8c8", ec=EDGE, lw=0.5))

    handles = [Rectangle((0, 0), 1, 1, fc=c, ec=EDGE) for _, c in CLASSES.values()]
    ax.legend(handles, [t for t, _ in CLASSES.values()], loc="lower left",
              bbox_to_anchor=(0.0, -0.02), ncol=3, fontsize=9, frameon=False)
    ax.set_title(f"Pinner: {os.path.basename(cfg['_path'])}", fontsize=13)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- clock figure

def mhz(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return "?"
    if f >= 1e6:
        return f"{f / 1e6:.3f}".rstrip("0").rstrip(".") + " MHz"
    if f >= 1e3:
        return f"{f / 1e3:.3f}".rstrip("0").rstrip(".") + " kHz"
    return f"{f:.0f} Hz"


def rcc(cfg, key, default=""):
    return cfg.get("RCC." + key, default)


def source_of(cfg, key_options, default):
    """Finds a clock-selection value in RCC.* and maps it to a source name."""
    for k in key_options:
        v = rcc(cfg, k)
        if v:
            u = v.upper()
            for name in ("LSE", "LSI", "HSI", "MSI", "HSE", "PCLK", "SYSCLK"):
                if name in u:
                    return "HSI16" if name == "HSI" else name
    return default


def draw_clocks(cfg, path):
    fig, ax = plt.subplots(figsize=(13, 7))
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 7)
    ax.axis("off")

    def box(x, y, w, h, text, fc, bold=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                    fc=fc, ec=EDGE, lw=1.0))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=9,
                fontweight="bold" if bold else "normal")
        return (x + w, y + h / 2), (x, y + h / 2)

    def arrow(p0, p1, text=""):
        ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=10, color=EDGE,
                                     lw=1.0))
        if text:
            ax.text((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 + 0.08, text, ha="center",
                    va="bottom", fontsize=8)

    src_fc = "#cfe0f5"
    use_fc = "#cdebd3"
    sysclk = rcc(cfg, "SYSCLKFreq_VALUE")
    srcs = {
        "LSE": box(0.3, 5.6, 2.2, 0.8, f"LSE krystall\n{mhz(rcc(cfg, 'LSE_VALUE', 32768))}\nalltid på",
                   src_fc, True),
        "LSI": box(0.3, 4.3, 2.2, 0.8, f"LSI RC\n≈{mhz(rcc(cfg, 'LSI_VALUE', 37000))}\nalltid på",
                   src_fc, True),
        "MSI": box(0.3, 2.6, 2.2, 0.8, f"MSI RC\n{mhz(rcc(cfg, 'MSI_VALUE'))}\nSYSCLK", src_fc,
                   True),
        "HSI16": box(0.3, 0.9, 2.2, 0.8, f"HSI16 RC\n{mhz(rcc(cfg, 'HSI16_VALUE', 16e6))}\n"
                     "bare med VIN", src_fc, True),
    }

    # SYSCLK -> AHB/APB
    _, sys_in = box(3.6, 2.45, 2.2, 1.1,
                    f"SYSCLK {mhz(sysclk)}\nAHB {mhz(rcc(cfg, 'AHBFreq_Value'))}\n"
                    f"APB1/2 {mhz(rcc(cfg, 'APB1Freq_Value'))}", "#fff2a8")
    arrow(srcs["MSI"][0], sys_in)
    sys_out = (5.8, 3.0)

    users = []
    rtc_src = source_of(cfg, ["RTCClockSelection"], "LSE")
    lptim_src = source_of(cfg, ["LptimClockSelection"], "LSE")
    usart_src = source_of(cfg, ["Usart2ClockSelection"], "HSI16")
    lpuart_src = source_of(cfg, ["Lpuart1ClockSelection"], "HSI16")
    users.append(("RTC: tick hvert 0,25 s\n(vekketimer, RTCCLK/2, 4096)", rtc_src,
                  rcc(cfg, "RTCFreq_Value")))
    users.append(("LPTIM1: teller propellpulser\n(filter på kjerneklokka)", lptim_src,
                  rcc(cfg, "LPTIMFreq_Value")))
    users.append(("IWDG: watchdog ≈4 s", "LSI", rcc(cfg, "WatchDogFreq_Value")))
    users.append(("USART2: SDI-12, 1200 baud", usart_src, rcc(cfg, "USART2Freq_Value")))
    users.append(("LPUART1: RS-485, 19 200 baud", lpuart_src, rcc(cfg, "LPUARTFreq_Value")))
    users.append(("ADC (PCLK), TIM6, DMA, CPU", "SYSCLK", sysclk))

    y = 6.2
    for text, src, f in users:
        _, uin = box(8.3, y - 0.4, 4.4, 0.8, f"{text}\n{mhz(f)}", use_fc)
        p0 = sys_out if src in ("SYSCLK", "PCLK", "MSI") else srcs.get(src, srcs["LSE"])[0]
        arrow(p0, uin)
        y -= 1.05

    ax.set_title("Klokker (fra .ioc). HSI16 slås av og på av fastvaren", fontsize=12)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- report

def ip_params(cfg, ip):
    names = cfg.get(ip + ".IPParameters", "")
    out = []
    for n in [x for x in names.split(",") if x]:
        v = cfg.get(f"{ip}.{n}")
        if v is not None:
            out.append((n, v))
    return out


def nvic_rows(cfg):
    rows = []
    for k, v in sorted(cfg.items()):
        if not k.startswith("NVIC.") or not k.endswith("_IRQn"):
            continue
        parts = v.split(":")
        if parts and parts[0] == "true":
            rows.append((k[5:], parts[1] if len(parts) > 1 else "?"))
    return sorted(rows, key=lambda r: (r[1], r[0]))


def dma_rows(cfg):
    rows = []
    n = int(cfg.get("Dma.RequestsNb", "0") or 0)
    for i in range(n):
        req = cfg.get(f"Dma.Request{i}")
        if not req:
            continue
        base = None
        for k in cfg:
            m = re.match(r"Dma\.%s\.(\d+)\.Instance" % re.escape(req), k)
            if m:
                base = f"Dma.{req}.{m.group(1)}"
                break
        if base is None:
            continue
        rows.append((req, cfg.get(base + ".Instance", ""), cfg.get(base + ".Direction", ""),
                     cfg.get(base + ".Mode", ""), cfg.get(base + ".MemDataAlignment", "")))
    return rows


def write_report(cfg, rows, path, img_rel):
    ioc_rel = os.path.relpath(cfg["_path"], os.path.dirname(path)).replace("\\", "/")
    L = []
    L.append("# MCU-oppsett")
    L.append("")
    L.append(f"Generert av `sw/tools/ioc_view.py` fra [{os.path.basename(cfg['_path'])}]"
             f"({ioc_rel}). Ikke rediger for hånd: endre .ioc-filen i CubeMX og kjør skriptet.")
    L.append("")
    L.append(f"- **MCU:** {cfg.get('Mcu.UserName', '?')} ({cfg.get('Mcu.Package', '?')})")
    L.append(f"- **CubeMX:** {cfg.get('MxCube.Version', '?')}, "
             f"{cfg.get('ProjectManager.FirmwarePackage', '?')}")
    L.append(f"- **Ubrukte pinner analog:** {cfg.get('ProjectManager.FreePins', '?')}")
    L.append("")
    L.append(f"![Pinner]({img_rel}/mcu_pinout.png)")
    L.append("")
    L.append(f"![Klokker]({img_rel}/mcu_klokker.png)")
    L.append("")
    L.append("## Pinner")
    L.append("")
    L.append("| Pinne | Nr | Navn | Signal | Oppsett |")
    L.append("|---|---|---|---|---|")
    for r in sorted(rows, key=lambda r: natural(r["short"])):
        if r["cls"] in ("power", "free"):
            continue
        setup = []
        if r["state"]:
            setup.append("start " + ("høy" if "SET" in r["state"] and "RESET" not in r["state"]
                                     else "lav"))
        if r["exti"]:
            setup.append(r["exti"].replace("GPIO_MODE_IT_", "avbrudd ").lower())
        if r["pull"]:
            setup.append(r["pull"].replace("GPIO_", "").lower())
        L.append(f"| {r['short']} | {r['pos']} | {r['label'] or '–'} | {r['signal']} | "
                 f"{', '.join(setup) or '–'} |")
    free = sorted((r["short"] for r in rows if r["cls"] == "free"), key=natural)
    L.append("")
    L.append(f"Ubrukt ({len(free)}), satt til analog: {', '.join(free)}.")
    L.append("")
    L.append("## Klokker")
    L.append("")
    L.append("| Klokke | Frekvens |")
    L.append("|---|---|")
    L.append(f"| LSE | {mhz(rcc(cfg, 'LSE_VALUE', 32768))} |")
    for key, name in CLOCK_ROWS:
        if "RCC." + key in cfg:
            L.append(f"| {name} | {mhz(cfg['RCC.' + key])} |")
    sel = [(k[4:], v) for k, v in sorted(cfg.items())
           if k.startswith("RCC.") and ("Selection" in k or "Source" in k or "Drive" in k
                                        or "Range" in k or "Scale" in k)]
    if sel:
        L.append("")
        L.append("| Valg | Verdi |")
        L.append("|---|---|")
        for k, v in sel:
            L.append(f"| {k} | `{v}` |")
    L.append("")
    L.append("## Periferi")
    L.append("")
    ips = [cfg[k] for k in sorted(cfg, key=lambda s: int(s[6:]) if s[6:].isdigit() else 0)
           if re.fullmatch(r"Mcu\.IP\d+", k)]
    for ip in ips:
        params = ip_params(cfg, ip)
        if ip in ("NVIC", "RCC") or not params:
            continue
        L.append(f"**{ip}**")
        L.append("")
        L.append("| Parameter | Verdi |")
        L.append("|---|---|")
        for n, v in params:
            L.append(f"| {n} | `{v}` |")
        L.append("")
    dmas = dma_rows(cfg)
    if dmas:
        L.append("## DMA")
        L.append("")
        L.append("| Forespørsel | Kanal | Retning | Modus | Bredde |")
        L.append("|---|---|---|---|---|")
        for d in dmas:
            L.append("| " + " | ".join(x.replace("DMA_", "") for x in d) + " |")
        L.append("")
    L.append("## Avbrudd")
    L.append("")
    L.append("| Avbrudd | Prioritet (0 høyest) |")
    L.append("|---|---|")
    for name, prio in nvic_rows(cfg):
        L.append(f"| {name} | {prio} |")
    L.append("")
    L.append("## Endres av fastvaren")
    L.append("")
    L.append(".ioc-filen gir oppstartstilstanden. Fastvaren endrer dette underveis:")
    L.append("")
    L.append("| Hva | Endring | Hvor |")
    L.append("|---|---|---|")
    for what, change, where in RUNTIME:
        L.append(f"| {what} | {change} | {where} |")
    L.append("")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ioc", default=DEFAULT_IOC)
    ap.add_argument("--db", help="CubeMX MCU database xml (default: from Mcu.Name)")
    ap.add_argument("--out-dir", default=os.path.join(REPO, "docs"))
    args = ap.parse_args()

    cfg = parse_ioc(args.ioc)
    cfg["_path"] = os.path.abspath(args.ioc)
    db = args.db or os.path.join(DEFAULT_DB_DIR, cfg["Mcu.Name"] + ".xml")
    if not os.path.exists(db):
        raise SystemExit(f"CubeMX database not found: {db} (use --db)")
    rows = pin_rows(cfg, load_pins(db))

    img_dir = os.path.join(args.out_dir, "img")
    os.makedirs(img_dir, exist_ok=True)
    if plt is None:
        print("matplotlib missing (pip install -r calc/requirements.txt): images skipped")
    else:
        draw_pinout(cfg, rows, os.path.join(img_dir, "mcu_pinout.png"))
        draw_clocks(cfg, os.path.join(img_dir, "mcu_klokker.png"))
        print(f"wrote {img_dir}/mcu_pinout.png and mcu_klokker.png")
    report = os.path.join(args.out_dir, "mcu_oppsett.md")
    write_report(cfg, rows, report, "img")
    print(f"wrote {report}")


if __name__ == "__main__":
    main()
