"""release.py: build, gate and package one release (the skill's references/pipeline.md, Release). Never publishes.

  python -X utf8 tools/release.py --version 1.0 [--force]

1. builds the ROM and keeps a copy of it, so that the steps below can't change what is released;
2. runs every gate, those that don't need each other side by side, and at the same time encodes the patch:
     tests     tools/check.py: tests, text lint, widths, pictures
     debug_off tools/romcheck.py: nothing in the ROM differs from the dump but text, pictures, font and the engine (so no debug tool)
     jp_left   tools/jpleft.py: no Japanese left but docs/jp_kept.tsv
     boxes     tools/boxcheck.py: every text box measured in the game
     qa        tools/qa.py check: smoke test, every string shown, every screen toured and passed for this very build
     story     tools/translated.py: every line and picture reviewed, no chapter changed since
     manifests qa_gate.py on every work/qa/**/manifest.tsv, each naming the released build
     bugs      docs/polish.md and docs/bugs.md have no open line
     readme    README.md and docs/patch/README.md are filled in
3. applies the patch to a clean dump and compares, and checks that it carries no original data (patchaudit.py);
4. release/MetalSaga_SeasonOfSteel_EN_vX.Y.zip: the patch and its README. The playable ROM stays in build/.
From the skill's assets/release.py. About 3 minutes. Exit 1 at the first part that fails, with all its failures listed.
"""
import argparse
import filecmp
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
GAME = "MetalSaga_SeasonOfSteel_EN"
ORIGINAL = ROOT / "rom/Metal Saga - Hagane no Kisetsu (Japan).nds"
BUILT = ROOT / "build/metalsaga_en.nds"
ZIP_README = ROOT / "docs/patch/README.md"      # {VERSION}, {BASE} and {PATCHED} are filled in for the zip
MAX_CARRY_MB = 16
OUT = ROOT / "release"
# Side by side. qa.py builds the ROM again, over BUILT, so whatever reads the ROM gets the copy.
GATES = {"tests": ["tools/check.py"], "debug_off": ["tools/romcheck.py", "{copy}"], "jp_left": ["tools/jpleft.py", "{copy}"],
         "boxes": ["tools/boxcheck.py"], "qa": ["tools/qa.py", "check"], "story": ["tools/translated.py"]}


