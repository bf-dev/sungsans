#!/usr/bin/env python3
"""
build.py — generate all SungSans distribution files from TTF sources.

Outputs:
  fonts/ttf/         — source TTF
  fonts/woff2/       — full WOFF2 for app/desktop use
  webfonts/subset/   — unicode-range subset WOFF2 for dynamic web loading
  webfonts/sungsans.css         — single @font-face with full WOFF2
  webfonts/sungsans-dynamic.css — unicode-range subsets (browsers load only what's needed)
"""

import os, io, subprocess, tempfile
from fontTools.ttLib import TTFont
from fontTools.ttLib.woff2 import compress as woff2_compress
from fontTools import subset as ft_subset
from fontTools.merge import Merger
from fontTools.varLib.instancer import instantiateVariableFont

BASE   = os.path.dirname(os.path.abspath(__file__))
SEED   = os.path.join(BASE, "../LINE_SeedKR_2023.09.06/TTF")
LEXEND = os.path.join(BASE, "../Lexend")

TTF_OUT    = os.path.join(BASE, "fonts/ttf")
WOFF2_OUT  = os.path.join(BASE, "fonts/woff2")
SUBSET_OUT = os.path.join(BASE, "webfonts/subset")
WEB_OUT    = os.path.join(BASE, "webfonts")

CJK_RANGES = [
    (0x1100, 0x11FF), (0x2E80, 0x2EFF), (0x2F00, 0x2FDF), (0x2FF0, 0x2FFF),
    (0x3000, 0x303F), (0x3040, 0x309F), (0x30A0, 0x30FF), (0x3100, 0x312F),
    (0x3130, 0x318F), (0x3190, 0x319F), (0x31A0, 0x31BF), (0x3200, 0x32FF),
    (0x3300, 0x33FF), (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xA000, 0xA48F),
    (0xA490, 0xA4CF), (0xA960, 0xA97F), (0xAC00, 0xD7AF), (0xD7B0, 0xD7FF),
    (0xF900, 0xFAFF), (0xFE10, 0xFE1F), (0xFE30, 0xFE4F), (0xFF00, 0xFFEF),
    (0x20000, 0x2A6DF), (0x2A700, 0x2B73F), (0x2B740, 0x2B81F),
    (0x2B820, 0x2CEAF), (0x2CEB0, 0x2EBEF),
]
SLASH = 0x002F

def is_cjk(cp):
    return any(lo <= cp <= hi for lo, hi in CJK_RANGES)

def get_codepoints(font):
    cmap = font.getBestCmap()
    return set(cmap.keys()) if cmap else set()

def load_lexend_static(wght):
    static = {100:"Thin",200:"ExtraLight",300:"Light",400:"Regular",
              500:"Medium",600:"SemiBold",700:"Bold",800:"ExtraBold",900:"Black"}
    if wght in static:
        return TTFont(os.path.join(LEXEND, "static", f"Lexend-{static[wght]}.ttf"))
    var = os.path.join(LEXEND, "Lexend-VariableFont_wght.ttf")
    with tempfile.NamedTemporaryFile(suffix=".ttf", delete=False) as f:
        tmp = f.name
    subprocess.run(["fonttools","varLib.instancer", var, f"wght={wght}","--static","-o",tmp],
                   capture_output=True, check=True)
    font = TTFont(tmp); os.unlink(tmp)
    return font

def make_subset(font, unicodes, keep_layout=True):
    opts = ft_subset.Options()
    opts.layout_features = ["*"] if keep_layout else []
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    opts.ignore_missing_unicodes = True
    s = ft_subset.Subsetter(opts)
    s.populate(unicodes=sorted(unicodes))
    s.subset(font)
    return font

def set_name(nt, nid, val, pid=3, eid=1, lid=0x0409):
    nt.setName(val, nid, pid, eid, lid)

