"""
Resolution / quantisation of wind speed from the 05103 pulse train with a
free-running counter that is read ("snapshot") at fixed intervals.

Counting is integrating: the counter never stops, so the number of pulses in
ANY interval made of whole snapshot periods is exact to +/-1 pulse, no matter
how many snapshots it spans. Quantisation therefore depends only on the length
of the averaging interval, not on the snapshot rate.

Also prints the comparator input amplitude across the speed range, based on
the 05103 label/manual: 80 mV p-p @ 100 rpm, 8.0 V p-p @ 10 000 rpm, 3 cycles
per revolution, 0.098 m/s per Hz.
"""
K = 0.098            # m/s per Hz
RPM_PER_HZ = 20.0    # 3 cycles/rev -> 1 Hz = 20 rpm


def amplitude_pp(f_hz):
    """Open-circuit amplitude, linear in rpm (label values; above 10 000 rpm
    extrapolated - verify by measurement)."""
    rpm = f_hz * RPM_PER_HZ
    return 0.080 * rpm / 100.0


def main():
    print("Kvantisering (±1 puls) for ulike midlingsintervall:")
    print(f"{'intervall':>12} {'±m/s':>8}  merknad")
    for t, note in [(0.25, "enkelt 4 Hz-sample"), (1.0, "1-s verdi"),
                    (3.0, "WMO-kast (3 s glidende)"), (60.0, "1-min"),
                    (120.0, "2-min middel"), (600.0, "10-min middel")]:
        print(f"{t:10.2f} s {K / t:8.4f}  {note}")

    print("\nSignalnivå fra spolen (lineært i rpm, tomgang):")
    print(f"{'m/s':>6} {'Hz':>7} {'rpm':>7} {'V p-p':>7}")
    for v in [0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 40.0, 49.0, 60.0, 80.0, 100.0]:
        f = v / K
        print(f"{v:6.1f} {f:7.1f} {f * RPM_PER_HZ:7.0f} {amplitude_pp(f):7.2f}")

    print("\nMaks tellerfrekvens ved 100 m/s: %.0f Hz; 16-bit teller går rundt etter %.0f s"
          % (100 / K, 65536 / (100 / K)))
    print("Pulser per 0,25 s ved 100 m/s: %.0f (passer i uint8 opp til %.1f m/s)"
          % (100 / K * 0.25, 255 / 0.25 * K))


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
