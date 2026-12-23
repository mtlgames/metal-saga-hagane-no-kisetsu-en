"""gfx_ending.py: the staff roll in English (docs/graphics-brief.md).

ending__ending00..10 are one tall picture cut every 256 rows, so it is rebuilt whole and cut again: black, the brush stroke
behind each heading (recovered from all the Japanese headings), and dark serif letters with a light outline.
"""
import numpy as np
from PIL import Image as Pic
from PIL import ImageDraw, ImageFont

import gfxdraw

NAMES = [f"ending__ending{i:02d}" for i in range(11)]
FONT = "NotoSerif.ttf"
HEAD, NAME = 13, 15  # font sizes
WEIGHT = 700             # bold
WIDTHS = (87.5, 75, 62)  # semi-condensed, narrower for a line that would not fit
LIGHT = 230          # the outline's grey
MAX_W = 180         # the roll is drawn up to 1.4 times as wide at the screen's ends, where the widest Japanese line (208 px) is cut

# Each line: (top, bottom of the Japanese line in the tall picture, is a heading, English).
# Beside a name: the kanji and how sure the reading is (sure / likely / guess).
H, N = True, False
LINES = [
    (2, 15, H, "Executive Producer"),
    (33, 50, N, "Takato Yoshinari"),       # 吉成隆杜  sure (given)
    (102, 115, H, "Producer"),
    (132, 150, N, "Katsunori Nagashima"),  # 永嶋克規  sure (given)
    (202, 215, H, "Planning & Game Design"),
    (238, 255, N, "Hiroshi Miyaoka"),      # 宮岡寛    sure
    (302, 315, H, "Director"),
    (338, 355, N, "Tomoki Tauchi"),        # 田内智樹  sure (given)
    (401, 415, H, "Original Art & Production Design"),
    (433, 450, N, "Shuji Imai"),           # 今井修司  sure
    (501, 515, H, "Music"),
    (538, 555, N, "Satoshi Kadokura"),     # 門倉聡    sure
    (562, 579, N, "Yusuke Sonobe"),        # 園部祐輔  likely
    (634, 647, H, "Line Producers"),
    (670, 686, N, "Koji Higuchi"),         # 樋口浩路  likely
    (694, 710, N, "Daisuke Miyata"),       # 宮田大輔  likely
    (762, 775, H, "Programming"),
    (795, 813, N, "Takayuki Ohara"),       # 大原貴之  likely
    (818, 835, N, "Masamitsu Shindo"),     # 進藤雅光  likely
    (840, 857, N, "Terumasa Kawamoto"),    # 川本照政  likely
    (878, 895, N, "Yoshinori Koiwa"),      # 小岩美憲  guess (given)
    (900, 917, N, "Masahiro Soeno"),       # 添野雅裕  likely
    (972, 985, H, "Graphic Design"),
    (1005, 1023, N, "Satoshi Yamagishi"),  # 山岸悟史  likely
    (1028, 1045, N, "Ken Kasahara"),       # 笠原健    likely
    (1050, 1067, N, "Motohiro Okura"),     # 大倉基裕  likely
    (1072, 1089, N, "Takashi Fujita"),     # 藤田敬    guess (given)
    (1110, 1127, N, "Fujimi Onishi"),      # 大西富士美 likely
    (1132, 1149, N, "Yoshinari Kaiho"),    # 海宝吉成  guess
    (1154, 1171, N, "Hiroshi Hirano"),     # 平野央    guess (given)
    (1175, 1193, N, "Yuki Uda"),           # 宇多由貴  likely
    (1197, 1215, N, "Marie Hirosawa"),     # 廣澤真理恵 likely
    (1220, 1237, N, "Hiroko Fujikawa"),    # 藤川紘子  likely
    (1242, 1259, N, "Kenji Aoyagi"),       # 青柳健二  likely
    (1264, 1281, N, "Yoshiko Ota"),        # 太田佳子  likely (or Keiko)
    (1300, 1318, N, "Mikiko Kobayashi"),   # 小林三貴子 likely
    (1322, 1340, N, "Toshihisa Katsuki"),  # 甲木稔久  guess (surname)
    (1394, 1407, H, "Script"),
    (1428, 1445, N, "Akira Maeda"),        # 前田晃    likely
    (1450, 1467, N, "Tomonori Kurokawa"),  # 黒川智紀  likely
    (1514, 1527, H, "Debugging"),
    (1548, 1565, N, "Yuka Niijima"),       # 新島有香  likely
    (1626, 1639, H, "DTP Design"),
    (1662, 1679, N, "Fumi Takaoka"),       # 高岡冊    guess (given)
    (1726, 1739, H, "Web Design"),
    (1760, 1777, N, "Shinya Matsumura"),   # 松村慎也  likely
    (1826, 1839, H, "Advertising & Publicity"),
    (1860, 1877, N, "Kyoji Morita"),       # 森田恭司  likely
    (1881, 1899, N, "Masaru Saito"),       # 齋藤勝    likely
    (1903, 1921, N, "Masayoshi Suzuki"),   # 鈴木正芳  likely
    (1926, 1942, N, "Ayumi Ishikawa"),     # 石川あゆみ sure
    (1948, 1965, N, "Rie Ishida"),         # 石田里栄  likely
    (2014, 2029, H, "Sales"),
    (2049, 2066, N, "Mitsuo Makise"),      # 牧瀬光男  likely
    (2071, 2088, N, "Sukeo Nakamura"),     # 中村介乙  guess (given)
    (2093, 2110, N, "Masamitsu Nakano"),   # 中野正光  likely
    (2115, 2132, N, "Hirohisa Sase"),      # 佐瀬博久  likely
    (2137, 2154, N, "Noboru Sato"),        # 佐藤登    likely
    (2159, 2176, N, "Masaki Nishihara"),   # 西原正起  likely
    (2234, 2247, H, "Special Thanks"),
    (2270, 2287, N, "Hiroyasu Ichizaki"),  # 市﨑裕康  likely
    (2310, 2327, N, "Kunihiro Ayanokoji"),  # 綾小路訓弘 likely
    (2349, 2366, N, "Hiroshi Nakamura"),   # 仲村浩    likely
    (2389, 2406, N, "Yatoku Shimojima"),   # 下島野得  guess (given)
    (2430, 2448, N, "Atsuji Yamamoto"),    # 山本貴嗣  sure (the Metal Max character artist)
    (2486, 2502, N, "Success Corporation"),
    (2508, 2524, N, "Crea-Tech"),
    (2530, 2546, N, "Papaya Denchi Kaihatsu"),
    (2552, 2568, N, "Mobile & Game Studio, Inc."),
    (2574, 2590, N, "IMJ Entertainment Corporation"),
    (2596, 2612, N, "Rokumendo, Inc."),
    (2618, 2634, N, "Koyusha"),
]

