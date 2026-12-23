"""answers.py: every list of answers in the scene scripts in its place, for a reviewer: the question before it, the answers, and the
messages that come after each (Japanese and English). A short answer translated without its question can say the opposite of what it
does ("Leave" for 行く after "Wanna come?").

  python -X utf8 tools/answers.py OUTDIR [--parts 4]     OUTDIR/answers_N.txt
A list used again after the same question is written once; plain Yes / No is left out. "-> if answer = 1": what runs when the first
answer is taken, as far as the script's ifs show it; "then": the next messages in the script when they don't.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[1:1] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import pys  # noqa: E402
import script  # noqa: E402
import story  # noqa: E402

SAY, ASK, TOP, ANSWER = 0, 4, 0x18, 4          # statements: message, answers, answers at the top; val 4: the answer taken


def flat(text):
    return text.replace("\u3000", " ").replace("\n", " / ").strip()


def says(ops, lo, hi, most=2):
    return [o[3][-1] for o in ops if lo <= o[0] < hi and o[1] == story.STMT and o[2][0] == SAY and o[3]][:most]


def blocks():
    texts = {e["id"]: (e["jp"], e["en"]) for d in script.load().values() for e in d["entries"]}
    seen = set()
    for name, sc in pys.scenes():
        def line(n):
            jp, en = texts.get(f"{name}:{n}", ("", ""))
            return f"{flat(jp)[-130:]}\n      = {flat(en)[-200:]}"
        for k in range(len(sc.funcs)):
            ops = story.walk(sc, k)
            for at, (i, op, arg, stack) in enumerate(ops):
                if op != story.STMT or arg[0] not in (ASK, TOP) or not stack or f"{name}:{stack[-1]}" not in texts:
                    continue
                before = [o[3][-1] for o in ops[:at] if o[1] == story.STMT and o[2][0] == SAY and o[3]][-1:]
                key = (name, stack[-1], *before)
                if key in seen or texts[f"{name}:{stack[-1]}"] == ("はい\nいいえ", "Yes\nNo"):
                    continue
                seen.add(key)
                out = [f"## {name}:{stack[-1]}  (word {i})"]
                out += [f"  question: {line(n)}" for n in before]
                jp, en = texts[f"{name}:{stack[-1]}"]
                out.append(f"  answers: {flat(jp)}\n      = {flat(en)}")
                later = ops[at + 1:at + 60]
                shown = False
                for n, (j, op2, arg2, st) in enumerate(later[:-2]):
                    if op2 == story.STMT and arg2[0] in (ASK, TOP):
                        break
                    if op2 == story.VAL and arg2[0] == ANSWER and later[n + 1][1] == story.OP and later[n + 1][3]:
                        test, jump = later[n + 1], later[n + 2]
                        if jump[1] == story.JZ:
                            end = jump[0] + 1 + pys.signed(jump[2][0])
                            for m in says(ops, jump[0], end):
                                out.append(f"  -> if answer {'=' if test[2][0] == 4 else f'op{test[2][0]:x}'} {test[3][-1]}: {line(m)}")
                                shown = True
                            for m in says(ops, end, end + 60, 1):
                                out.append(f"  -> after that if: {line(m)}")
                if not shown:
                    out += [f"  then: {line(m)}" for m in says(ops, i + 1, i + 200)]
                yield "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--parts", type=int, default=4)
    a = ap.parse_args()
    got = list(blocks())
    a.out.mkdir(parents=True, exist_ok=True)
    size = -(-len(got) // a.parts)
    for n in range(a.parts):
        path = a.out / f"answers_{n + 1}.txt"
        path.write_text("\n\n".join(got[n * size:(n + 1) * size]) + "\n", "utf-8", newline="\n")
        print(path, path.stat().st_size, "bytes")
    print(len(got), "answer lists")


if __name__ == "__main__":
    main()
