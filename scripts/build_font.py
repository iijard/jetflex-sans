#!/usr/bin/env python3
"""Build a proportional font from JetBrains Mono outlines.

Letter shapes come from JetBrains Mono. Per-letter widths come from the average
of three proportional references (IBM Plex Sans, Iosevka Aile, Recursive Sans).
Vertical stems keep their weight; counters and overhangs absorb the width change.
"""
import os
import sys as _s0, pathlib as _p0
_s0.path.insert(0, str(_p0.Path(__file__).parent))
import argparse
import math
import sys
import unicodedata
from pathlib import Path

import numpy as np
import freetype
from fontTools import subset
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
OUT = ROOT / "fonts"

FAMILY = "JetFlex Sans"
PS_FAMILY = "JetFlexSans"
AUTHOR = "JD"
VERSION = "0.5"

EXTRA = [0xA0, 0xA1, 0xA2, 0xA3, 0xA5, 0xA7, 0xA9, 0xAB, 0xAE, 0xB0, 0xB1, 0xB5, 0xB6, 0xB7, 0xBB, 0xBF,
         0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2026, 0x2022,
         # euro and other currency, legal marks, quotes, fractions, superscripts, arrows and common math
         0x20AC, 0x20B9, 0x20BD, 0x2122, 0x2039, 0x203A, 0x2030, 0x2020, 0x2021, 0x201A, 0x201E, 0x2032, 0x2033, 0x2116,
         0xB2, 0xB3, 0xB9, 0xBC, 0xBD, 0xBE, 0x2190, 0x2191, 0x2192, 0x2193, 0x2194, 0x21D2, 0x21D4,
         0x2212, 0x2248, 0x2260, 0x2264, 0x2265, 0x221E, 0x221A] + list(range(0xC0, 0x180))
# Greek, Cyrillic and Vietnamese
EXTRA += [0x386] + list(range(0x388, 0x38B)) + [0x38C] + list(range(0x38E, 0x3A2)) + list(range(0x3A3, 0x3CF))
EXTRA += list(range(0x400, 0x460)) + [0x490, 0x491, 0x492, 0x493, 0x4D8, 0x4D9, 0x4E8, 0x4E9, 0x2116]
EXTRA += list(range(0x2070, 0x207A)) + list(range(0x2080, 0x208A))
EXTRA += [0x1A0, 0x1A1, 0x1AF, 0x1B0, 0x20AB, 0x1E9E] + list(range(0x1EA0, 0x1EFA))
CHARS = [chr(c) for c in sorted(set(list(range(0x20, 0x7F)) + EXTRA))]
try:
    _cm = TTFont(BUILD / "JBM-400.ttf").getBestCmap()
    CHARS = [c for c in CHARS if ord(c) in _cm]
except Exception:
    pass
LOWER = set("abcdefghijklmnopqrstuvwxyz")
UPPER = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
DIGITS = set("0123456789")
WARP = LOWER | UPPER | DIGITS


def is_warp(ch):
    return ch in DIGITS or unicodedata.category(ch) in ("Ll", "Lu")

STYLES = {
    300: dict(name="Light", n_adv=572, sb_straight=74, sb_round=56),
    400: dict(name="Regular", n_adv=586, sb_straight=70, sb_round=52),
    500: dict(name="Medium", n_adv=592, sb_straight=69, sb_round=51),
    600: dict(name="SemiBold", n_adv=600, sb_straight=68, sb_round=50),
    700: dict(name="Bold", n_adv=612, sb_straight=66, sb_round=48),
}

ITALIC = False
SLANT = 9.0
XH, CAP = 550, 730
GMIN, GMAX = 0.30, 1.75


def adv_ratios():
    """Mean advance ratio (glyph / n) across the reference fonts."""
    tables = []
    for name in ("PLEX", "AILE", "REC"):
        f = TTFont(BUILD / f"{name}-400.ttf")
        cm, h = f.getBestCmap(), f["hmtx"]
        n = h[cm[ord("n")]][0]
        tables.append({c: h[cm[ord(c)]][0] / n for c in CHARS if ord(c) in cm})
    ratios = {}
    for c in CHARS:
        vals = [t[c] for t in tables if c in t]
        ratios[c] = sum(vals) / len(vals) if vals else None
    dig = sum(ratios[c] for c in DIGITS) / 10
    for c in DIGITS:
        ratios[c] = dig
    return ratios


