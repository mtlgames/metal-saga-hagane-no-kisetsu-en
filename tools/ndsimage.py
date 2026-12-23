"""ndsimage.py: byte-exact .nds writer for this dump.

The skill's ndsrom.py (ndspy) can't rebuild it: this cart pads gaps and its tail with 0x00 (not 0xFF) and stores its
files in an order that isn't the FAT id order. Image() keeps the dump's own layout: header, ARM9 + footer, ARM7, FNT,
FAT, banner, then files in the dump's offset order, each on a 0x200 boundary. No edits -> the same bytes.

  img = Image(rom_bytes); img.arm9 = ...; img.set("/system/font.bin", data); out = img.save()
"""
import struct

import ndspy.fnt
from ndspy import _common

ALIGN = 0x200
FOOTER = 0xDEC00621    # nitrocode footer after ARM9: magic, module params offset, 0


def _align(n):
    return (n + ALIGN - 1) & -ALIGN


class Image:
    def __init__(self, data):
        self.orig = bytes(data)
        h = self.orig
        self.arm9_off, _, self.arm9_ram, arm9_size = struct.unpack_from("<4I", h, 0x20)
        self.arm7_off, _, _, arm7_size = struct.unpack_from("<4I", h, 0x30)
        self.fnt_off, fnt_size, self.fat_off, self.fat_size = struct.unpack_from("<4I", h, 0x40)
        if struct.unpack_from("<4I", h, 0x50) != (0, 0, 0, 0):
            raise ValueError("this dump has overlays: not the supported ROM")
        self.banner_off = struct.unpack_from("<I", h, 0x68)[0]
        self.arm9 = h[self.arm9_off:self.arm9_off + arm9_size]
        end = self.arm9_off + arm9_size
        self.footer = h[end:end + 12] if struct.unpack_from("<I", h, end)[0] == FOOTER else b""
        self.arm7 = h[self.arm7_off:self.arm7_off + arm7_size]
        self.fnt = h[self.fnt_off:self.fnt_off + fnt_size]
        self.names = ndspy.fnt.load(self.fnt)
        fat = [struct.unpack_from("<II", h, self.fat_off + i) for i in range(0, self.fat_size, 8)]
        self.files = [h[a:b] for a, b in fat]
        self.order = sorted(range(len(fat)), key=lambda i: (fat[i], i))
        self.banner = h[self.banner_off:self.banner_off + 0x840]

    def id(self, path):
        n = self.names.idOf(path.lstrip("/"))
        if n is None:
            raise KeyError(path)
        return n

    def get(self, path):
        return self.files[self.id(path)]

    def set(self, path, data):
        self.files[self.id(path)] = bytes(data)

    def paths(self):
        """Every (path, file id) in the image."""
        def walk(folder, prefix):
            for i, name in enumerate(folder.files):
                yield prefix + name, folder.firstID + i
            for name, sub in folder.folders:
                yield from walk(sub, prefix + name + "/")
        return list(walk(self.names, "/"))

    def save(self):
        out = bytearray(self.orig[:0x4000])

        def put(blob):
            out.extend(b"\0" * (_align(len(out)) - len(out)))
            at = len(out)
            out.extend(blob)
            return at

        put(self.arm9 + self.footer)
        struct.pack_into("<I", out, 0x2C, len(self.arm9))
        struct.pack_into("<I", out, 0x30, put(self.arm7))
        struct.pack_into("<II", out, 0x40, put(self.fnt), len(self.fnt))
        fat_at = put(b"\0" * self.fat_size)
        struct.pack_into("<I", out, 0x48, fat_at)
        struct.pack_into("<I", out, 0x68, put(self.banner))
        for i in self.order:
            at = put(self.files[i])
            struct.pack_into("<II", out, fat_at + i * 8, at, at + len(self.files[i]))
        struct.pack_into("<I", out, 0x80, len(out))
        if len(out) > len(self.orig):
            raise ValueError(f"image is {len(out):#x} bytes, the cart holds {len(self.orig):#x}")
        self._keep_crc(out)
        return bytes(out) + b"\0" * (len(self.orig) - len(out))

    def _keep_crc(self, out):
        """Keep the dump's header CRC (nds-bootstrap and flashcart menus look games up by it): solve the two
        reserved bytes at 0xBE for it."""
        want = struct.unpack_from("<H", self.orig, 0x15E)[0]

        def back(c, bits):
            for _ in range(bits):
                c = ((c ^ 0xA001) << 1 | 1) if c & 0x8000 else c << 1
            return c
        c = want
        for b in reversed(out[0xC0:0x15E]):
            c = back(c, 8) ^ b
        out[0xBE:0xC0] = (back(c, 16) ^ _common.crc16(bytes(out[:0xBE]))).to_bytes(2, "little")
        if _common.crc16(bytes(out[:0x15E])) != want:
            raise ValueError("header CRC fill failed")