STROKE_H, STROKE_X, STROKE_W = 14, 27, 202  # the box round a brush stroke


def brush_strokes(tall):
    """The clean stroke and the (top, left) of each place it stands."""
    r, b = tall[..., 0].astype(int), tall[..., 2].astype(int)
    brown = r - b >= 12
    tops = []
    for top, _, head, _ in LINES:
        if head:
            tops.append(top)

    def box(a, y, x):
        return a[y:y + STROKE_H, x:x + STROKE_W]

    # line each stroke up with the first one by its brown pixels
    ref = box(brown, tops[0] - 1, STROKE_X)
    places = [min(((np.count_nonzero(box(brown, t + dy, STROKE_X + dx) ^ ref), t + dy, STROKE_X + dx)
                   for dy in range(-3, 5) for dx in range(-3, 4) if t + dy >= 0))[1:] for t in tops]
    cuts = np.stack([box(tall, y, x) for y, x in places]).astype(float)
    valid = np.stack([box(brown, y, x) for y, x in places])
    cuts[~valid] = np.nan
    clean = np.zeros(cuts.shape[1:])
    seen = valid.sum(0)
    clean[seen > 0] = np.nanmedian(cuts[:, seen > 0], axis=0)
    clean[seen < 3] = 0  # stray brown letter edges outside the stroke
    # pixels of the stroke that letters cover nearly everywhere: take them from their row
    rows = np.nonzero((seen >= 3).sum(1) > STROKE_W // 2)[0]
    for y in rows:
        have = np.nonzero(seen[y] >= 3)[0]
        for c in range(3):
            clean[y, have[0]:have[-1] + 1, c] = np.interp(np.arange(have[0], have[-1] + 1), have, clean[y, have, c])
    return clean.astype(np.uint8), places


def letters(text, size, width):
    """Coverage 0..1 of the text and the row of its baseline."""
    font = ImageFont.truetype(str(gfxdraw.FONTS / FONT), size)
    font.set_variation_by_axes([WEIGHT, width])
    pic = Pic.new("L", (400, 3 * size))
    draw = ImageDraw.Draw(pic)
    base, x = 2 * size, 8
    for ch in text:
        draw.text((x, base), ch, 255, font=font, anchor="ls")
        # a pixel more between letters for the outline, two more between words; r's arm already leaves room
        x += round(font.getlength(ch)) + {" ": 2, "r": 0}.get(ch, 1)
    a = np.array(pic) / 255.0
    cols = np.nonzero(a.max(0) > 0.3)[0]
    return a[:, cols[0]:cols[-1] + 1], base, -font.getbbox("H", anchor="ls")[1]


def shift(m, dy, dx):
    return np.roll(np.roll(m, dy, 0), dx, 1)


def draw_line(tall, top, bottom, head, text):
    size = HEAD if head else NAME
    for smaller, wide in [(0, w) for w in WIDTHS] + [(n, WIDTHS[-1]) for n in (1, 2, 3, 4)]:  # long lines: narrower, then smaller
        a, base, cap = letters(text, size - smaller, wide)
        if a.shape[1] <= MAX_W - 4:
            break
    a = np.pad(a, ((0, 0), (2, 2)))
    core = a >= 0.45
    near = np.zeros_like(core)
    diag = np.zeros_like(core)
    for d in (-1, 1):
        near |= shift(core, d, 0) | shift(core, 0, d)
        diag |= shift(core, d, d) | shift(core, d, -d)
    dark = np.clip((a - 0.15) / 0.6, 0, 1)
    ink = np.where(core | near, 1.0, np.where(diag, 0.55, 0.0))  # outline, softer at the corners
    grey = LIGHT * (1 - dark)

    width = a.shape[1]
    if width > MAX_W:
        raise ValueError(f"{text}: {width} px wide")
    x = (256 - width + 1) // 2
    y = (top + bottom + cap) // 2 - base
    lo, hi = max(0, -y), min(a.shape[0], len(tall) - y)  # the box of the top line starts above the picture
    if core[:lo].any() or core[hi:].any():
        raise ValueError(f"{text}: cut off")
    ink, grey = ink[lo:hi], grey[lo:hi]
    part = tall[y + lo:y + hi, x:x + width]
    part[:] = np.round(part * (1 - ink[..., None]) + grey[..., None] * ink[..., None])


def main():
    old = np.vstack([gfxdraw.palette(n)[gfxdraw.orig(n)] for n in NAMES])
    stroke, places = brush_strokes(old)
    tall = np.zeros_like(old)
    for y, x in places:
        tall[y:y + STROKE_H, x:x + STROKE_W] = stroke
    for line in LINES:
        draw_line(tall, *line)
    for i, name in enumerate(NAMES):
        pal = gfxdraw.palette(name).astype(int)
        used = np.unique(gfxdraw.orig(name))  # only colours the Japanese picture shows
        cut = tall[i * 256:(i + 1) * 256].astype(int)
        dist = ((cut[:, :, None, :] - pal[used][None, None, :, :]) ** 2).sum(-1)
        gfxdraw.save(name, used[dist.argmin(-1)])


if __name__ == "__main__":
    main()