class Raster:
    def __init__(self, path):
        self.face = freetype.Face(str(path))
        self.face.set_pixel_sizes(0, 1000)

    def glyph(self, ch):
        self.face.load_char(ch, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
        g = self.face.glyph
        bm = g.bitmap
        if bm.width == 0 or bm.rows == 0:
            return None
        arr = np.array(bm.buffer, dtype=np.uint8).reshape(bm.rows, bm.pitch)[:, : bm.width]
        return arr > 127, g.bitmap_left, g.bitmap_top


def find_bands(ink, left, top, y_hi=None, y_lo=None):
    """Return (L, R, bands, straightL, straightR) in font units.

    Only rows between y_lo and y_hi are used, so marks above or below the
    letter body do not affect stem detection or the ink extents.
    """
    r0 = 0 if y_hi is None else max(0, top - y_hi)
    r1 = ink.shape[0] if y_lo is None else min(ink.shape[0], top - y_lo + 1)
    body = ink[r0:r1, :]
    if not body.any():
        body = ink
    cov = body.sum(axis=0).astype(float)
    cols = np.where(body.any(axis=0))[0]
    L, R = left + int(cols[0]), left + int(cols[-1]) + 1
    if cov.max() <= 0:
        return L, R, [], False, False
    mask = cov >= 0.6 * cov.max()
    bands, i, n = [], 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j < n and mask[j]:
                j += 1
            if 40 <= j - i <= 260:
                bands.append([left + i, left + j])
            i = j
        else:
            i += 1
    merged = []
    for b in bands:
        if merged and b[0] - merged[-1][1] < 15:
            merged[-1][1] = b[1]
        else:
            merged.append(b)
    first = int(cols[0])
    last = int(cols[-1])
    straight_l = cov[min(first + 8, n - 1)] >= 0.6 * cov.max()
    straight_r = cov[max(last - 8, 0)] >= 0.6 * cov.max()
    return L, R, [tuple(b) for b in merged], bool(straight_l), bool(straight_r)


def make_warp(L, R, bands, g, new_L):
    ko, kn = [L], [new_L]
    pos, cur = L, new_L
    for a, b in bands:
        cur += (a - pos) * g
        ko.append(a); kn.append(cur)
        cur += b - a
        ko.append(b); kn.append(cur)
        pos = b
    cur += (R - pos) * g
    ko.append(R); kn.append(cur)

    def fx(x):
        if x <= ko[0]:
            return kn[0] + (x - ko[0])
        if x >= ko[-1]:
            return kn[-1] + (x - ko[-1])
        return float(np.interp(x, ko, kn))

    return fx, kn[-1] - kn[0]


def split_contours(value):
    contours, cur = [], []
    for op, args in value:
        cur.append((op, args))
        if op in ("closePath", "endPath"):
            contours.append(cur)
            cur = []
    if cur:
        contours.append(cur)
    return contours


def contour_bbox(contour):
    xs, ys = [], []
    for op, args in contour:
        for p in args:
            if p is not None:
                xs.append(p[0]); ys.append(p[1])
    return min(xs), max(xs), min(ys), max(ys)


def map_contour(contour, fx):
    out = []
    for op, args in contour:
        out.append((op, tuple(None if p is None else (round(fx(p[0])), p[1]) for p in args)))
    return out


def replay(contours):
    pen = TTGlyphPen(None)
    for c in contours:
        for op, args in c:
            getattr(pen, op)(*args)
    return pen.glyph()


I_STYLE = os.environ.get("JETFLEX_I", "orig")
I_NARROW = float(os.environ.get("JETFLEX_I_NARROW", "0.10"))
TRACK = int(os.environ.get("JETFLEX_TRACK", "0"))      # extra letter spacing, font units (1% of em)
SPACE_ADD = int(os.environ.get("JETFLEX_SPACE", "0"))  # extra word space, font units


def refine_i(font):
    """Redraw i and dotless i for proportional text: the monospace slab foot is trimmed (or dropped)
    and the advance follows the glyph, so 'i' no longer looks like it sits in a wide cell."""
    if I_STYLE == "orig":
        return
    from fontTools.pens.recordingPen import RecordingPen
    glyf, hmtx, cmap = font["glyf"], font["hmtx"], font.getBestCmap()
    gs = font.getGlyphSet()
    info = {}
    for ch in ("i", "\u0131"):
        nm = cmap.get(ord(ch))
        if nm is None:
            continue
        rec = RecordingPen(); gs[nm].draw(rec)
        conts, cur = [], []
        for op, a in rec.value:
            cur.append((op, a))
            if op == "closePath":
                conts.append(cur); cur = []
        stem = conts[0]
        pts = [a[0] for op, a in stem if op in ("moveTo", "lineTo")]
        # outline order: foot-left, foot-left-up, stem-left, stem-left-top, flag-left-top, flag-left-bot, stem-right, ...
        x0, y_serif = pts[0][0], pts[1][1]
        sl, sr = pts[2][0], pts[6][0]
        fb, top = pts[3][1], pts[5][1]          # flag bottom, flag top (x-height)
        sw = sr - sl
        old_adv, _ = hmtx[nm]
        o = 36 if I_STYLE == "foot" else 40
        lsb = x0
        if I_STYLE == "foot":
            adv_b = 2 * lsb + 2 * o + sw
            k = (2 * lsb + 2 * o - I_NARROW * adv_b) / (2 * lsb + 2 * o)
            lsb, o = round(lsb * k), round(o * k)
        nsl = lsb + o
        nsr = nsl + sw
        pen = TTGlyphPen(None)
        if I_STYLE == "foot":
            for i_, pt in enumerate([(lsb, 0), (lsb, y_serif), (nsl, y_serif), (nsl, fb), (lsb + 8, fb), (lsb + 8, top),
                                     (nsr, top), (nsr, y_serif), (nsr + o, y_serif), (nsr + o, 0)]):
                (pen.moveTo if i_ == 0 else pen.lineTo)(pt)
            adv = nsr + o + lsb
        else:
            for i_, pt in enumerate([(nsl, 0), (nsl, fb), (lsb, fb), (lsb, top), (nsr, top), (nsr, 0)]):
                (pen.moveTo if i_ == 0 else pen.lineTo)(pt)
            adv = nsr + lsb + 8
        pen.closePath()
        body = pen.glyph()
        # keep dot (second contour) and recentre it on the new stem
        dot = [c for c in conts[1:]]
        dpen = TTGlyphPen(None)
        dx = ((nsl + nsr) / 2) - ((sl + sr) / 2)
        for c in dot:
            for op, a in c:
                if op == "moveTo": dpen.moveTo((a[0][0] + dx, a[0][1]))
                elif op == "lineTo": dpen.lineTo((a[0][0] + dx, a[0][1]))
                elif op == "qCurveTo": dpen.qCurveTo(*[(x + dx, y) for x, y in a])
                elif op == "closePath": dpen.closePath()
        # merge contours
        g = body
        if dot:
            dg = dpen.glyph()
            g.coordinates.extend(dg.coordinates)
            g.flags.extend(dg.flags)
            g.endPtsOfContours = list(g.endPtsOfContours) + [e + len(body.coordinates) - len(dg.coordinates) for e in dg.endPtsOfContours]
        g.numberOfContours = len(g.endPtsOfContours)
        glyf[nm] = g
        g.recalcBounds(glyf)
        hmtx[nm] = (adv, g.xMin)
        info[nm] = (adv - old_adv) / 2
    # composites (accented i): follow the new advance and keep accents centred
    for n in font.getGlyphOrder():
        gl = glyf[n]
        if not gl.isComposite():
            continue
        base = [c for c in gl.components if c.glyphName in info]
        if not base:
            continue
        d = info[base[0].glyphName]
        for c in gl.components:
            if c.glyphName not in info:
                c.x = c.x + d
        hmtx[n] = (hmtx[base[0].glyphName][0], hmtx[n][1] + (d if hmtx[n][1] else 0))
        gl.recalcBounds(glyf)


def build_weight(wght, style, ratios, verbose=False):
    src = BUILD / (f"JBMI-{wght}.ttf" if ITALIC else f"JBM-{wght}.ttf")
    font = TTFont(src)
    cm = font.getBestCmap()
    keep = [ord(c) for c in CHARS]
    opts = subset.Options()
    opts.layout_features = []
    opts.notdef_outline = True
    opts.glyph_names = True
    opts.hinting = False
    opts.name_IDs = ["*"]
    opts.drop_tables += ["STAT", "GDEF", "GPOS", "GSUB", "gasp", "prep"]
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=keep)
    sub.subset(font)

    ras = Raster(src)
    gs = font.getGlyphSet()
    glyf, hmtx = font["glyf"], font["hmtx"]
    cmap = font.getBestCmap()
    n_adv = style["n_adv"]
    report = {}

    for cp in keep:
        ch = chr(cp)
        name = cmap[cp]
        rec = DecomposingRecordingPen(gs)
        gs[name].draw(rec)
        contours = split_contours(rec.value)
        r = ras.glyph(ch)
        if r is None or not contours:
            T = ratios.get(ch) or 0.5
            hmtx[name] = (round(T * n_adv), 0)
            continue
        ink, left, top = r
        ratio = ratios.get(ch)
        T = ratio * n_adv if ratio else ink.shape[1] + 2 * style["sb_straight"]

        if is_warp(ch):
            cat = unicodedata.category(ch)
            hi_thr = XH + 30 if cat == "Ll" else CAP + 10
            marks, body_c = [], []
            for c in contours:
                x0, x1, y0, y1 = contour_bbox(c)
                if len(contours) > 1 and y0 >= hi_thr:
                    marks.append((c, "above"))
                elif len(contours) > 1 and y1 <= 30 and y0 < -60:
                    marks.append((c, "below"))
                else:
                    body_c.append(c)
            has_above = any(k == "above" for _, k in marks)
            has_below = any(k == "below" for _, k in marks)
            y_hi = (XH + 10 if cat == "Ll" else CAP + 5) if has_above else None
            y_lo = 0 if has_below else None
            L, R, bands, sl, sr = find_bands(ink, left, top, y_hi=y_hi, y_lo=y_lo)
            lsb = style["sb_straight"] if sl else style["sb_round"]
            rsb = style["sb_straight"] if sr else style["sb_round"]
            if cat == "Lu" and unicodedata.decomposition(ch)[:4] != "0049" and ch != "I":
                lsb += 18; rsb += 18
            ink_target = T - lsb - rsb
            S = sum(b - a for a, b in bands)
            G0 = (R - L) - S
            use_bands = bool(bands) and G0 > 0.2 * (R - L)
            if use_bands:
                g = (ink_target - S) / G0
                g = min(max(g, GMIN), GMAX)
                fx, ink_final = make_warp(L, R, list(bands), g, lsb)
            else:
                sc = min(max(ink_target / (R - L), 0.82), 1.2)
                fx = (lambda x, L=L, sc=sc, lsb=lsb: lsb + (x - L) * sc)
                ink_final = (R - L) * sc
            new = [map_contour(c, fx) for c in body_c]
            for c, _kind in marks:
                x0, x1, _, _ = contour_bbox(c)
                d = fx((x0 + x1) / 2) - (x0 + x1) / 2
                new.append(map_contour(c, lambda x, d=d: x + d))
            adv = round(ink_final + lsb + rsb)
            report[ch] = (adv, round(T), len(bands), round(ink_final))
        else:
            L, R = left, left + ink.shape[1]
            inkw = R - L
            adv = round(max(T, inkw + 76))
            if ch in "–—":
                s = (adv - 40) / inkw
                fx = lambda x, L=L, s=s: 20 + (x - L) * s
            else:
                off = (adv - inkw) / 2 - L
                fx = lambda x, off=off: x + off
            new = [map_contour(c, fx) for c in contours]

        glyph = replay(new)
        glyf[name] = glyph
        glyph.recalcBounds(glyf)
        hmtx[name] = (adv, glyph.xMin)

    for ch in (" ", " "):
        nm = cmap[ord(ch)]
        hmtx[nm] = (round(max(ratios.get(ch) or 0.5, 0.42) * n_adv), 0)
    refine_i(font)
    return font, report


