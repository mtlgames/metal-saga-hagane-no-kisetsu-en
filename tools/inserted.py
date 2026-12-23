"""inserted.py: phase 7's check. Exit 1 unless the English is all in the ROM, fits, and nothing is left to polish:

- `check.py`: tests, lint with the widths of every box, pictures, and romcheck.py (each picture reads back from the built ROM;
  nothing is written outside the text, the pictures, the font and the engine's patches);
- `translated.py`: every line and picture reviewed, no chapter changed since;
- docs/polish.md has no open line;
- `keyboard.py`: the build boots, the name keyboard opens on its ABC page and takes names as it should.
The parts run side by side.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
STEPS = {"check": ["tools/check.py"], "translated": ["tools/translated.py"],
         "keyboard": ["tools/keyboard.py"]}


def open_lines(text):
    return re.findall(r"^\s*- \[ \] .*", text, re.M)


def main():
    subprocess.run([*PY, "tools/build.py"], cwd=ROOT, check=True)
    failed = []
    runs = {name: subprocess.Popen([*PY, *cmd], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                   encoding="utf-8", errors="replace") for name, cmd in STEPS.items()}
    for name, run in runs.items():
        out, _ = run.communicate()
        print(f"== {name}: {'ok' if run.returncode == 0 else 'FAILED'}")
        if run.returncode:
            print(out.strip()[-3000:])
            failed.append(name)
    if left := open_lines((ROOT / "docs/polish.md").read_text("utf-8")):
        print("open in docs/polish.md:", *left, sep="\n")
        failed.append("polish")
    sys.exit("not finished: " + ", ".join(failed) if failed else 0)


if __name__ == "__main__":
    main()
