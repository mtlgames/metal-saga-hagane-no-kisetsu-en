"""romtree.py: list the dump's header, overlays and file tree. `romtree.py [rom] [--dirs|--files|--overlays]`"""
import sys
from collections import Counter
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Metal Saga - Hagane no Kisetsu (Japan).nds"


def walk(folder, prefix="/"):
    yield prefix, folder
    for name, sub in folder.folders:
        yield from walk(sub, prefix + name + "/")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rom = ndspy.rom.NintendoDSRom.fromFile(args[0] if args else ROM)
    print(rom.name, rom.idCode, rom.developerCode, f"rev {rom.version}, arm9 {rom.arm9RamAddress:#x} +{len(rom.arm9):#x},",
          len(rom.files), "files")
    if "--overlays" in sys.argv:
        for n, ov in rom.loadArm9Overlays().items():
            print(n, f"{ov.ramAddress:#x} +{ov.ramSize:#x} bss {ov.bssSize:#x} compressed={ov.compressed}")
    for path, folder in walk(rom.filenames):
        sizes = [len(rom.files[folder.firstID + i]) for i in range(len(folder.files))]
        kinds = Counter(name.rsplit(".", 1)[-1] for name in folder.files)
        print(path, len(sizes), sum(sizes), dict(kinds.most_common(6)))
        if "--files" in sys.argv:
            for i, name in enumerate(folder.files):
                print("  ", folder.firstID + i, name, sizes[i], bytes(rom.files[folder.firstID + i][:12]).hex())


if __name__ == "__main__":
    main()