def ran(cmd):
    """None, or what went wrong."""
    r = subprocess.run([str(c) for c in cmd], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return None if r.returncode == 0 else f"exit {r.returncode}\n{(r.stdout + r.stderr).strip()[-2500:]}"


def sums(path):
    data = Path(path).read_bytes()
    return f"{len(data):,} bytes, CRC32 {zlib.crc32(data):08X}, SHA-1 {hashlib.sha1(data).hexdigest()}"


def manifests():
    found = sorted((ROOT / "work/qa").rglob("manifest.tsv"))
    if not found:
        return "no work/qa/**/manifest.tsv"
    for m in found:
        named = m.with_name("manifest.tsv.build")
        if named.exists():
            rom = (m.parent / named.read_text("utf-8").strip().split("\t")[-1]).resolve()
            if rom != BUILT.resolve():
                return f"{named} names {rom.name}, not the build"
        if err := ran([*PY, f"{SCRIPTS}/qa_gate.py", "check", m, m.parent / "verdicts"]):
            return f"{m.relative_to(ROOT)}: {err}"


def bugs():
    left = [f"{name}: {ln.strip()[:160]}" for name in ("docs/polish.md", "docs/bugs.md")
            for ln in re.findall(r"(?m)^\s*[-*]\s*\[ \].*$", (ROOT / name).read_text("utf-8"))]
    return "\n".join(left) or None


def readme():
    sys.path.insert(0, f"{SCRIPTS}/hooks")
    from guard_bash import PLACEHOLDER
    for path in (ROOT / "README.md", ZIP_README):
        if left := sorted(set(PLACEHOLDER.findall(path.read_text("utf-8")))):
            return f"{path.name} still has placeholders: {left[:8]}"
    text = ZIP_README.read_text("utf-8")
    if left := set(re.findall(r"\{[A-Z][A-Z0-9_]*\}|@[A-Z][A-Z0-9_]*@", text)) - {"{VERSION}", "{BASE}", "{PATCHED}"}:
        return f"{ZIP_README.name}: nothing fills {left}"


def xdelta():
    found = sorted((ROOT / "tools/xdelta3").glob("xdelta3*.exe")) or [shutil.which("xdelta3")]
    if not found[0]:
        sys.exit("no xdelta3: run the skill's fetch_emu.py xdelta3 --version v3.1.0")
    return found[0]


def make_patch(copy, patch):
    want = {ln.split()[0] for ln in (ROOT / "rom.sha1").read_text("utf-8").splitlines() if ln and ln[0] != "#"}
    if hashlib.sha1(ORIGINAL.read_bytes()).hexdigest() not in want:
        return "the dump is not the one rom.sha1 names"
    # -B: match anywhere in the ROM. -C: a finer search than -9's, 5 s. The skill's own setting (chains of 8192) takes minutes on this
    # ROM's long runs of padding for no gain: patchaudit.py below finds the same, no original data in the patch.
    return ran([xdelta(), "-f", "-e", "-9", "-B", ORIGINAL.stat().st_size, "-C", "8,1,4,65536,512,64,1024", "-s", ORIGINAL, copy, patch])


def reapply(copy, patch, tmp):
    clean, out = tmp / "clean.nds", tmp / "out.nds"
    shutil.copy(ORIGINAL, clean)
    if err := ran([xdelta(), "-f", "-d", "-B", clean.stat().st_size, "-s", clean, patch, out]):
        return err
    return None if filecmp.cmp(out, copy, shallow=False) else "the patched dump is not the build"


def make_zip(patch, copy, version):
    text = ZIP_README.read_text("utf-8").replace("{VERSION}", version).replace("{BASE}", sums(ORIGINAL)).replace("{PATCHED}", sums(copy))
    path = OUT / f"{GAME}_v{version}.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(patch, patch.name)
        z.writestr("README.md", text)
    with zipfile.ZipFile(path) as z:
        if z.testzip() or sorted(z.namelist()) != sorted([patch.name, "README.md"]) or z.read(patch.name) != patch.read_bytes():
            return "the zip doesn't read back"
    print(f"release/{path.name}: {path.stat().st_size:,} bytes, {patch.name} + README.md")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", required=True, help="X.Y")
    ap.add_argument("--force", action="store_true", help="overwrite this version's files")
    a = ap.parse_args()
    if not re.fullmatch(r"\d+\.\d+", a.version):
        sys.exit("--version X.Y")
    patch = OUT / f"{GAME}_v{a.version}.xdelta"
    if not a.force and (patch.exists() or patch.with_suffix(".zip").exists()):
        sys.exit(f"{patch.stem} exists already: another --version, or --force")
    OUT.mkdir(exist_ok=True)
    if err := ran([*PY, "tools/build.py"]):
        sys.exit(f"release stopped at build: {err}")
    with tempfile.TemporaryDirectory(dir=OUT) as name:
        tmp = Path(name)
        copy = tmp / BUILT.name
        shutil.copy(BUILT, copy)
        jobs = {n: (lambda c=cmd: ran([*PY, *(str(copy) if x == "{copy}" else x for x in c)])) for n, cmd in GATES.items()}
        jobs |= {"bugs": bugs, "readme": readme, "patch": lambda: make_patch(copy, tmp / patch.name)}
        failed = []

        def timed(job):
            start = time.time()
            return job(), time.time() - start
        with ThreadPoolExecutor(len(jobs)) as pool:
            for n, run in {n: pool.submit(timed, job) for n, job in jobs.items()}.items():
                err, took = run.result()
                print(f"== {n}: {'FAILED' if err else 'ok'} ({took:.0f} s){f': {err}' if err else ''}", flush=True)
                failed += [n] if err else []
        after = {"manifests": manifests, "same build": lambda: None if filecmp.cmp(copy, BUILT, shallow=False) else "the ROM changed meanwhile"}
        if "patch" not in failed:
            after |= {"re-apply": lambda: reapply(copy, tmp / patch.name, tmp),
                      "audit": lambda: ran([*PY, f"{SCRIPTS}/patchaudit.py", ORIGINAL, tmp / patch.name, "--built", copy,
                                            "--max-carry", MAX_CARRY_MB, "--xdelta", xdelta()])}
        for n, job in after.items():            # manifests: only once `story` and `qa` have written theirs
            err = job()
            print(f"== {n}: {'FAILED: ' + err if err else 'ok'}", flush=True)
            failed += [n] if err else []
        if failed:
            sys.exit("release stopped: " + ", ".join(failed))
        shutil.move(tmp / patch.name, patch)
        if err := make_zip(patch, copy, a.version):
            sys.exit(f"release stopped at zip: {err}")
        print("dump:   ", sums(ORIGINAL))
        print("patched:", sums(copy))


if __name__ == "__main__":
    main()
