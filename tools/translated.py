"""translated.py: phase 6's check. Exit 1 unless every part of the English is there and reviewed:

- `batches.py lint`: all text has English (or a script/keep_jp.txt reason) and passes every rule;
- every batch in work/tl has a review, every story chapter a current verdict (qa_gate.py);
- every graphics row that docs/re/graphics.md marks "loaded" has a redrawn picture in gfx/en, and all of them fit.
"""
import re
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
STORY = "work/qa/story"


def survey(text):
    """Resources of the survey's rows that the game loads, as gfx/en file stems."""
    rows = re.findall(r"^\| `/([^`]+)` \|.*\| (loaded[^|]*) \|$", text, re.M)
    return [stem.replace("/", "__") for stem, _ in rows]


def missing_pictures(stems, names):
    drawn = {n.removesuffix(".png").split("@")[0] for n in names}
    return [s for s in stems if s not in drawn]


def main():
    chapters = subprocess.run([*PY, "tools/batches.py", "chapters"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    failed = ["chapters"] if chapters.returncode else []
    subprocess.run([*PY, f"{SCRIPTS}/qa_gate.py", "init", f"{STORY}/manifest.tsv", f"{STORY}/chapters", "--glob", "*.txt"],
                   cwd=ROOT, capture_output=True, check=True)
    for name, cmd in {"lint": ["tools/batches.py", "lint"], "pictures": ["tools/gfx.py", "check"],
                      "story": [f"{SCRIPTS}/qa_gate.py", "check", f"{STORY}/manifest.tsv", f"{STORY}/verdicts"]}.items():
        done = subprocess.run([*PY, *cmd], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(f"== {name}: {'ok' if done.returncode == 0 else 'FAILED'}\n{(done.stdout + done.stderr).strip()[:3000]}")
        failed += [name] if done.returncode else []
    stems = survey((ROOT / "docs/re/graphics.md").read_text("utf-8"))
    if lost := missing_pictures(stems, [p.name for p in (ROOT / "gfx/en").glob("*.png")]):
        failed.append("survey rows with no English picture: " + ", ".join(lost))
    batches = [p.stem for p in (ROOT / "work/tl").glob("b???.tsv")]
    if lost := sorted(b for b in batches if not (ROOT / f"work/review/{b}.md").exists()):
        failed.append("batches with no review: " + " ".join(lost))
    print(f"{len(stems)} survey rows, {len(batches)} batches")
    sys.exit("not finished: " + "; ".join(failed) if failed else 0)


if __name__ == "__main__":
    main()
