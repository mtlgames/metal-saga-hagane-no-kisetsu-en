"""keyboard.py: types names on the name keyboard in the emulator and checks what the game shows (tools/engine/engine.s, kb_*).

  python -X utf8 tools/keyboard.py [--rom build/metalsaga_en.nds]     exit 1 when a name comes out wrong
"""
import argparse
import sys
from pathlib import Path

import engine
import tour

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/tour_names"
SYMBOLS = ".,!?'-&@*☆#+= "
PAGES = {"ABC": "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ" + SYMBOLS, "abc": "0123456789abcdefghijklmnopqrstuvwxyz" + SYMBOLS,
         "Hira": "あかさたなはまやらわいきしちにひみ　りを"}
TABS = {"ABC": 28, "abc": 60, "Hira": 91}
BUTTONS = {"<": (232, 79), "゛": (156, 79)}         # backspace, voicing mark
PERSON, VEHICLE = 62, 84                            # px
FIRST = 0x02057D34                                  # draws the page the keyboard opens with
NAME = 0x02058880                                   # draws the name


def keys(text):
    """The touches for text, from the page the keyboard opens on. `<` and `゛` are buttons."""
    page, out = "ABC", ["90 -"]
    for c in text:
        if c in BUTTONS:
            x, y = BUTTONS[c]
        else:
            if c not in PAGES[page]:
                page = next(p for p in PAGES if c in PAGES[p])
                out += [f"6 t{TABS[page]},79", "14 -"]
            at = PAGES[page].index(c)
            x, y = 17 + at % 10 * 238 // 10, 108 + at // 10 * 16
        out += [f"6 t{x},{y}", "14 -"]
    return ";".join([*out, "40 -"])


def cases():
    """name of the run: (scene, touches, what the name must be)"""
    clear = "<" * len("Hunter")                     # warp.lua's name
    wide = next(n for n in range(1, 11) if engine.width("W" * (n + 1)) > PERSON)
    return {
        "name_opens": ("name_entry", "", "Hunter"),
        "name_ten": ("name_entry", clear + "Max Miller", "Max Miller"),
        "name_eleven": ("name_entry", clear + "Max Millers", "Max Milles"),      # no room: replaces the last letter
        "name_wide": ("name_entry", clear + "W" * 10, "W" * wide),
        "name_kana": ("name_entry", clear + "あか゛い<き", "あがき"),
        "name_vehicle": ("name_vehicle", "<" * 15 + "Iron Mule No.15", "Iron Mule No.15"),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="build/metalsaga_en.nds")
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    a.out, a.var, a.no_log = OUT, [], False
    runs, bad = cases(), []
    jobs = tour.jobs_of([(name, scene, keys(text), "") for name, (scene, text, _) in runs.items()])
    for name, reached, why in tour.run_all(jobs, a):
        if not reached:
            bad.append(f"{name}: the keyboard didn't come up: {why}")
            continue
        drawn = tour.draws_of(OUT / name / "log.txt")
        got = [r[4] for r in drawn if int(r[0][-8:], 16) == NAME]
        first = [r[4] for r in drawn if int(r[0][-8:], 16) == FIRST]
        want = runs[name][2]
        print(f"{name}: {got[-1] if got else 'nothing'!r}")
        if not got or got[-1] != want:
            bad.append(f"{name}: the name is {got[-1:]}, not {want!r}")
        if not first or "ＡＢＣ" not in first[0]:
            bad.append(f"{name}: doesn't open on the ABC page")
        limit = VEHICLE if runs[name][0] == "name_vehicle" else PERSON
        bad += [f"{name}: {g!r} is wider than {limit} px" for g in got if engine.width(g) > limit]
    sys.exit("FAILED\n  " + "\n  ".join(bad) if bad else 0)


if __name__ == "__main__":
    main()
