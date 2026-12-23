"""Translation batches (docs/translator-brief.md): split untranslated text, check translator output, merge it back.

    python -X utf8 tools/batches.py split [GLOB ..] [--size 3500]   work/tl/bNNN.tsv and build/terms_bNNN.txt for
                                                          untranslated JP; GLOB: only these files under script/
    python -X utf8 tools/batches.py check [bNNN ...] [--overflow-out FILE]   a batch's output; with no batch, all
                                                          shipped English; FILE: only the lines over their box, for
                                                          a fit agent to shorten and `fix` to apply
    python -X utf8 tools/batches.py merge bNNN ... [--overwrite]   check, then write the English into script/
    python -X utf8 tools/batches.py fix FILE [--dry] [--since PAIRS]   review fixes, id<TAB>English rows from any
                                                          batches: check, then overwrite (--dry: check only); --since:
                                                          skip and list rows whose English changed after that pairs file
                                                          (default: the work/review/ one FILE is named after, as
                                                          fix_b012.tsv for b012.txt; `--since none` turns it off)
    python -X utf8 tools/batches.py lint                  whole script: check, and every JP line has English or a
                                                          script/keep_jp.txt line "id reason" (the one-command check)
    python -X utf8 tools/batches.py pairs bNNN ... --out FILE [--lang2 FIELD]   reviewer pairs file, +-2 context lines;
                                                          --lang2 also lists each entry's FIELD (the existing translation)
    python -X utf8 tools/batches.py chapters [--synopsis docs/synopsis.md] [--out work/qa/story/chapters]
                                                          one story-pass file per chapter, in story order
    python -X utf8 tools/batches.py fit "text" [--id ID]  width per line; --id: that entry's limit and every check
    python -X utf8 tools/batches.py terms                 names and term families in 2+ batches missing from glossary.md

From the skill's assets/batches.py, with this game's text format in the ADAPTER section (tests/test_batches.py).
Batch TSV: id, speaker, box, limit, JP. Output: work/tl/bNNN.out.tsv, id<TAB>English, every id once, same order.
A line break is written \\n. A text that occurs more than once is in one batch only; merge and fix copy its English.
"""
import hashlib
import json
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TL = ROOT / "work/tl"
SCRIPT = ROOT / "script"
GLOSSARY = ROOT / "glossary.md"
MAX_ENTRIES = 150
JAPANESE = re.compile(r"[぀-ヿ一-鿿]")
BLANK = " 　"

# ---- ADAPTER: this game's text format (docs/re/text.md) ----
import script  # noqa: E402
import textfit  # noqa: E402
import textgroups  # noqa: E402
import textlayout  # noqa: E402

TOKEN = re.compile(r"\$[A-Za-z]|\[[^\]\n]*\]|#[A-Z_]+")  # window codes, battle codes, script codes
FREE = {"[nl]", "[05]", "[06]"}
VARIABLE = r"(?:\$[A-Za-z]|\[[^\]]*\]|#[A-Z_]+|%d)"
PRINTF = re.compile(r"%[-+ 0#]*\d*(?:\.\d+)?[cdiouxXeEfgGs]")
HONORIFICS = {"さん": "-san", "ちゃん": "-chan", "くん": "-kun", "君": "-kun", "様": "-sama", "さま": "-sama"}
NEWLINE = "\\n"
PADS = set()
LISTS = {"choice", "drink"}  # one choice per line
SYMBOLS = set("♪☆★●○■□◆←→∞×αβγΩ") | set(script.engine.EXTRA)  # drawn full width, but for EXTRA
ENTRIES = "entries"
WANTS = re.compile("[ぁ-んァ-ヶ一-鿿々Ａ-Ｚａ-ｚ０-９「」『』！？、。・％～]")  # Japanese, or full-width Latin to make narrow
LABEL = re.compile(r"(?:^|\\n|\$[kd])[\s　]*([^「\s　$\\。！？…]{1,14})「")  # "name「" at the start of a line
# tables whose English is binding wherever their Japanese appears: every name of three characters or more
TABLES = ("mon_name", "h_item_name", "t_item_name", "places", "appliname")
TERM_OK = ROOT / "script/term_ok.txt"  # "id<TAB>JP term<TAB>reason": a table name that is an ordinary word there

_state = {}


def flat(text):
    return text.replace("\n", NEWLINE)