def raster_profiles(path, chars, w=70):
    ras = Raster(path)
    f = TTFont(path)
    cm = f.getBestCmap()
    ymin, ymax = -320, 1040
    n = ymax - ymin
    adv, RA, LB = {}, {}, {}
    for ch in chars:
        adv[ch] = f["hmtx"][cm[ord(ch)]][0]
        r = ras.glyph(ch)
        right = np.full(n, -np.inf)
        left = np.full(n, np.inf)
        if r is not None:
            ink, lft, top = r
            for row in range(ink.shape[0]):
                xs = np.where(ink[row])[0]
                if len(xs):
                    y = top - row - ymin
                    if 0 <= y < n:
                        right[y] = lft + xs[-1] + 1
                        left[y] = lft + xs[0]
        rd = right.copy(); ld = left.copy()
        for s in range(1, w + 1, 2):
            rd = np.maximum(rd, np.maximum(np.roll(right, s), np.roll(right, -s)))
            ld = np.minimum(ld, np.minimum(np.roll(left, s), np.roll(left, -s)))
        RA[ch], LB[ch] = rd, ld
    return adv, RA, LB


def kern_pairs(path, verbose=False):
    chars = [c for c in CHARS if c not in " \u00a0" and c not in DIGITS
             and not (unicodedata.decomposition(c) and not unicodedata.decomposition(c).startswith("<"))]
    adv, RA, LB = raster_profiles(path, chars)

    def gap(a, b):
        g = adv[a] - RA[a] + LB[b]
        ok = np.isfinite(RA[a]) & np.isfinite(LB[b])
        return float(g[ok].min()) if ok.any() else None

    nn = gap("n", "n")
    oo = gap("o", "o")
    hi, lo = nn * 1.30, oo * 0.60
    def script(c):
        n = unicodedata.name(c, "")
        return "cyr" if n.startswith("CYRILLIC") else "grk" if n.startswith("GREEK") else "lat" if n.startswith("LATIN") else ""
    pairs = {}
    for a in chars:
        for b in chars:
            sa, sb = script(a), script(b)
            if sa and sb and sa != sb:
                continue   # no kerning across scripts: mixed-script pairs are rare and cost size
            g = gap(a, b)
            if g is None:
                continue
            if g > hi:
                k = -(g - hi) * 0.8
            elif g < lo:
                k = (lo - g) * 0.8
            else:
                continue
            k = int(round(max(-160, min(50, k)) / 5.0) * 5)
            if abs(k) >= 10:
                pairs[(a, b)] = k
    if verbose:
        print(f"  gap n-n={nn:.0f} o-o={oo:.0f}  -> {len(pairs)} kern pairs")
    return pairs


