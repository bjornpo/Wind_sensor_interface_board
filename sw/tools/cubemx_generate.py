"""Regenerates the CubeMX code in sw/WindBoard from WindBoard.ioc without the GUI.

Same result as "GENERATE CODE" in CubeMX. Code inside USER CODE blocks and the
top-level sw/WindBoard/CMakeLists.txt are kept.

Usage (from the repo root):
    python sw/tools/cubemx_generate.py [--cubemx DIR]

Note: the plain STM32CubeMX.exe launcher returns at once in script mode, so the
bundled Java runtime is called directly.
"""
import argparse
import os
import subprocess
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IOC = os.path.join(REPO, "sw", "WindBoard", "WindBoard.ioc")
DEFAULT_CUBEMX = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "STM32CubeMX")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cubemx", default=DEFAULT_CUBEMX, help="STM32CubeMX install folder")
    args = ap.parse_args()

    java = os.path.join(args.cubemx, "jre", "bin", "java.exe")
    jar = os.path.join(args.cubemx, "STM32CubeMX.exe")
    if not os.path.exists(java):
        raise SystemExit(f"CubeMX Java not found: {java} (use --cubemx)")

    ioc = IOC.replace("\\", "/")
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write(f"config load {ioc}\nproject generate\nexit\n")
        script = f.name
    try:
        res = subprocess.run([java, "-jar", jar, "-q", script], cwd=args.cubemx,
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
    finally:
        os.remove(script)

    log = res.stdout + res.stderr
    errors = [ln for ln in log.splitlines() if "[ERROR]" in ln or "KO" == ln.strip()]
    for ln in errors:
        print(ln)
    if res.returncode != 0 or errors or "project generate" not in log:
        raise SystemExit(f"CubeMX failed (exit {res.returncode}), see the lines above")
    print(f"generated code from {IOC}")


if __name__ == "__main__":
    main()