def docs():
    """(path, doc, entries) per script file, line breaks written as \\n; merge writes the entries back."""
    for path in sorted(SCRIPT.rglob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for e in doc[ENTRIES]:
            e["jp"], e["en"] = flat(e["jp"]), flat(e["en"])
        yield path, doc, doc[ENTRIES]


def write_doc(path, doc):
    raw = {**doc, ENTRIES: [{**e, "jp": e["jp"].replace(NEWLINE, "\n"), "en": e["en"].replace(NEWLINE, "\n")}
                            for e in doc[ENTRIES]]}
    path.write_text(json.dumps(raw, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def state():
    """Boxes of every string, and which strings are copies: {"groups", "first": {id: first id with this text}, "twins"}."""
    if not _state:
        raw = script.load()
        groups, first, twins, seen = textgroups.groups(raw), {}, {}, {}
        for name in sorted(raw):
            for e in raw[name][ENTRIES]:
                kind = name.split("/")[0] if "/" in name else name + " ".join(groups[e["id"]])
                head = first[e["id"]] = seen.setdefault((kind, e["jp"]), e["id"])
                twins.setdefault(head, []).append(e["id"])
        _state.update(groups=groups, first=first, twins=twins, box=textfit.boxes())
    return _state


def boxes_of(entry):
    return state()["groups"][entry["id"]]


def is_copy(entry):
    return state()["first"][entry["id"]] != entry["id"]


def with_copies(new):
    """{id: English} with the other strings of the same Japanese; an id given by name wins."""
    return {**{t: en for i, en in new.items() for t in state()["twins"].get(i, ())}, **new}


def wants_english(entry):
    return bool(boxes_of(entry)) and bool(WANTS.search(TOKEN.sub("", entry["jp"])))


def needs_english(entry):
    """No box (textgroups left it out) is no excuse for Japanese letters: those need a line in script/keep_jp.txt."""
    return not entry["en"] and (wants_english(entry) or not boxes_of(entry) and bool(JAPANESE.search(entry["jp"])))


def group_of(entry):
    return entry["id"]


def entry_key(entry):
    return entry["id"]


def speaker_of(entry):
    m = LABEL.search(entry["jp"])
    return m[1] if m else ""


def limit_label(entry):
    """What the box holds; nothing for dialogue, which wraps by itself."""
    out, box = [], state()["box"]
    for g in boxes_of(entry):
        if g not in ("message", "banner") or entry["id"].startswith("arm9:") and g == "message":
            out.append(f"{box[g][0]}px x{box[g][1]}")
    if entry["id"].startswith("arm9:") and (most := script.SAVED.get(int(entry["id"][5:], 16))):
        out.append(f"{most} bytes")
    return ", ".join(out)


def lines(en):
    return en.split(NEWLINE)


def width(line, entry=None):
    return textlayout.width(line)


def width_problems(entry, en):
    """tools/textfit.py's verdict: px, lines, bytes, the order of battle codes and formats."""
    raw = lambda s: s.replace(NEWLINE, "\n")  # noqa: E731
    try:
        return textfit.problems(entry["id"], boxes_of(entry), raw(entry["jp"]), raw(en), state()["box"])
    except (KeyError, UnicodeEncodeError, ValueError) as e:
        return [f"can't be measured: {e!r}"]


def tokens(text):
    """Codes that must match: in battle messages each one, elsewhere which values are shown."""
    found = [t for t in TOKEN.findall(text) if not free(t) and t not in ("$k", "$d")]
    return Counter(found if "[" in "".join(found) else set(found))


def format_problems(entry, en):
    """Stops, page clears, breaks and speaker labels against the Japanese."""
    jp, out = entry["jp"].replace("＄ｋ", "$k"), []  # mistyped in the original (d12ohro00:36)
    stops = [re.findall(r"\$[kd]", t) for t in (jp, en)]
    if stops[0] != stops[1]:
        out.append(f"$k/$d differ: JP {''.join(stops[0])} EN {''.join(stops[1])}")
    for side, has in (("start", str.startswith), ("end", str.endswith)):
        if side == "end" and entry["id"] in seams():
            if not has(en, NEWLINE):
                out.append("another message follows in the same box (tools/joins.py): end it with \\n")
        elif has(jp, NEWLINE) != has(en, NEWLINE):
            out.append(f"line break at the {side}: JP {has(jp, NEWLINE)} EN {has(en, NEWLINE)}")
    if re.search(r"\$k(?=[^\s\\$.!?,])", en):
        out.append("text runs on right after $k: put \\n (or a space) there")
    if "message" in boxes_of(entry):
        for part in re.split(r"\$[kd]", en):
            if re.search(r"\w,?\\n[a-z]", part.strip()):
                out.append("line break in the middle of a sentence (the window wraps by itself)")
                break
    want = Counter(tuple(names()[j]) for j in LABEL.findall(jp) if j in names())  # by English: レオーに is Leoni mistyped
    for ens, n in want.items():
        got = sum(len(re.findall(rf"(?:^|\\n|\$[kd]) *{re.escape(name)}: ", en)) for name in ens)
        if got != n:
            out.append(f"speaker label '{ens[0]}: ' {got} times, JP {n}")
    if re.search(r"\$[phP]さん", jp) and not re.search(r"\$[phP]-san", en):
        out.append("honorific: write $h-san / $p-san / $P-san")
    return out


@lru_cache(None)
def seams():
    path = SCRIPT / "seams.txt"
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    return {ln for ln in lines if ln and not ln.startswith("#")}


def names():
    """{JP form: [English]} of the glossary's Characters table, for speaker labels."""
    if "names" not in _state:
        section, got = "", {}
        for line in GLOSSARY.read_text(encoding="utf-8").splitlines():
            section = line[3:].strip() if line.startswith("## ") else section
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if section.startswith("Characters") and line.startswith("|") and len(cells) > 1 and cells[0] != "JP":
                got.update({j.strip(): [x.strip() for x in cells[1].split("/")] for j in cells[0].split("/")})
        _state["names"] = got
    return _state["names"]


def table_terms(new=None):
    """[(JP forms, EN forms, avoid)] of the translated name tables; `new` {id: English} are names about to be changed."""
    return [([e["jp"]], [(new or {}).get(e["id"], e["en"])], []) for path, _, entries in docs() if path.stem in TABLES
            for e in entries if e["en"] and len(e["jp"]) > 2]


def term_ok():
    """The waivers: script/term_ok.txt, and work/tl/bNNN.termok.tsv of batches still in work (merge moves those over)."""
    s = state()
    if "ok" not in s:
        rows = [r for p in (TERM_OK, *sorted(TL.glob("b*.termok.tsv"))) if p.exists() for r in read_tsv(p)]
        s["ok"] = {(twin, r[1]) for r in rows if len(r) > 1 and r[0] in s["first"] for twin in s["twins"][s["first"][r[0]]]}
    return s["ok"]


def keep_waivers(batch):
    """A merged batch's waivers move to script/term_ok.txt, which is in git."""
    path = TL / f"{batch}.termok.tsv"
    if path.exists():
        old = TERM_OK.read_text(encoding="utf-8") if TERM_OK.exists() else ""
        new = [r for r in path.read_text(encoding="utf-8").splitlines() if r.strip() and r not in old.splitlines()]
        TERM_OK.write_text(old + "".join(r + "\n" for r in new), encoding="utf-8", newline="\n")


def story(synopsis):
    """[(chapter, [entries])]: each `## heading` of the synopsis with a `scripts: GLOB ..` line, globs under script/."""
    files = {p.relative_to(SCRIPT).as_posix(): entries for p, _, entries in docs()}
    out = []
    for line in synopsis.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            out.append((line[3:].strip(), []))
        elif out and line.lower().startswith("scripts:"):
            for g in line.split(":", 1)[1].split():
                for name in sorted(files):
                    if Path(name).match(g):
                        out[-1][1].extend(files[name])
    return [c for c in out if c[1]]


def encodable(char):
    return " " <= char <= "~" or char in SYMBOLS
# ---- end of ADAPTER ----


def kind(char):
    if "぀" <= char <= "ゟ":
        return "hiragana"
    if "゠" <= char <= "ヿ":
        return "katakana"
    if "一" <= char <= "鿿" or char == "々":
        return "kanji"
    return "other"


def terms_in(jp, terms):
    """The JP forms of terms that occur as a whole kana or kanji run (ミン isn't in タイミング, くも isn't in ぼくも) and
    not only inside a longer term (ナパーム in ナパーム弾)."""
    spans = []
    for term in {j for jps, _, _ in terms for j in jps if j and j in jp}:
        for m in re.finditer(re.escape(term), jp):
            a, b = m.span()
            if (a == 0 or kind(jp[a - 1]) != kind(term[0])) and (b == len(jp) or kind(jp[b]) != kind(term[-1])):
                spans.append((a, b, term))
    return {t for a, b, t in spans if not any(c <= a and b <= d and d - c > b - a for c, d, _ in spans)}


def glossary(new=None):
    """[(JP forms, EN forms, avoid forms)] from glossary.md's | JP | EN | max | notes | Avoid | tables. The
    "## Phrasing (from play)" table (| Avoid | Prefer | why | from |, humanqa.py rule) gives ([], [prefer], avoid):
    no JP form, so its Avoid applies to every line."""
    rows = []
    if not GLOSSARY.exists():
        return rows
    phrasing = False
    for line in GLOSSARY.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            phrasing = line.strip() == "## Phrasing (from play)"
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if phrasing:
            if line.startswith("|") and cells[0] not in ("Avoid", "") and not set(cells[0]) <= set("-: "):
                rows.append(([], [cells[1]] if len(cells) > 1 and cells[1] else [],
                             [x.strip() for x in cells[0].split("/") if x.strip()]))
            continue
        if line.startswith("|") and len(cells) >= 2 and cells[0] not in ("JP", "") and not set(cells[0]) <= set("-: "):
            # commas too: "Bran, Plann" read as one form never matched, so the Avoid check passed silently
            avoid = [x.strip() for x in re.split(r"[/,]", cells[4]) if x.strip()] if len(cells) > 4 else []
            rows.append(([x.strip() for x in cells[0].split("/")], [x.strip() for x in cells[1].split("/")], avoid))
    ruled = {j for jps, _, _ in rows for j in jps}
    return rows + [r for r in table_terms(new) if r[0][0] not in ruled]


def problems(entry, en, terms):
    """Every rule, on one line of English."""
    jp = entry["jp"]
    if not en.strip():
        return ["empty English"] if TOKEN.sub("", jp).strip(BLANK) else []  # blank padding stays blank
    out = []
    plain = TOKEN.sub("", en)
    if JAPANESE.search(plain):
        out.append("Japanese left in the English")
    if bad := sorted({c for c in plain if not encodable(c) and c != "\n" and not JAPANESE.match(c)}):
        out.append(f"unencodable characters {bad}")
    padded = [TOKEN.sub(lambda m: " " if m[0] in PADS else m[0], t) for t in (jp, en)]
    # PADS count only as leading: a centring pad code; trailing pads of a fixed-width field are the build's job
    for side, cut, (j, e) in (("leading", str.lstrip, padded), ("trailing", str.rstrip, (jp, en))):
        if cut(j, BLANK) != j and cut(e, BLANK) == e:  # a pad the layout needs was lost; an added one centres
            out.append(f"{side} blank differs from the JP")
    if re.search(r"\\u[0-9a-fA-F]{4}", en) or "\t" in en:
        out.append("escape sequence or tab in the English")
    # beet: descs padded with spaces to a measured wrap of 36 split words in a box that wraps at 38
    if re.search(r" {3,}", plain.strip(BLANK)) and not re.search(f"[{BLANK}]{{2,}}", jp):
        out.append("run of spaces inside the English (padding to force a wrap? use the line-break code)")
    want, have = tokens(jp), tokens(en)
    if entry["id"] in textfit.NO_ITEM:
        del want["$i"]
    if want != have:
        out.append(f"control codes differ: JP {dict(want)} EN {dict(have)}")
    out += format_problems(entry, en)
    # only where the JP has conversions: elsewhere an English "100%" is plain text (guardian, printed by shot)
    if (fmt := [c[-1] for c in PRINTF.findall(jp)]) and fmt != [c[-1] for c in PRINTF.findall(en)]:
        out.append(f"printf conversions differ: JP {fmt} EN {[c[-1] for c in PRINTF.findall(en)]}")
    if re.search(VARIABLE + r"(st|nd|rd|th)\b", en):
        out.append('ordinal suffix after a variable (write "No. [var]")')
    jp_plain = TOKEN.sub("", jp).replace(NEWLINE, "\n")
    en_terms = " ".join(TOKEN.sub(lambda m: " " if m[0] in ("$k", "$d") or free(m[0]) else m[0], en)
                        .replace(NEWLINE, " ").split()).lower()
    found = terms_in(jp_plain, terms)
    for jps, ens, avoid in terms:
        hit = any(j in found and (entry["id"], j) not in term_ok() for j in jps)
        if hit and not any(" ".join(e.split()).lower() in en_terms for e in ens):
            out.append(f"glossary: {jps[0]} -> {ens[0]}")
        # only where the JP names the term: "Gang" the English word is no misspelt Gangr (gloria-union-en)
        if not jps:  # a Phrasing rule from play: any case, phrases that start or end in punctuation too
            out += [f"phrasing Avoid: {a}" + (f" (prefer {ens[0]})" if ens else "") for a in avoid
                    if re.search(rf"(?<!\w){re.escape(a)}(?!\w)", en, re.I)]
            continue
        out += [f"glossary Avoid: {a}" for a in avoid if (hit or not any(jps)) and re.search(rf"\b{re.escape(a)}\b", en)]
    # only right after a glossary name: お疲れさん, みなさん, 許さん are no honorifics (52 false hits on guardian);
    # a glossary row for name + honorific (a title: 海賊王様 | Pirate King) rules that pair itself
    # job words (用心棒さん, ハンターさん) are no names either: "Mr. Hunter", "our bodyguard"; term_ok.txt waives id + さん
    all_terms = [j for jps, _, _ in terms for j in jps]
    for jp_form, en_form in HONORIFICS.items():
        if any(n + jp_form in jp_plain and n + jp_form not in all_terms for n in names()) \
                and en_form.lower() not in en.lower() and (entry["id"], jp_form) not in term_ok():
            out.append(f"honorific {jp_form} needs {en_form}")
    if LISTS & set(boxes_of(entry)) and len(lines(en)) != len(lines(jp)):  # a reflow joined records: blank rows in game
        out.append(f"list has {len(lines(en))} lines, JP {len(lines(jp))}")
    return out + width_problems(entry, en)  # no check for a short last line: the game or the build wraps


def free(token):
    return token == NEWLINE or token in FREE or token in PADS or any(f.endswith(":") and token.startswith(f) for f in FREE)


def index():
    result = {}
    for _, _, entries in docs():
        for e in entries:
            key = entry_key(e)
            if key in result:
                raise ValueError(f"duplicate batch key {key!r}: repeated within one file: supply a unique addr or adapt entry_key")
            result[key] = e
    return result


def read_tsv(path):
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def existing():
    return sorted(TL.glob("b[0-9][0-9][0-9].tsv"))


def split(size, only=()):
    """Numbers on from the last batch and leaves out ids already batched, so a repeat run can't duplicate work. A text that
    occurs more than once is batched once, where it comes first; merge copies the English to the others."""
    index()  # reject ambiguous ids before writing any batches
    TL.mkdir(parents=True, exist_ok=True)
    (ROOT / "build").mkdir(exist_ok=True)
    taken = {r[0] for p in existing() for r in read_tsv(p)}
    n = max((int(p.stem[1:]) for p in existing()), default=0)
    groups = {}
    for path, _, entries in docs():
        if only and not any(path.relative_to(SCRIPT).match(g) for g in only):
            continue
        for e in entries:
            if needs_english(e) and not is_copy(e) and entry_key(e) not in taken:
                groups.setdefault(group_of(e), []).append(e)
    batches, cur, chars = [], [], 0
    for group in groups.values():
        c = sum(len(TOKEN.sub("", e["jp"])) for e in group)
        if cur and (chars + c > size or len(cur) + len(group) > MAX_ENTRIES):
            batches.append(cur)
            cur, chars = [], 0
        cur += group
        chars += c
    if cur:
        batches.append(cur)
    terms = glossary()
    for batch in batches:
        n += 1
        name = f"b{n:03d}"
        path = TL / f"{name}.tsv"
        if path.exists():
            sys.exit(f"{path} already exists")
        rows = [f"{entry_key(e)}\t{speaker_of(e)}\t{' '.join(boxes_of(e))}\t{limit_label(e)}\t{e['jp']}" for e in batch]
        path.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
        found = set().union(*(terms_in(TOKEN.sub("", e["jp"]).replace(NEWLINE, "\n"), terms) for e in batch))
        used = [(j, ens[0]) for jpl, ens, _ in terms for j in jpl if j in found]
        # the user's phrasing rulings (glossary Phrasing table): every batch, checked by check
        never = [f"never write\t{a}" + (f"  (write: {ens[0]})" if ens else "") for jpl, ens, av in terms if not jpl
                 for a in av]
        (ROOT / f"build/terms_{name}.txt").write_text("".join(f"{j}\t{e}\n" for j, e in used)
                                                      + "".join(f"{x}\n" for x in never)
                                                      or "(no glossary terms in this batch)\n", encoding="utf-8", newline="\n")
    print(f"{len(batches)} new batches in {TL}, {len(taken)} ids already batched")


def read_out(batch):
    """[(id, English)] from bNNN.out.tsv, else bNNN.out.json ({"id": "English"}); [] when neither exists."""
    tsv, js = TL / f"{batch}.out.tsv", TL / f"{batch}.out.json"
    if tsv.exists():
        return [(r[0], "\t".join(r[1:])) for r in read_tsv(tsv)]
    if not js.exists():
        return []
    rows = list(json.loads(js.read_text(encoding="utf-8")).items())
    if bad := [k for k, v in rows if not isinstance(v, str)]:
        sys.exit(f"{js}: values must be strings: {bad[:8]}")
    return rows


def check_batch(batch, entries, terms):
    want = [r[0] for r in read_tsv(TL / f"{batch}.tsv")]
    rows = read_out(batch)
    bad = []
    if [r[0] for r in rows] != want:
        got = [r[0] for r in rows]
        dup = sorted(i for i, c in Counter(got).items() if c > 1)
        bad.append(f"ids differ: missing {sorted(set(want) - set(got))[:8]} extra {sorted(set(got) - set(want))[:8]} "
                   f"duplicate {dup[:8]} (order must match too)")
    for eid, en in with_copies(dict(rows)).items():
        if eid in entries:
            bad += [f"{eid}: {p}: {en!r}" for p in problems(entries[eid], en, terms)]
    return bad, dict(rows)


def merge(new, overwrite):
    """Refuses to replace different English unless told to, before anything is written. Copies get the same English."""
    new = with_copies(new)
    if not overwrite:
        for _, _, entries in docs():
            for e in entries:
                if entry_key(e) in new and e.get("en") and e["en"] != new[entry_key(e)]:
                    sys.exit(f"{e['id']} would lose {e['en']!r}: pass --overwrite if that is meant")
    changed = 0
    for path, doc, entries in docs():
        touched = False
        for e in entries:
            if entry_key(e) in new and e.get("en") != new[entry_key(e)]:
                e["en"] = new[entry_key(e)]
                touched = True
                changed += 1
        if touched:
            write_doc(path, doc)
    print(f"merged: {changed} entries changed")


def check_all(entries, terms, strict):
    """All shipped English; strict (lint) also fails JP with no English unless script/keep_jp.txt lists it."""
    bad = [f"{i}: {p}: {e['en']!r}" for i, e in entries.items() if e.get("en") for p in problems(e, e["en"], terms)]
    if strict:
        path = SCRIPT / "keep_jp.txt"
        rows = [line.split(None, 1) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
        keep = {r[0] for r in rows if r and not r[0].startswith("#")}
        bad += [f"keep_jp.txt: {r[0]}: no reason" for r in rows if len(r) == 1 and not r[0].startswith("#")]
        bad += [f"{i}: no English (if meant, add `{i} <reason>` to script/keep_jp.txt)" for i, e in entries.items()
                if needs_english(e) and i not in keep and e["id"] not in keep]
    print(f"{len(entries)} entries, {len(bad)} problems")
    print("\n".join(bad[:200]))
    return 1 if bad else 0


def overflow(path, rows, entries):
    """id, limit, problem, JP, English for each line over its box: the fit agent's whole input, nothing that fits."""
    out = [f"{i}\t{limit_label(entries[i])}\t{'; '.join(w)}\t{entries[i]['jp']}\t{en}" for i, en in rows
           if i in entries and en and (w := width_problems(entries[i], en))]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(r + "\n" for r in out), encoding="utf-8", newline="\n")
    print(f"{len(out)} lines over their box to {path}")


def digest(en):
    return hashlib.sha1(en.encode("utf-8")).hexdigest()[:10]


def stale(rows, since):
    """Rows whose English changed after the pairs file `since` was written (script first, else the batch output it
    showed), and the fresh rest; a row the pairs file didn't cover counts as fresh."""
    seen = dict(r[:2] for r in read_tsv(ROOT / f"{since}.hashes"))
    now = {k: v for p in existing() for k, v in read_out(p.stem)}
    now.update((k, e["en"]) for k, e in index().items() if e.get("en"))
    old = [r for r in rows if r[0] in seen and now.get(r[0], "") != r[1] and digest(now.get(r[0], "")) != seen[r[0]]]
    return old, [r for r in rows if r not in old]


def reviewed(name):
    """The pairs file a fix file's name points to (fix_b012.tsv -> work/review/b012.txt), or None: story, polish and
    term fixes come from no pairs file and are never held back."""
    stems = [p.name[:-len(".txt.hashes")] for p in (ROOT / "work/review").glob("*.txt.hashes")]
    hits = [s for s in stems if re.search(rf"(?<![A-Za-z0-9]){re.escape(s)}(?![A-Za-z0-9-])", Path(name).stem)]
    return f"work/review/{max(hits, key=len)}.txt" if hits else None


def pairs(names, out, lang2=None):
    """Reviewer pairs file: `>> id | JP` / EN for each batch entry, neighbours within 2 lines as context."""
    want, new = set(), {}
    for b in names:
        want |= {r[0] for r in read_tsv(TL / f"{b}.tsv")}
        new.update(with_copies(dict(read_out(b))))
    text, entries_by_key = [], {}
    for path, _, entries in docs():
        keys = [entry_key(e) for e in entries]
        entries_by_key.update((k, e.get("en", "")) for k, e in zip(keys, entries))
        show = sorted({j for n, k in enumerate(keys) if k in want for j in range(max(0, n - 2), min(len(keys), n + 3))})
        if show:
            text.append(f"## {path.relative_to(SCRIPT).as_posix()}")
        for j, n in enumerate(show):
            if j and n != show[j - 1] + 1:
                text.append("   ...")
            e, k = entries[n], keys[n]
            text.append(f"{'>>' if k in want else '  '} {k} | {e['jp']}")
            text.append(f"   {new.get(k, e.get('en', ''))}")
            if lang2:
                text.append(f"   [{lang2}] {e.get(lang2, '')}")
    text.append(f"## END - {len(want)} entries")  # reviewers stop after one Read pass; this tells them they did
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    # the English each reviewed line had, so `fix --since` won't put a fix over a line edited after the review
    shown = {k: new.get(k, entries_by_key.get(k, "")) for k in want}
    (out.parent / f"{out.name}.hashes").write_text("".join(f"{k}\t{digest(v)}\n" for k, v in sorted(shown.items())),
                                                   encoding="utf-8", newline="\n")
    print(f"{len(want)} entries to {out}")
    return 0


def chapters(synopsis, out):
    """One file per chapter for the story pass, `>> id | speaker | JP` / EN in story order (story() maps them)."""
    out.mkdir(parents=True, exist_ok=True)
    placed, written, told = set(), set(), set()
    for n, (name, entries) in enumerate(story(synopsis), 1):
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "chapter"
        path = out / f"{n:02d}_{slug}.txt"
        rows = []
        for e in entries:  # a text that occurs again (shops, inns) is read once, unless its English differs
            if wants_english(e) and (state()["first"][e["id"]], e["en"]) not in told:
                told.add((state()["first"][e["id"]], e["en"]))
                rows.append(f">> {entry_key(e)} | {speaker_of(e)} | {e['jp']}\n   {e['en']}\n")
        path.write_text("".join(rows) + f"## END - {len(rows)} entries\n", encoding="utf-8", newline="\n")
        placed |= {entry_key(e) for e in entries}
        written.add(path.name)
    lost = [k for k, e in index().items() if wants_english(e) and k not in placed]
    stray = sorted(p.name for p in out.glob("*.txt") if p.name not in written)
    print(f"{len(written)} chapters in {out}")
    if stray:
        print(f"warning: old chapter files not written this run: {stray[:8]}")
    if lost:
        print(f"{len(lost)} entries in no chapter (add `scripts:` globs to {synopsis}): {lost[:8]}")
    return 1 if lost or not written else 0


def fit(text, key=None):
    """Dry run for translators: width per line; with key, that entry's limit and every check, as check would see it."""
    for line in lines(text):
        print(f"{width(line):5} px  {line}")
    if not key:
        return 0
    entry = index().get(key) or sys.exit(f"no entry {key!r}")
    bad = problems(entry, text, glossary())
    print(f"limit {limit_label(entry) or 'none'}: " + ("; ".join(bad) or "OK"))
    return 1 if bad else 0


def terms():
    """Katakana runs, 『』/「」 names and 弱/中/強, 小/中/大 families in 2+ batches that glossary.md lacks."""
    known = {j for jps, _, _ in glossary() for j in jps}
    seen, tiers = {}, {}
    for p in existing():
        jp = "\n".join(r[-1] for r in read_tsv(p))
        found = {t.strip("・") for t in re.findall(r"[ァ-ヺ][ァ-ヺー・]{2,}", jp)}
        found |= {a or b for a, b in re.findall(r"『([^』\n]{1,12})』|「([^」。、！？…\n]{1,12})」", jp)}
        for t in found - known:
            seen.setdefault(t, set()).add(p.stem)
        for stem, tier in re.findall(r"([ァ-ヺー]{2,}|[一-鿿]{2,})([弱中強小大])", jp):
            tiers.setdefault(stem, {}).setdefault(tier, set()).add(p.stem)
    for stem, by in tiers.items():
        for family in ("弱中強", "小中大"):
            got = [t for t in family if t in by]
            if len(got) > 1 and not any(stem in j for j in known):
                seen[f"{stem}{'/'.join(got)}"] = set().union(*(by[t] for t in got))
    rows = sorted(((len(b), t, sorted(b)) for t, b in seen.items() if len(b) > 1), key=lambda r: (-r[0], r[1]))
    for n, t, b in rows:
        print(f"{t}\t{n} batches\t{' '.join(b[:6])}")
    print(f"{len(rows)} terms in 2+ batches missing from {GLOSSARY.name}")
    return 0


def opt(args, flag, default=None):
    """The value after flag; both leave args."""
    if flag not in args:
        return default
    i = args.index(flag)
    value = args[i + 1]
    del args[i:i + 2]
    return value


def main(argv):
    if "-h" in argv or "--help" in argv:  # also `batches.py split --help`: never run a subcommand by accident
        print(__doc__)
        return 0
    if not argv:
        sys.exit(__doc__)
    cmd, args = argv[0], list(argv[1:])
    if cmd == "split":
        size = int(opt(args, "--size", 3500))
        return split(size, args)
    if cmd == "terms":
        return terms()
    if cmd == "fit":
        key = opt(args, "--id")
        return fit(" ".join(args), key)
    if cmd == "chapters":
        return chapters(ROOT / opt(args, "--synopsis", "docs/synopsis.md"), ROOT / opt(args, "--out", "work/qa/story/chapters"))
    if cmd == "pairs":
        out, lang2 = opt(args, "--out"), opt(args, "--lang2")
        if not out or not args:
            sys.exit(__doc__)
        return pairs(args, ROOT / out, lang2)
    if cmd == "fix":  # a reviewer's corrections across batches: merge takes only whole batches
        dry, since = "--dry" in args, opt(args, "--since")
        names = [a for a in args if a != "--dry"]
        if len(names) != 1:
            sys.exit(__doc__)
        rows = [(r[0], "\t".join(r[1:])) for r in read_tsv(ROOT / names[0])]
        since = since or reviewed(names[0])
        if since and since != "none":
            old, rows = stale(rows, since)
            if old:
                print(f"{len(old)} rows skipped, English changed since {since} was reviewed (review them again; "
                      "--since none writes them anyway):")
                print("\n".join(f"  {i}" for i, _ in old))
        entries, terms_ = index(), glossary(dict(rows))
        bad = [f"{i}: {p}: {en!r}" for i, en in rows
               for p in (problems(entries[i], en, terms_) if i in entries else ["unknown id"])]
        print(f"{names[0]}: " + ("OK" if not bad else f"{len(bad)} problems"))
        for line in bad:
            print("  " + line)
        if not bad and not dry:
            merge(dict(rows), True)
        return 1 if bad else 0
    overwrite = "--overwrite" in args
    over = opt(args, "--overflow-out")
    names = [a for a in args if a != "--overwrite"]
    entries, terms_ = index(), glossary()
    if over:
        overflow(ROOT / over, [r for b in names for r in read_out(b)] if names else
                 [(i, e.get("en", "")) for i, e in entries.items()], entries)
    if cmd == "lint" or cmd == "check" and not names:
        return check_all(entries, terms_, cmd == "lint")
    if cmd not in ("check", "merge") or not names:
        sys.exit(__doc__)
    failed = 0
    for batch in names:
        bad, rows = check_batch(batch, entries, terms_)
        failed += bool(bad)
        print(f"{batch}: " + ("OK" if not bad else f"{len(bad)} problems"))
        for line in bad:
            print("  " + line)
        if cmd == "merge" and not bad:
            merge(rows, overwrite)
            keep_waivers(batch)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