def glyph_name(font, ch):
    return font.getBestCmap()[ord(ch)]


def set_names(font, wght, style):
    nm = font["name"]
    sn = style["name"]
    sub = (sn + " Italic" if sn != "Regular" else "Italic") if ITALIC else sn
    ps = f"{PS_FAMILY}-{sub.replace(' ', '')}"
    copyright_text = (
        "Copyright 2020 The JetBrains Mono Project Authors "
        "(https://github.com/JetBrains/JetBrainsMono). "
        f"Modifications copyright 2026 {AUTHOR}."
    )
    lic = ("This Font Software is licensed under the SIL Open Font License, Version 1.1. "
           "This license is available with a FAQ at https://openfontlicense.org")
    for rec in list(nm.names):
        if rec.nameID in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 21, 22, 25):
            nm.removeNames(nameID=rec.nameID)
    ribbi = style["name"] in ("Regular", "Bold")
    entries = {
        0: copyright_text,
        1: FAMILY if ribbi else f"{FAMILY} {style['name']}",
        2: (sub if ribbi else ("Italic" if ITALIC else "Regular")),
        3: f"{VERSION};{ps}", 4: f"{FAMILY} {sub}",
        5: f"Version {VERSION}", 6: ps, 13: lic, 14: "https://openfontlicense.org",
    }
    if not ribbi:
        entries[16] = FAMILY
        entries[17] = sub
    for i, s in entries.items():
        nm.setName(s, i, 3, 1, 0x409)
    os2 = font["OS/2"]
    os2.usWeightClass = wght
    sel = os2.fsSelection & ~(1 | 32 | 64)
    mac = font["head"].macStyle & ~3
    if wght >= 700:
        sel |= 32; mac |= 1
    elif not ITALIC:
        sel |= 64
    if ITALIC:
        sel |= 1; mac |= 2
    os2.fsSelection = sel
    font["head"].macStyle = mac
    font["head"].fontRevision = float(VERSION)



