"""asm.py: a small ARM assembler for tools/engine/*.s on top of keystone, one instruction per line.

  sections = assemble(source, symbols)   -> [Section(org, room, code)], {label: address}
Source: `.org START END NAME` opens a section that may fill START..END (END 0 = no limit), `name = value`, `label:` on its own
line, `.word expr`, `.byte a, b, ..`, `.sjis TEXT` (with a NUL), `.space N`, `.align`, `; comment`. `ldr rX, =expr` gets a literal pool at the section's
end or at `.pool`. A label or name can stand in a branch, `=expr`, `.word` or `#name`. Every section sees every label.
"""
import re
import struct
from collections import namedtuple

from keystone import KS_ARCH_ARM, KS_MODE_ARM, Ks, KsError

Section = namedtuple("Section", "name org end code")
WORD = re.compile(r"[A-Za-z_]\w*")
BRANCH = re.compile(r"(bl?(?:eq|ne|hs|lo|mi|pl|vs|vc|hi|ls|ge|lt|gt|le)?)\s+([A-Za-z_]\w*)")


def value(expr, names):
    """An address or number; `a + 4`, `name - 0x10`."""
    got = WORD.sub(lambda m: str(names[m.group()]) if m.group() in names else m.group(), expr.replace("#", ""))
    if not re.fullmatch(r"[0-9a-fA-FxX+\-*() ]+", got):
        raise ValueError(f"unknown name in {expr!r}")
    return eval(got, {"__builtins__": {}})  # digits and operators only


def parse(source):
    """[(name, org, end, [(kind, text, line number)])], {name: expr}"""
    sections, names = [], {}
    for n, line in enumerate(source.split("\n"), 1):
        line = line.split(";")[0].strip()
        if not line:
            continue
        if line.startswith(".org"):
            _, org, end, name = line.split()
            sections.append((name, org, end, []))
        elif m := re.fullmatch(r"(\w+)\s*=\s*(.+)", line):
            names[m[1]] = m[2]
        elif line.endswith(":"):
            sections[-1][3].append(("label", line[:-1], n))
        elif line.startswith("."):
            kind, _, rest = line.partition(" ")
            sections[-1][3].append((kind, rest, n))
        elif m := re.fullmatch(r"(ldr\w*)\s+(\w+)\s*,\s*=\s*(.+)", line):
            sections[-1][3].append(("lit", (m[1], m[2], m[3]), n))
        else:
            sections[-1][3].append(("ins", line, n))
    for s in sections:
        s[3].append((".pool", "", 0))
    return sections, names


def assemble(source, symbols=None):
    sections, exprs = parse(source)
    names = dict(symbols or {})
    for k, v in exprs.items():
        names[k] = value(v, names)
    ks = Ks(KS_ARCH_ARM, KS_MODE_ARM)
    # sizes first: every instruction is 4 bytes
    plans = []
    for name, org, end, items in sections:
        at, pool, plan = value(org, names), [], []
        start = at
        for kind, text, n in items:
            if kind == "label":
                if text in names:
                    raise ValueError(f"line {n}: {text} defined twice")
                names[text] = at
                continue
            if kind == "lit":
                if text[2] not in pool:
                    pool.append(text[2])
            if kind == ".pool":
                spot = {e: at + 4 * i for i, e in enumerate(pool)}
                plan.append((at, kind, pool, n))
                for i, item in enumerate(plan):        # literals waiting for this pool
                    if item[1] == "lit" and len(item[2]) == 3:
                        plan[i] = (item[0], "lit", (*item[2], spot[item[2][2]]), item[3])
                at += 4 * len(pool)
                pool = []
                continue
            plan.append((at, kind, text, n))
            if kind in ("ins", "lit", ".word"):
                at += 4
            elif kind == ".byte":
                at += len(text.split(","))
            elif kind == ".sjis":
                at += len(text.encode("cp932")) + 1
            elif kind == ".space":
                at += value(text, names)
            elif kind == ".align":
                at = (at + 3) & ~3
            else:
                raise ValueError(f"line {n}: {kind}")
        plans.append((name, start, value(end, names), plan, at))
    out = []
    for name, start, end, plan, stop in plans:
        code = bytearray(stop - start)
        for at, kind, text, n in plan:
            o = at - start
            if kind == ".pool":
                raw = b"".join(struct.pack("<I", value(e, names) & 0xFFFFFFFF) for e in text)
            elif kind == ".word":
                raw = struct.pack("<I", value(text, names) & 0xFFFFFFFF)
            elif kind == ".byte":
                raw = bytes(value(b, names) & 0xFF for b in text.split(","))
            elif kind == ".sjis":
                raw = text.encode("cp932") + b"\0"
            elif kind in (".space", ".align"):
                continue
            else:
                if kind == "lit":
                    op, reg, _, spot = text
                    line = f"{op} {reg}, [pc, #{spot - at - 8}]"
                    if spot - at - 8 > 4095:
                        raise ValueError(f"line {n}: literal pool out of reach, add .pool")
                elif m := BRANCH.fullmatch(text):
                    line = f"{m[1]} #{value(m[2], names):#x}"
                elif m := re.fullmatch(r"(ldr\w*)\s+(\w+)\s*,\s*([A-Za-z_]\w*)", text):     # ldr rX, label
                    line = f"{m[1]} {m[2]}, [pc, #{names[m[3]] - at - 8}]"
                else:
                    line = re.sub(r"#([A-Za-z_]\w*)", lambda m: f"#{names[m[1]]}", text)
                try:
                    raw = bytes(ks.asm(line, at)[0])
                except (KsError, TypeError) as e:
                    raise ValueError(f"line {n}: {line}: {e}") from None
                if len(raw) != 4:
                    raise ValueError(f"line {n}: {line} took {len(raw)} bytes")
            code[o:o + len(raw)] = raw
        if end and stop > end:
            raise ValueError(f"{name}: {stop - end} bytes past {end:#x}")
        out.append(Section(name, start, end, bytes(code)))
    spans = sorted((s.org, s.org + len(s.code), s.name) for s in out)
    for a, b in zip(spans, spans[1:]):
        if a[1] > b[0]:
            raise ValueError(f"{a[2]} runs into {b[2]}")
    return out, names
