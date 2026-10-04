#!/usr/bin/env python3
"""
build_tc.py — SungSans TC: traditional Chinese web subsets from LINE Seed TW.

SungSans itself carries no han glyphs (LINE Seed KR has none), so Chinese
text falls through to whatever the system has. SungSans TC fills that gap
as a separate family meant to sit in front of SungSans in the font stack:

    font-family: 'SungSans TC', 'SungSans', sans-serif;

It only covers CJK code points, so Latin and Hangul still come from
SungSans.

Slicing follows Google Fonts' frequency-ordered traditional Chinese slices
(data/traditional-chinese_default.txt, from googlefonts/nam-files, Apache-2.0).
A typical page only fetches the first few slices. Glyphs the Google slices
miss are binned by code point at the end.

Outputs:
  webfonts/subset/SungSansTC-<Weight>-<n>.woff2
  webfonts/sungsans-tc.css

Usage: python3 build_tc.py    (expects ../LINE_Seed_TW/TTF/ beside the repo)
"""

import io, os
from fontTools.ttLib import TTFont
from fontTools.ttLib.woff2 import compress as woff2_compress
from fontTools import subset as ft_subset

BASE       = os.path.dirname(os.path.abspath(__file__))
SEED_TW    = os.path.join(BASE, "../LINE_Seed_TW/TTF")
SLICES     = os.path.join(BASE, "data/traditional-chinese_default.txt")
SUBSET_OUT = os.path.join(BASE, "webfonts/subset")
CSS_OUT    = os.path.join(BASE, "webfonts/sungsans-tc.css")

WEIGHTS = [
    ("Thin",    100, "LINESeedTW_TTF_Th.ttf"),
    ("Regular", 400, "LINESeedTW_TTF_Rg.ttf"),
    ("Bold",    700, "LINESeedTW_TTF_Bd.ttf"),
]

# CJK only: radicals, punctuation, bopomofo, kana, unified + compat ideographs,
# vertical/compat forms, fullwidth forms, supplementary ideograph planes.
CJK_RANGES = [
    (0x2E80, 0x2FFF), (0x3000, 0x303F), (0x3040, 0x30FF), (0x3100, 0x312F),
    (0x31A0, 0x31BF), (0x3200, 0x33FF), (0x3400, 0x4DBF), (0x4E00, 0x9FFF),
    (0xF900, 0xFAFF), (0xFE10, 0xFE1F), (0xFE30, 0xFE4F), (0xFF00, 0xFFEF),
    (0x20000, 0x3134F),
]
TAIL_BIN = 200   # code points per slice for glyphs Google's slices don't list
MIN_SLICE = 20   # smaller frequency slices are folded into the next one

def is_cjk(cp):
    return any(lo <= cp <= hi for lo, hi in CJK_RANGES)

def google_slices():
    slices, cur = [], None
    with open(SLICES, encoding="utf-8") as fh:
        for line in fh:
            s = line.strip()
            if s.startswith("subsets {"):
                cur = []
            elif s == "}" and cur is not None:
                slices.append(cur); cur = None
            elif s.startswith("codepoints:") and cur is not None:
                cur.append(int(s.split()[1]))
    # The file lists the most frequent slice last.
    return slices[::-1]

def plan(cmap):
    covered = {cp for cp in cmap if is_cjk(cp)}
    groups, seen, carry = [], set(), []
    for sl in google_slices():
        cps = [cp for cp in sl if cp in covered and cp not in seen]
        seen.update(cps)
        carry += cps
        if len(carry) >= MIN_SLICE:
            groups.append(sorted(carry)); carry = []
    rest = sorted(covered - seen)
    if carry:
        rest = sorted(set(rest) | set(carry))
    groups += [rest[i:i + TAIL_BIN] for i in range(0, len(rest), TAIL_BIN)]
    return groups

def ranges(cps):
    spans, start, prev = [], cps[0], cps[0]
    for cp in cps[1:] + [None]:
        if cp is not None and cp == prev + 1:
            prev = cp
            continue
        spans.append(f"U+{start:04X}" if start == prev else f"U+{start:04X}-{prev:04X}")
        if cp is not None:
            start = prev = cp
    return ", ".join(spans)

def rename(font, weight_name):
    # "LINE Seed TW" is a Reserved Font Name under OFL; a modified version
    # (subsetting counts) has to ship under another name.
    nt = font["name"]
    nt.names = []
    n = lambda nid, val: nt.setName(val, nid, 3, 1, 0x0409)
    n(0,  "Copyright 2026 Insung Cho (insu.ng). Portions: LINE Seed TW © LY Corporation.")
    n(1,  "SungSans TC"); n(2, weight_name)
    n(3,  f"1.1;SungSansTC-{weight_name}")
    n(4,  f"SungSans TC {weight_name}"); n(5, "Version 1.1")
    n(6,  f"SungSansTC-{weight_name}")
    n(8,  "insu.ng"); n(9, "Insung Cho")
    n(11, "https://insu.ng"); n(12, "https://insu.ng")
    n(13, "SIL Open Font License 1.1 — https://scripts.sil.org/OFL")
    n(14, "https://scripts.sil.org/OFL")
    n(16, "SungSans TC"); n(17, weight_name)

def subset_woff2(path, cps, weight_name):
    font = TTFont(path)
    opts = ft_subset.Options()
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    opts.hinting = False
    opts.desubroutinize = True
    opts.ignore_missing_unicodes = True
    s = ft_subset.Subsetter(opts)
    s.populate(unicodes=cps)
    s.subset(font)
    rename(font, weight_name)
    buf, out = io.BytesIO(), io.BytesIO()
    font.save(buf); buf.seek(0)
    woff2_compress(buf, out)
    return out.getvalue()

def main():
    os.makedirs(SUBSET_OUT, exist_ok=True)
    groups = plan(TTFont(os.path.join(SEED_TW, WEIGHTS[1][2])).getBestCmap())
    print(f"{sum(map(len, groups))} code points in {len(groups)} slices")

    css = [
        "/* SungSans TC — traditional Chinese subsets from LINE Seed TW (unicode-range) */\n",
        "/* Use in front of SungSans: font-family: 'SungSans TC', 'SungSans', sans-serif; */\n",
        "/* Slices are frequency-ordered; most pages load only the first few. */\n",
    ]
    for wname, wval, src in WEIGHTS:
        total = 0
        for i, cps in enumerate(groups):
            name = f"SungSansTC-{wname}-{i}.woff2"
            data = subset_woff2(os.path.join(SEED_TW, src), cps, wname)
            with open(os.path.join(SUBSET_OUT, name), "wb") as fh:
                fh.write(data)
            total += len(data)
            css.append(f"""@font-face {{
  font-family: 'SungSans TC';
  font-weight: {wval};
  font-style: normal;
  font-display: swap;
  src: url('subset/{name}') format('woff2');
  unicode-range: {ranges(cps)};
}}
""")
        print(f"  {wname}: {total // 1024} KB")

    with open(CSS_OUT, "w") as fh:
        fh.write("\n".join(css))
    print("Done.")

if __name__ == "__main__":
    main()