def shear(font, angle=None):
    """Slant glyphs right by the italic angle (about the baseline)."""
    import math
    t = math.tan(math.radians(angle or SLANT))
    glyf = font["glyf"]
    for name in font.getGlyphOrder():
        g = glyf[name]
        if g.isComposite():
            for c in g.components:
                c.x = int(round(c.x + t * c.y))
        elif g.numberOfContours:
            coords = g.coordinates
            for i in range(len(coords)):
                x, y = coords[i]
                coords[i] = (int(round(x + t * y)), y)
    for name in font.getGlyphOrder():
        glyf[name].recalcBounds(glyf)
        adv, _ = font["hmtx"][name]
        g = glyf[name]
        font["hmtx"][name] = (adv, g.xMin if g.numberOfContours else 0)
    font["post"].italicAngle = -(angle or SLANT)
    return font

def open_up(font):
    """Slightly looser letter and word spacing, applied after kerning so the kerning stays relative."""
    if not (TRACK or SPACE_ADD):
        return
    glyf, hmtx, cmap = font["glyf"], font["hmtx"], font.getBestCmap()
    space = {cmap.get(0x20), cmap.get(0xA0)}
    half = TRACK // 2
    for n in font.getGlyphOrder():
        adv, lsb = hmtx[n]
        if n in space:
            hmtx[n] = (adv + SPACE_ADD, lsb)
            continue
        if n == ".notdef" or adv == 0:
            continue
        g = glyf[n]
        if g.isComposite():
            for c in g.components:
                c.x += half
        elif g.numberOfContours:
            g.coordinates.translate((half, 0))
        g.recalcBounds(glyf)
        hmtx[n] = (adv + TRACK, lsb + half)