def write_meta(nt, weight_name):
    nt.names = []
    n = lambda nid, val: set_name(nt, nid, val)
    n(0,  "Copyright 2025 Insung Cho (insu.ng). "
          "Portions: LINE Seed KR © LY Corporation, "
          "Lexend © Bonnie Shaver-Troup & Thomas Jockin.")
    n(1,  "SungSans"); n(2, weight_name)
    n(3,  f"1.0;SungSans-{weight_name}")
    n(4,  f"SungSans {weight_name}"); n(5, "Version 1.0")
    n(6,  f"SungSans-{weight_name}")
    n(8,  "insu.ng"); n(9, "Insung Cho")
    n(11, "https://insu.ng"); n(12, "https://insu.ng")
    n(13, "SIL Open Font License 1.1 — https://scripts.sil.org/OFL")
    n(14, "https://scripts.sil.org/OFL")
    n(16, "SungSans"); n(17, weight_name)

def build_ttf(seed_file, lexend_wght, weight_name, weight_class):
    print(f"  merging SungSans {weight_name} ...")
    lex = load_lexend_static(lexend_wght)
    for tag in ["fvar","gvar","avar","HVAR","VVAR","MVAR","STAT","GDEF","GPOS","GSUB"]:
        if tag in lex: del lex[tag]
    lex_cps = get_codepoints(lex)
    lex_keep = {cp for cp in lex_cps if not is_cjk(cp) and cp != SLASH}

    seed = TTFont(os.path.join(SEED, seed_file))
    seed_cps = get_codepoints(seed)
    seed_keep = {cp for cp in seed_cps if is_cjk(cp) or cp == SLASH or cp not in lex_keep}

    make_subset(lex, list(lex_keep), keep_layout=False)
    make_subset(seed, list(seed_keep))

    with tempfile.NamedTemporaryFile(suffix=".ttf",delete=False) as f: tl=f.name
    with tempfile.NamedTemporaryFile(suffix=".ttf",delete=False) as f: ts=f.name
    lex.save(tl); seed.save(ts)
    merged = Merger().merge([tl, ts])
    os.unlink(tl); os.unlink(ts)

    write_meta(merged["name"], weight_name)
    merged["OS/2"].usWeightClass = weight_class
    return merged

def to_woff2(font):
    buf = io.BytesIO()
    font.save(buf)
    buf.seek(0)
    out = io.BytesIO()
    woff2_compress(buf, out)
    out.seek(0)
    return out.read()

def subset_font_to_woff2(ttf_path, unicodes):
    font = TTFont(ttf_path)
    make_subset(font, unicodes)
    return to_woff2(font)

# ── Unicode range definitions for dynamic subsetting ──────────────────────────
# Hangul syllables split into ~10 chunks of ~1100 chars each for fast loading
HANGUL_START = 0xAC00
HANGUL_END   = 0xD7A3
HANGUL_CHUNK = 1100

def hangul_chunks():
    chunks = []
    start = HANGUL_START
    while start <= HANGUL_END:
        end = min(start + HANGUL_CHUNK - 1, HANGUL_END)
        chunks.append((start, end))
        start = end + 1
    return chunks

SUBSET_RANGES = [
    ("latin",       "U+0020-007E, U+00A0-00FF, U+0100-017F",
                    list(range(0x0020,0x007F)) + list(range(0x00A0,0x0180))),
    ("latin-ext",   "U+0180-024F, U+0250-02AF, U+2000-206F, U+2070-209F, U+20A0-20CF, U+2100-214F, U+2200-22FF",
                    list(range(0x0180,0x02B0)) + list(range(0x2000,0x20D0)) + list(range(0x2100,0x2300))),
    ("symbols",     "U+0021-002E, U+0030-0040, U+005B-0060, U+007B-007E, U+00B0-00BF",
                    []),   # covered by latin range above; kept as alias
    ("jamo",        "U+1100-11FF, U+3130-318F, U+A960-A97F, U+D7B0-D7FF",
                    list(range(0x1100,0x1200)) + list(range(0x3130,0x3190)) +
                    list(range(0xA960,0xA980)) + list(range(0xD7B0,0xD800))),
    ("cjk-symbols", "U+3000-303F, U+FE30-FE4F, U+FF00-FFEF",
                    list(range(0x3000,0x3040)) + list(range(0xFE30,0xFE50)) +
                    list(range(0xFF00,0xFFF0))),
]
# Add Hangul syllable chunks
for i, (s, e) in enumerate(hangul_chunks()):
    SUBSET_RANGES.append((
        f"hangul-{i}",
        f"U+{s:04X}-{e:04X}",
        list(range(s, e+1)),
    ))

