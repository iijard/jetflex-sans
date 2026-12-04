"""Class-based kerning feature text from a {(left, right): value} pair map."""
import unicodedata


def kern_gpos(font, pairs):
    cm = font.getBestCmap()
    variants = {}
    for code in list(cm):
        ch = chr(code)
        dec = unicodedata.decomposition(ch)
        if dec and not dec.startswith("<"):
            base = int(dec.split()[0], 16)
            if base in cm:
                variants.setdefault(chr(base), []).append(cm[code])
    import numpy as np
    lefts = sorted({a for a, b in pairs})
    rights = sorted({b for a, b in pairs})
    li = {a: i for i, a in enumerate(lefts)}; ri = {b: i for i, b in enumerate(rights)}
    M = np.zeros((len(lefts), len(rights)))
    for (a, b), k in pairs.items():
        M[li[a], ri[b]] = k

    def cluster(rows, tol):
        order = np.argsort(-(np.abs(rows) > 0).sum(1), kind="stable")
        leaders, assign = [], {}
        for i in order:
            for g, (lead, members) in enumerate(leaders):
                if np.max(np.abs(rows[i] - lead)) <= tol:
                    members.append(i); assign[i] = g; break
            else:
                leaders.append((rows[i].copy(), [i])); assign[i] = len(leaders) - 1
        return leaders, assign

    TOL = 10
    lead_l, la = cluster(M, TOL)
    Ml = np.array([M[m].mean(0) for _, m in lead_l])
    lead_r, ra = cluster(Ml.T, TOL)
    C = np.array([Ml[:, m].mean(1) for _, m in lead_r]).T   # left-clusters x right-clusters
    C = np.round(C / 5.0) * 5
    lgroups = [[lefts[i] for i in m] for _, m in lead_l]
    rgroups = [[rights[i] for i in m] for _, m in lead_r]
    from fontTools.otlLib.builder import buildPairPosClassesSubtable
    from fontTools.ttLib.tables import otTables as ot
    gm = {g: i for i, g in enumerate(font.getGlyphOrder())}
    members = lambda g: list(dict.fromkeys(n for c in g for n in [cm[ord(c)]] + variants.get(c, [])))
    sub = {}
    for i in range(C.shape[0]):
        for j in range(C.shape[1]):
            k = int(C[i, j])
            if abs(k) >= 10:
                sub[(tuple(members(lgroups[i])), tuple(members(rgroups[j])))] = (ot.ValueRecord(), None)
                sub[(tuple(members(lgroups[i])), tuple(members(rgroups[j])))][0].XAdvance = k
    return sub, gm


def add_kern(font, pairs):
    """Add one class-pair subtable so every left glyph lives in exactly one subtable."""
    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
    from fontTools.otlLib.builder import buildPairPosClassesSubtable
    sub, gm = kern_gpos(font, pairs)
    names = font.getGlyphOrder()
    a, b = names[1] if len(names) > 1 else names[0], names[0]
    a = next(n for n in names if n not in (".notdef",))
    addOpenTypeFeaturesFromString(font, f"languagesystem DFLT dflt;\nlanguagesystem latn dflt;\nlanguagesystem grek dflt;\nlanguagesystem cyrl dflt;\nfeature kern {{ pos {a} {a} 0; }} kern;", tables=["GPOS"])
    st = buildPairPosClassesSubtable(sub, gm)
    lk = font["GPOS"].table.LookupList.Lookup[0]
    lk.SubTable = [st]; lk.SubTableCount = 1