def finish(font, pairs, wght, style):
    from kernfea import add_kern
    import features
    features.add_alt_zero(font, wght, ITALIC)
    features.make_glyphs(font)
    add_kern(font, pairs)
    features.add_gsub(font)
    open_up(font)
    set_names(font, wght, style)
    font["OS/2"].recalcAvgCharWidth(font)
    from fontTools.ttLib import newTable
    gasp = newTable("gasp")
    gasp.version = 1
    gasp.gaspRange = {0xFFFF: 0x000F}
    font["gasp"] = gasp
    prep = newTable("prep")
    from fontTools.ttLib.tables import ttProgram
    prog = ttProgram.Program()
    prog.fromBytecode(bytes([0xB8, 0x01, 0xFF, 0x85, 0xB0, 0x04, 0x8D]))
    prep.program = prog
    font["prep"] = prep
    font["OS/2"].panose.bProportion = 0
    if "post" in font:
        font["post"].isFixedPitch = 0
    font["post"].formatType = 2.0
    return font


WIDEN = float(os.environ.get("JETFLEX_WIDEN", "0.09"))   # 0 = reference widths, 1 = fully monospaced
EVEN_STRENGTH = float(os.environ.get("JETFLEX_EVEN", "0.5"))
EVEN_CLIP = 10
EVEN_GROUPS = {
    # optical white space inside the x-height band is pulled toward one target per shape family;
    # diagonals and the t/f crossbar letters are left alone because they need extra room by nature
    "stem": ("ilrjkmnhbdpqu", 160),
    "round": ("ocegas", 168),
}


