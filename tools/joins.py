"""joins.py: messages the game draws one after the other in the same box with nothing between them ("Repair it?But there was").

  python -X utf8 tools/joins.py            lists every such pair: first message, second message, the seam in English and in Japanese
  python -X utf8 tools/joins.py --write    script/seams.txt: the first messages, which `batches.py` then wants to end with a line break
The window goes on where the text stopped unless the box is closed (stmt 1) or cleared (`$d`), so one of the two needs a line break, a
blank or `$d` at the seam. Japanese needs no blank between sentences; English does. Exit 1 if a pair is left. Every way through a
function is followed, both sides of each if; a call or a warp ends the search.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools/debug"))
import pys  # noqa: E402
import story  # noqa: E402

LIST = ROOT / "script/seams.txt"
CLOSE = {1, 6}                 # stmt 1 closes the box, 6 ends the event
ENDS = {0xA, 0x1C, 0x1D}        # warp, end, restart


def follow(ops):
    """{(message, next message)} of one function: string numbers that can meet in one open box."""
    at = {op[0]: n for n, op in enumerate(ops)}
    starts = sorted(at)

    def land(word):             # a jump goes to a push, folded into the instruction after it
        return at.get(next((s for s in starts if s >= word), None))

    def asks(m):
        """What the jz at m tests: (value read, number compared with or None, on), or None if it isn't a plain test."""
        on, m = True, m - 1
        if m > 0 and ops[m][1] == story.OP and ops[m][2][0] == 0:
            on, m = False, m - 1
        number = None
        if m > 0 and ops[m][1] == story.OP and ops[m][2][0] == 4 and ops[m][3]:
            number, m = ops[m][3][-1], m - 1
        if m < 0 or ops[m][1] != story.VAL:
            return None
        return (ops[m][2], tuple(ops[m][3])), number, on

    def known(facts, ask):
        """True or False if what this path has already tested settles the jz, else None."""
        value, number, on = ask
        for v, n, true in facts:
            if v == value and n == number:
                return true == on
            if v == value and number is not None and true and n is not None:
                return not on        # it equals another number
        return None

    # which tests lead to each message: the nested ifs around it
    def around(n):
        facts = set()
        for m, (i, op, arg, _) in enumerate(ops[:n]):
            if op == story.JZ and (ask := asks(m)) and ops[n][0] < i + 1 + pys.signed(arg[0]):
                facts.add((ask[0], ask[1], ask[2]))
        return frozenset(facts)

    out = set()
    for n, (i, op, arg, pushed) in enumerate(ops):
        if op != story.STMT or arg[0] != 0 or not pushed:
            continue
        todo, seen = [(n + 1, around(n))], set()
        while todo:
            m, facts = todo.pop()
            if m is None or m >= len(ops) or (m, facts) in seen:
                continue
            seen.add((m, facts))
            j, op2, arg2, pushed2 = ops[m]
            if op2 == story.STMT and arg2[0] in (4, 0x18) or op2 in (0x29, 0x2B, 0x2C):
                facts = frozenset(f for f in facts if f[0][0][0] == 1)       # a new answer or variable: keep the story flags
            if op2 == story.FLAG:
                facts = frozenset(f for f in facts if f[0][0][0] != 1)
            if op2 == story.JZ and (ask := asks(m)):
                settled = known(facts, ask)
                if settled is not True:
                    todo.append((land(j + 1 + pys.signed(arg2[0])), facts | {(ask[0], ask[1], not ask[2])}))
                if settled is not False:
                    todo.append((m + 1, facts | {(ask[0], ask[1], ask[2])}))
                continue
            if op2 in ENDS or op2 == story.STMT and arg2[0] in CLOSE:
                continue
            if op2 == story.STMT and arg2[0] == 0:
                if pushed2:
                    out.add((pushed[-1], pushed2[-1]))
                continue
            if op2 in (story.JMP, story.JZ):
                todo.append((land(j + 1 + pys.signed(arg2[0])), facts))
            if op2 != story.JMP:
                todo.append((m + 1, facts))
    return out


def tight(a, b):
    """No break, blank or page clear where b goes on after a."""
    a, b = a.replace("$k", ""), re.sub(r"^(\$k)+", "", b)
    return bool(a and b) and not re.search(r"(\s|\$d)$", a) and not re.match(r"\s|\$d", b)


def joins():
    for room, sc in pys.scenes():
        for k in range(len(sc.funcs)):
            for a, b in sorted(follow(story.walk(sc, k))):
                yield room, a, b, sc


def meant(room, a, first, second):
    """Pieces that belong on one line: dots typed one message at a time (Meg's too, at the end of her sentence), and "Had the $i",
    which its own sentence goes on from."""
    dots = set(".$k\n")
    return set(first) <= dots and set(second) <= dots or f"{room}:{a}" in ("t06kuat05:54", "d17last00:13")


def seams():
    """Messages that need a line break at the end although the Japanese has none."""
    english, out = story.english(), {}
    for room, a, b, sc in joins():
        first, second = english.get((room, a), ""), english.get((room, b), "")
        if not (sc.string(a) or "").endswith("\n") and tight(first.rstrip("\n"), second) and not meant(room, a, first, second):
            out[f"{room}:{a}"] = f"{room}:{b}"
    return out


def main():
    english, n = story.english(), 0
    if "--write" in sys.argv:
        ids = sorted(seams())
        LIST.write_text("# Messages another one follows in the same box: they end with a line break (tools/joins.py --write; read by batches.py)\n"
                        + "\n".join(ids) + "\n", encoding="utf-8", newline="\n")
        print(f"{len(ids)} messages in {LIST.name}")
        return 0
    for room, a, b, sc in joins():
        first, second = english.get((room, a), ""), english.get((room, b), "")
        if tight(first, second) and not meant(room, a, first, second):
            n += 1
            print(f"{room}:{a}\t{room}:{b}\t{(first[-34:] + '|' + second[:34])!r}\t{((sc.string(a) or '')[-14:] + '|' + (sc.string(b) or '')[:14])!r}")
    print(f"{n} pairs run together")
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
