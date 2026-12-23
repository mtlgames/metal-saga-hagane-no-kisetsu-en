"""reviews.py: run the review agent (docs/decisions.md D7) over batches or story chapters, several at a time.

  python -X utf8 tools/reviews.py batch b001 b002 ..      pairs file + review -> work/review/bNNN.md
  python -X utf8 tools/reviews.py story FILE ..           chapter file -> work/qa/story/reports/<chapter>.md
  --jobs N (default 5), --force: review again what already has a report
Prints one line per report: its assessment.
  python -X utf8 tools/reviews.py fixes NAME ..           a report's suggested entries -> fix_<name>.tsv beside it,
                                                          to read, edit and give to `batches.py fix`
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
AGENT = "claude:claude-opus-5-6:high"


def run(brief, target, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    prompt = (f"{(ROOT / 'docs' / brief).read_text('utf-8')}\n\n---\nYour dispatch: follow the brief above for `{target.relative_to(ROOT).as_posix()}` "
              f"(repository root: {ROOT.as_posix()}). Reply with the report only.\n")
    done = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), AGENT, "--out", str(out)],
                          input=prompt, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode or not out.exists():
        return f"{target.stem}: FAILED: {(done.stderr or done.stdout)[-300:]}"
    text = out.read_text("utf-8")
    return f"{target.stem}: {text.split('### Assessment')[-1].strip()[:200] if '### Assessment' in text else 'NO ASSESSMENT'}"


ROW = re.compile(r"^[-*\s]*`?([\w./]+:[0-9A-F]+)`?\s*(?:\||-|–|—)\s*(.+)$")


def findings(text):
    """[(severity, id, problem, English)] of a report; English is "" where the line has no ready entry."""
    out, level = [], ""
    for line in text.splitlines():
        if line.startswith("#"):
            level = next((s for s in ("Critical", "Important", "Minor") if s in line), "")
        elif level and (m := ROW.match(line)):
            # the entry is what follows the last separator; it starts with a backtick in nearly every report
            parts = re.split(r"\s\|\s|\s[-–—]\s*suggested EN:\s*|suggested EN:\s*", m[2])
            en = parts[-1].strip() if len(parts) > 1 else ""
            if quoted := re.match(r"`([^`]*)`", en):  # a remark may follow it
                en = quoted[1]
            elif line.lstrip("-* ").startswith("`") and not re.match(r"[-*\s]*`[^` ]+`", line):  # the whole row is quoted
                en = en.removesuffix("`")
            out.append((level, m[1], " | ".join(parts[:-1]) if en else m[2], en))
    return out


def fixes(names):
    """work/review/fix_<name>.tsv for each report, ready to edit and give to `batches.py fix`; prints what has no entry."""
    for name in names:
        path = next(p for p in (ROOT / f"work/review/{name}.md", ROOT / f"work/qa/story/reports/{name}.md") if p.exists())
        rows = findings(path.read_text("utf-8"))
        with open(path.parent / f"fix_{name}.tsv", "w", encoding="utf-8", newline="\n") as f:
            f.writelines(f"{i}\t{en}\n" for _, i, _, en in rows if en)
        print(f"{name}: " + ", ".join(f"{sum(r[0] == s for r in rows)} {s}" for s in ("Critical", "Important", "Minor"))
              + "".join(f"\n  no entry: {i}: {why}" for _, i, why, en in rows if not en))


def main():
    if sys.argv[1:2] == ["fixes"]:
        return fixes(sys.argv[2:])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=("batch", "story"))
    ap.add_argument("names", nargs="+")
    ap.add_argument("--jobs", type=int, default=5)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    work = []
    for name in args.names:
        if args.kind == "batch":
            target, out = ROOT / f"work/review/{name}.txt", ROOT / f"work/review/{name}.md"
            if out.exists() and not args.force:
                continue
            subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "pairs", name, "--out", str(target)], cwd=ROOT, check=True)
            work.append(("reviewer-brief.md", target, out))
        else:
            target = Path(name).resolve()
            out = ROOT / f"work/qa/story/reports/{target.stem}.md"
            if args.force or not out.exists():
                work.append(("story-reviewer-brief.md", target, out))
    with ThreadPoolExecutor(args.jobs) as pool:
        bad = 0
        for line in pool.map(lambda w: run(*w), work):
            bad += "FAILED" in line or "NO ASSESSMENT" in line
            print(line, flush=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