def even_spacing(tmp, wght):
    """Even out the optical spacing of the lowercase: every letter's side bearings move a little
    (at most EVEN_CLIP units per side) so letters of one family leave similar white space around them."""
    import json
    cache = BUILD / f"even-{wght}.json"
    if ITALIC and cache.exists():
        deltas = json.loads(cache.read_text())
    else:
        adv, RA, LB = raster_profiles(tmp, [c for g, _ in EVEN_GROUPS.values() for c in g], w=1)
        ymin, D = -320, 140
        band = slice(0 - ymin, 550 - ymin)
        deltas = {}
        for chars, target in EVEN_GROUPS.values():
            for c in chars:
                r, l = RA[c][band], LB[c][band]
                ok = np.isfinite(r)
                xmin, xmax = l[ok].min(), r[ok].max()
                ld = np.where(np.isfinite(l), np.minimum(l - xmin, D), D)
                rd = np.where(np.isfinite(r), np.minimum(xmax - r, D), D)
                lo, ro = xmin + ld.mean(), (adv[c] - xmax) + rd.mean()
                shift = (target - (lo + ro)) * EVEN_STRENGTH / 2
                shift = max(-EVEN_CLIP, min(EVEN_CLIP, shift))
                deltas[c] = round(shift)
        if not ITALIC:
            cache.write_text(json.dumps(deltas))
    font = TTFont(tmp)
    glyf, hmtx, cmap = font["glyf"], font["hmtx"], font.getBestCmap()
    by_name = {cmap[ord(c)]: d for c, d in deltas.items() if ord(c) in cmap}
    for n in font.getGlyphOrder():
        g = glyf[n]
        d = by_name.get(n)
        if d is None and g.isComposite() and g.components[0].glyphName in by_name:
            d = by_name[g.components[0].glyphName]
        if not d:
            continue
        # d < 0 tightens: move each side in by |d|, so the glyph shifts by d and the advance changes by 2d
        if g.isComposite():
            for c in g.components:
                c.x += d
        elif g.numberOfContours:
            g.coordinates.translate((d, 0))
        g.recalcBounds(glyf)
        a, lsb = hmtx[n]
        hmtx[n] = (a + 2 * d, lsb + d)
    font.save(tmp)
    return deltas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", default="300,400,500,600,700")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--italic", action="store_true")
    args = ap.parse_args()
    global ITALIC
    ITALIC = args.italic
    OUT.mkdir(exist_ok=True)
    ratios = adv_ratios()
    if WIDEN:
        ratios = {k: (v + WIDEN * (1.024 - v) if v and v < 1.024 else v) for k, v in ratios.items()}
    for w in [int(x) for x in args.weights.split(",")]:
        style = STYLES[w]
        print(f"building {FAMILY} {style['name']}")
        font, report = build_weight(w, style, ratios)
        if ITALIC:
            shear(font)
        tmp = BUILD / f"stage-{'i' if ITALIC else ''}{w}.ttf"
        font.save(tmp)
        even_spacing(tmp, w)
        pairs = kern_pairs(tmp, verbose=True)
        import json
        (BUILD / f"kern-{'italic-' if ITALIC else ''}{w}.json").write_text(json.dumps({a + b: k for (a, b), k in pairs.items()}))
        font = TTFont(tmp)
        opts = subset.Options()
        opts.layout_features = []
        opts.notdef_outline = True
        opts.glyph_names = True
        opts.hinting = False
        opts.name_IDs = ["*"]
        sb = subset.Subsetter(opts)
        sb.populate(unicodes=[ord(c) for c in CHARS])
        sb.subset(font)
        finish(font, pairs, w, style)
        fn = style["name"] if not ITALIC else (style["name"] + "Italic" if style["name"] != "Regular" else "Italic")
        out = OUT / f"{PS_FAMILY}-{fn}.ttf"
        font.save(out)
        w2 = TTFont(out); w2.flavor = "woff2"; w2.save(OUT / f"{PS_FAMILY}-{fn}.woff2")
        print("  wrote", out.name)
        if not args.quiet and w == 400:
            for ch in "iljtrfnomwIM1":
                print("   ", ch, report.get(ch))


if __name__ == "__main__":
    sys.exit(main())