# ── CSS helpers ───────────────────────────────────────────────────────────────
WEIGHTS = [
    ("Thin",    100, "SungSans-Thin"),
    ("Regular", 400, "SungSans-Regular"),
    ("Bold",    700, "SungSans-Bold"),
]

def css_full():
    lines = ["/* SungSans — full web fonts */\n"]
    for wname, wval, stem in WEIGHTS:
        lines.append(f"""@font-face {{
  font-family: 'SungSans';
  font-weight: {wval};
  font-style: normal;
  font-display: swap;
  src: url('../fonts/woff2/{stem}.woff2') format('woff2'),
       url('../fonts/ttf/{stem}.ttf') format('truetype');
}}
""")
    return "\n".join(lines)

def css_dynamic():
    lines = ["/* SungSans — dynamic subset web fonts (unicode-range) */\n",
             "/* Browsers download only the subsets needed for visible text. */\n"]
    for rname, urange, _ in SUBSET_RANGES:
        if not _: continue  # skip alias entries
        for wname, wval, stem in WEIGHTS:
            lines.append(f"""@font-face {{
  font-family: 'SungSans';
  font-weight: {wval};
  font-style: normal;
  font-display: swap;
  src: url('subset/{stem}-{rname}.woff2') format('woff2');
  unicode-range: {urange};
}}
""")
    return "\n".join(lines)

# ── Main ──────────────────────────────────────────────────────────────────────
CONFIGS = [
    ("LINESeedKR-Th.ttf", 130, "Thin",    100),
    ("LINESeedKR-Rg.ttf", 300, "Regular", 400),
    ("LINESeedKR-Bd.ttf", 500, "Bold",    700),
]

print("Building TTF sources...")
fonts = {}
for seed_file, lw, wname, wclass in CONFIGS:
    f = build_ttf(seed_file, lw, wname, wclass)
    stem = f"SungSans-{wname}"
    ttf_path = os.path.join(TTF_OUT, f"{stem}.ttf")
    f.save(ttf_path)
    fonts[wname] = ttf_path
    print(f"    {ttf_path}")

print("\nConverting to WOFF2...")
for wname, ttf_path in fonts.items():
    stem = f"SungSans-{wname}"
    woff2_path = os.path.join(WOFF2_OUT, f"{stem}.woff2")
    font = TTFont(ttf_path)
    data = to_woff2(font)
    with open(woff2_path, "wb") as fh:
        fh.write(data)
    print(f"    {woff2_path}  ({len(data)//1024} KB)")

print("\nGenerating dynamic subsets...")
for rname, urange, unicodes in SUBSET_RANGES:
    if not unicodes: continue
    for wname, ttf_path in fonts.items():
        stem = f"SungSans-{wname}"
        out = os.path.join(SUBSET_OUT, f"{stem}-{rname}.woff2")
        data = subset_font_to_woff2(ttf_path, unicodes)
        with open(out, "wb") as fh:
            fh.write(data)
    print(f"    {rname}  ({len(unicodes)} codepoints)")

print("\nWriting CSS...")
with open(os.path.join(WEB_OUT, "sungsans.css"), "w") as fh:
    fh.write(css_full())
with open(os.path.join(WEB_OUT, "sungsans-dynamic.css"), "w") as fh:
    fh.write(css_dynamic())

print("\nDone.")
