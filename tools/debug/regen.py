"""regen.py: rebuild and prove the whole debug tool (phase 2's check). Exit 1 if any part fails.

  python -X utf8 tools/debug/regen.py [--rom ROM] [--jobs 16]

1. builds the ROM (unless --rom) and checks that stub.lua, scene_list.lua and scenes.tsv are current
2. has the game write a save, edits it (save.py cases)
3. at the same time: every scene of scenes.tsv from a cold boot -> work/states/<scene>.dst + .png, every edited save
   loaded from the title to the field, and a sample of strings through the string viewer
About 4 minutes. Look at the pictures afterwards: tools/debug/proofs.py, work/qa/viewer/sheet.png.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
LOAD = "620 -;6 t128,54;200 -;6 t120,30;120 -;6 t120,30;400 -"     # title, start, slot 1 twice
FIELD = "0216CE5B=02"       # top byte of the scene window's pointer: 0 until a room is entered


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom")
    ap.add_argument("--jobs", type=int, default=16)
    a = ap.parse_args()
    env = dict(os.environ, EMU_SLOTS=str(a.jobs + 8))
    first = [] if a.rom else [["tools/build.py"]]
    rom = a.rom or "build/metalsaga_en.nds"
    for step in [*first, ["tools/debug/stub.py", "--check"], ["tools/debug/scenes.py", "--check"], ["tools/debug/save.py", "cases"]]:
        subprocess.run([*PY, *step], cwd=ROOT, env=env, check=True)
    jobs = {
        "scenes": [f"{SKILL}/scripts/scene_states.py", "regen", "tools/debug/scenes.tsv", "--rom", rom, "--warp",
                   "tools/debug/warp.lua", "--out", "work/states", "--jobs", str(a.jobs), "--sav-cases", "work/saves/*.dsv",
                   "--sav-route", LOAD, "--sav-flag", FIELD],
        "viewer": ["tools/debug/viewer.py", "--match", ".", "--sample", "200", "--block", "50", "--jobs", "4", "--rom", rom]}
    (ROOT / "work").mkdir(exist_ok=True)
    logs = {name: open(ROOT / "work" / f"regen_{name}.log", "w+", encoding="utf-8") for name in jobs}
    runs = {name: subprocess.Popen([*PY, *cmd], cwd=ROOT, env=env, stdout=logs[name], stderr=subprocess.STDOUT)
            for name, cmd in jobs.items()}
    failed = []
    for name, run in runs.items():
        code = run.wait()
        logs[name].seek(0)
        print(f"== {name}: exit {code}")
        print("\n".join(ln.rstrip()[:200] for ln in logs[name] if "] ok" not in ln))
        if code:
            failed.append(name)
    if failed:
        sys.exit("failed: " + ", ".join(failed))
    print("debug tool ok")


if __name__ == "__main__":
    main()
