"""story.py: what each story event needs, read from the scene scripts (tools/pys.py).

  python -X utf8 tools/debug/story.py events [REGEX]   every flag a script sets or clears: scene:function:word, the flags the ifs
                                                       around it want (+on -off), and the message before it, in English
  python -X utf8 tools/debug/story.py need FLAG..      the flags that must be on before these can be, in order, with their places
  python -X utf8 tools/debug/story.py uses FLAG        every place that asks for this flag, and every place that sets or clears it
A script is made of nested ifs: `val 1 (flag); [not]; jz end`. Only those are followed: an if on gold, items or a choice is left out.
"""
import json
import re
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import pys  # noqa: E402

VAL, OP, JZ, JMP, STMT, FLAG = 0x17, 0x1B, 3, 2, 0x16, 0x18


def walk(sc, k):
    """[(word, op, operands, pushed numbers)] of function k, pushes folded into the instruction after them."""
    out, stack = [], []
    for i, op, arg in sc.ops(k):
        if op in pys.PUSH:
            stack.append(pys.signed(arg[0]))
        else:
            out.append((i, op, tuple(arg), stack))
            stack = []
    return out


def branches(ops):
    """[(from, to, flag, on)]: the words that run only when the flag is on (or off); an if's else part is a branch too."""
    out = []
    for n, (i, op, arg, _) in enumerate(ops):
        if op != JZ:
            continue
        on, ask = True, ops[n - 1] if n else None
        if ask and ask[1] == OP and ask[2][0] == 0 and n > 1:
            on, ask = False, ops[n - 2]
        if not ask or ask[1] != VAL or ask[2][0] != 1 or not ask[3]:
            continue
        flag, end = ask[3][-1], i + 1 + pys.signed(arg[0])
        out.append((i, end, flag, on))
        last = [o for o in ops if o[0] < end][-1]
        if last[1] == JMP and last[0] > i:
            over = last[0] + 1 + pys.signed(last[2][0])
            if over > end:
                out.append((end - 1, over, flag, not on))
    return out


def wants(parts, i):
    return {flag: on for lo, hi, flag, on in parts if lo < i < hi}


@lru_cache(None)
def english():
    """{(scene, string number): English}"""
    out = {}
    for path in (ROOT / "script/scenes").glob("*.json"):
        for row in json.loads(path.read_text("utf-8"))["entries"]:
            scene, n = row["id"].rsplit(":", 1)
            if n.isdigit():
                out[scene, int(n)] = row.get("en", "")
    return out


@lru_cache(None)
def places():
    """(changes, asks): [(scene, function, word, flag, on, wants, message)] and [(scene, function, word, flag, wants)]"""
    made, asks = [], []
    for name, sc in pys.scenes():
        for k in range(len(sc.funcs)):
            ops, said = walk(sc, k), ""
            parts = branches(ops)
            for i, op, arg, stack in ops:
                if op == STMT and arg[0] == 0 and stack:
                    said = english().get((name, stack[-1]), "") or said
                elif op == FLAG and stack:
                    made.append((name, k, i, stack[-1], arg[0] == 0, wants(parts, i), re.sub(r"\s+", " ", said)[:90]))
                elif op == VAL and arg[0] == 1 and stack:
                    asks.append((name, k, i, stack[-1], wants(parts, i)))
    return made, asks


def signs(want):
    return " ".join(f"{'+' if on else '-'}{flag}" for flag, on in sorted(want.items()))


def shown(row):
    name, k, i, flag, on, want, said = row
    return f"{name}:{k}:{i}\t{'set' if on else 'clear'} {flag}\t{signs(want)}\t{said}"


def need(targets):
    """[(flag, the place that sets it)], first to last: for each flag the place that wants the fewest new flags, then what that wants."""
    by_flag = defaultdict(list)
    for row in places()[0]:
        if row[4]:
            by_flag[row[3]].append(row)
    done = {}

    def visit(flag, path):
        if flag in done or flag in path:
            return
        rows = [r for r in by_flag[flag] if not any(on and f in path | {flag} for f, on in r[5].items())]
        best = min(rows, key=lambda r: sum(on and f not in done for f, on in r[5].items()), default=None)
        for f, on in sorted(best[5].items()) if best else ():
            if on:
                visit(f, path | {flag})
        done[flag] = best
    for t in targets:
        visit(t, frozenset())
    return list(done.items())


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("events", "need", "uses"):
        sys.exit(__doc__)
    what, args = sys.argv[1], sys.argv[2:]
    if what == "events":
        print("\n".join(shown(r) for r in places()[0] if re.search(args[0] if args else ".", r[0])))
    elif what == "need":
        for flag, row in need([int(a, 0) for a in args]):
            print(shown(row) if row else f"-\tset {flag}\t\tno script sets it")
    else:
        made, asks = places()
        print("\n".join([shown(r) for r in made if r[3] == int(args[0], 0)]
                        + [f"{n}:{k}:{i}\tasks\t{signs(w)}" for n, k, i, f, w in asks if f == int(args[0], 0)]))


if __name__ == "__main__":
    main()
