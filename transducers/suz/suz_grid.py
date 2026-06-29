#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
suz_grid.py — THE ABSTRACT, STEM-INDEPENDENT SOURCE OF TRUTH for Sunwar (suz).

Sunwar is a SUBJECT-conjugation language: the finite verb indexes ONLY the
person/number of the subject/agent (Nepali contact erased the old Kiranti
agent x patient biactantial system, Borchers 2008 §5.3 p.117).  This module
therefore encodes ONE single agreement dimension (13 person/number cells) per
tense/polarity, NOT a 2-D agent x patient grid.

What lives here (all STEM-INDEPENDENT abstract affix material, Borchers Table 50
slot template + Tables 55/59/60/69/70 paradigm grids):
  * the person/number suffix strings of every conjugation x tense x polarity
  * the negation prefix  ma-
  * the stem-shape SELECTORS that the TAM slot emits at the stem boundary
    ({5}=non-preterite/Sigma5, {2}=preterite Sigma2, {3}=preterite Sigma3).
    These are properties of the TAM morpheme, not of any stem; twol uses them to
    realise a stem's group allomorphy (group III/IV coda p/m, group IV -i-).

What does NOT live here: NO verb stem, NO full inflected word form.  The concrete
gold word-forms of Borchers ch.7 (§6/§7) are the HELD-OUT TEST SET and are parsed
only by suz_test.py.

Template mini-language (expanded to concrete affix strings by `expand`):
  '#'   -> the under-specified low vowel, surfaces long 'ā' or short 'a'
  'M'   -> the C3 preterite marker, surfaces 't' or voiced 'd'
  '(x)' -> x is optionally present (Borchers' '( )' notation)
  '>'   -> morpheme boundary (deleted by twol)
"""

import itertools

# 13 person/number cells.  3dh = honorific dual (negative only; "n.a." affirm).
PN = ['1s', '2s', '3s', '1d', '2d', '3d', '3dh', '1p', '2p', '3p']

A_LONG = 'ā'   # ā
I_MAC = 'ī'    # ī
TILDE = '̃'    # combining tilde
ITIL = I_MAC + TILDE  # ī̃

# ---------------------------------------------------------------------------
# template expansion
# ---------------------------------------------------------------------------
def _expand_opt(s):
    """Expand all '(x)' optional groups -> list of strings."""
    i = s.find('(')
    if i < 0:
        return [s]
    j = s.find(')', i)
    inner = s[i + 1:j]
    rest = s[j + 1:]
    out = []
    for tail in _expand_opt(rest):
        out.append(s[:i] + inner + tail)   # with
        out.append(s[:i] + tail)           # without
    return out


def expand(template):
    """Expand '#'(ā/a), 'M'(t/d) and '(x)' optionals into concrete surfaces."""
    seeds = [template]
    # '#' -> ā / a
    nxt = []
    for t in seeds:
        if '#' in t:
            nxt.append(t.replace('#', A_LONG))
            nxt.append(t.replace('#', 'a'))
        else:
            nxt.append(t)
    seeds = nxt
    # 'M' -> t / d
    nxt = []
    for t in seeds:
        if 'M' in t:
            nxt.append(t.replace('M', 't'))
            nxt.append(t.replace('M', 'd'))
        else:
            nxt.append(t)
    seeds = nxt
    out = []
    for t in seeds:
        out.extend(_expand_opt(t))
    # dedupe, keep order
    seen = set()
    res = []
    for t in out:
        if t not in seen:
            seen.add(t)
            res.append(t)
    return res


# ---------------------------------------------------------------------------
# NON-PRETERITE person/number suffixes — Borchers Table 60 (p.129).
# Shared by C1vt, C2vt, C3vt, C4vi (and C5vr, whose NPT looks intransitive).
# ---------------------------------------------------------------------------
NPT = {
    '1s':  ['nu>ṅ', 'nu>n'],
    '2s':  ['ne', 'ne>we'],
    '3s':  ['b(a)'],
    '1d':  ['na>sku'],
    '2d':  ['ni>sī̃'],
    '3d':  ['ni>s(ī̃)'],
    '3dh': [],
    '1p':  ['ni>k(ī̃)'],
    '2p':  ['ni>nī̃'],
    '3p':  ['ni>m(ī̃)'],
}

# ---------------------------------------------------------------------------
# PRETERITE suffixes per conjugation — Tables 69 (aff) / 70 (neg).
# The group III/IV stem coda (Sigma2 -p / Sigma3 -m) and group IV -i- are NOT in
# these strings: they are emitted by the SELECTORS and realised by twol on the
# stem archiphonemes, so a single suffix set serves every stem group.
# ---------------------------------------------------------------------------
PT_AFF = {
    'C1vt': {
        '1s': ['ta'], '2s': ['tī'], '3s': ['tu'],
        '1d': ['t#>sku'], '2d': ['ti>sī̃'], '3d': ['t#>s(e)'], '3dh': [],
        '1p': ['t#>k(a)'], '2p': ['ti>nī̃'], '3p': ['te>m(e)'],
    },
    'C2vt': {   # identical affix set to C1; difference is in the negative
        '1s': ['ta'], '2s': ['tī'], '3s': ['tu'],
        '1d': ['t#>sku'], '2d': ['ti>sī̃'], '3d': ['t#>s(e)'], '3dh': [],
        '1p': ['t#>k(a)'], '2p': ['ti>nī̃'], '3p': ['te>m(e)'],
    },
    'C3vt': {   # invariant overt tense marker -tā-
        '1s': ['tā>n(a)'], '2s': ['tā>ī̃'], '3s': ['tā>u'],
        '1d': ['tā>sku'], '2d': ['tā>sī̃', 'ti>sī̃'],
        '3d': ['tā>s(e)', 'tā>ms', 'tā>mse'], '3dh': ['tā>mse', 'ti>mse'],
        '1p': ['tā>k(a)'], '2p': ['tā>nī̃', 'ti>nī̃'], '3p': ['tā>m(e)'],
    },
    'C4vi': {
        '1s': ['tī', 'ti'], '2s': ['te'], '3s': ['ta', 't'],
        '1d': ['t#>sku'], '2d': ['ti>sī̃'], '3d': ['t#>s(e)'], '3dh': [],
        '1p': ['t#>k(a)'], '2p': ['ti>nī̃'], '3p': ['te>m(e)'],
    },
    'C5vr': {   # reflexive preterite portmanteau -sā- (RM+PT); s# = sā ~ sa
        '1s': ['s#>ṅ(a)', 's#>ṅ'], '2s': ['s#>e'], '3s': ['s#>u'],
        '1d': ['s#>sku'], '2d': ['s#>sī̃'], '3d': ['s#>s(e)'], '3dh': [],
        '1p': ['s#>k(a)'], '2p': ['s#>nī̃'], '3p': ['s#>m(e)'],
    },
}

PT_NEG = {
    'C1vt': {   # vowel-initial sg / 3d / 3p host the group-II voiced augment
        '1s': ['u'], '2s': ['ī̃', 'ī'], '3s': ['a'],
        '1d': ['sku'], '2d': ['sī̃'], '3d': ['a>s(e)', 's(e)'], '3dh': ['ms(e)'],
        '1p': ['k(a)'], '2p': ['nī̃'], '3p': ['a>m(e)', 'm(e)'],
    },
    'C2vt': {
        '1s': ['ṅ(a)', 'ṅ'], '2s': ['ī̃', 'ī̃>wi'], '3s': ['u', 'wa', 'a>u'],
        '1d': ['sku'], '2d': ['sī̃'], '3d': ['s(e)', 'ms(e)'], '3dh': ['ms(e)'],
        '1p': ['k(a)'], '2p': ['nī̃'], '3p': ['m(e)'],
    },
    'C3vt': {   # C3 keeps a tense marker even in the negative: t- (yā) / d- (pḷẽ)
        '1s': ['Mu'], '2s': ['Mi', 'Mī̃'], '3s': ['Ma'],
        '1d': ['M#>sku', 'sku'], '2d': ['Mi>sī̃', 'sī̃'],
        '3d': ['M#>sa', 'Mi>sa', 'M#>s(e)'], '3dh': ['ti>ms(e)'],
        '1p': ['M#>k(a)'], '2p': ['Mi>nī̃'], '3p': ['M#>m(e)'],
    },
    'C4vi': {
        '1s': ['ṅ(a)'], '2s': ['e', 'ne'], '3s': [''],
        '1d': ['sku'], '2d': ['sī̃'], '3d': ['s(a)', 's(e)'], '3dh': ['ms(e)'],
        '1p': ['k(a)'], '2p': ['nī̃'], '3p': ['m(a)', 'a'],
    },
    'C5vr': {   # negative reflexive preterite: RM -si- + person/number
        '1s': ['si>n(a)'], '2s': ['si>se', 'se'], '3s': ['si>se', 'se', 's'],
        '1d': ['si>sku'], '2d': ['si>sī̃'], '3d': ['si>s(a)', 'si>s'],
        '3dh': [], '1p': ['si>k(a)'], '2p': ['si>nī̃'], '3p': ['si>m(e)'],
    },
}

# C3 "simplex" column (§5.5) — like the negative but with no ma- prefix.
SIMPLEX = {
    'C3vt': {
        '1s': ['Mu'], '2s': ['Mi', 'Mī̃'], '3s': ['Ma'],
        '1d': ['sku'], '2d': ['sī̃'], '3d': ['sa', 's(e)'], '3dh': ['ms(e)'],
        '1p': ['k(a)'], '2p': ['nī̃'], '3p': ['m(e)'],
    },
}

# Imperative suffixes (§5.8 p.161) — four numbers in the sf4 slot.
IMP = {
    '2s': ['o'],
    '2d': ['se', 'is(e)', 's'],
    '2p': ['ne', 'en(e)', 'inī̃', 'nī̃', 'n'],
    '2pp': ['ni', 'in(i)'],
}

# ---------------------------------------------------------------------------
# stem-shape selector emitted by the TAM slot (stem-independent).
# ---------------------------------------------------------------------------
def selector(tense, pol, pn):
    if tense == 'npt':
        return '{5}'                     # Sigma5 (group IV inserts -i-)
    if tense == 'pt' and pol == 'aff':
        if pn in ('2s', '3s'):
            return '{2}'                 # Sigma2 (group III/IV coda -p-)
        if pn in ('3d', '3p', '3dh'):
            return '{3}'                 # Sigma3 (group III/IV coda -m-)
    return ''

CONJ_TENSES = {
    'C1vt': ['npt', 'pt'],
    'C2vt': ['npt', 'pt'],
    'C3vt': ['npt', 'pt', 'simplex'],
    'C4vi': ['npt', 'pt'],
    'C5vr': ['npt', 'pt'],
}


def _suffix_table(conj, tense, pol):
    if tense == 'npt':
        return NPT
    if tense == 'simplex':
        return SIMPLEX[conj]
    if tense == 'pt':
        return PT_AFF[conj] if pol == 'aff' else PT_NEG[conj]
    raise ValueError(tense)


def cells(conj):
    """Yield abstract cells (prefix, selector, [underlying suffix variants], tags,
    tense, pol, pn) for one conjugation.  Stem-independent throughout."""
    out = []
    for tense in CONJ_TENSES[conj]:
        pols = ['aff'] if tense == 'simplex' else ['aff', 'neg']
        for pol in pols:
            table = _suffix_table(conj, tense, pol)
            for pn in PN:
                templates = table.get(pn, [])
                # C4vi intransitive negative non-preterite 3s = bare ma-Σ (§5.1)
                if (conj == 'C4vi' and tense == 'npt' and pol == 'neg'
                        and pn == '3s'):
                    templates = ['']
                if not templates:
                    continue
                surfaces = []
                for t in templates:
                    surfaces.extend(expand(t))
                # dedupe
                seen = set()
                uniq = []
                for s in surfaces:
                    if s not in seen:
                        seen.add(s)
                        uniq.append(s)
                sel = selector(tense, pol, pn)
                prefix = 'ma>' if pol == 'neg' else ''
                tags = '<%s><%s><%s>' % (tense, pol, pn)
                out.append((prefix, sel, uniq, tags, tense, pol, pn))
    return out


def imp_cells():
    """Imperative cells (affirmative only); 2s/2d/2p(+honorific plural)."""
    out = []
    for pn, key in [('2s', '2s'), ('2d', '2d'), ('2p', '2p'), ('2pp', '2pp')]:
        surfaces = []
        for t in IMP[key]:
            surfaces.extend(expand(t))
        tags = '<imp><aff><%s>' % pn
        out.append(('', '', surfaces, tags, 'imp', 'aff', pn))
    return out


def analysis_string(lemma, conj, tense, pol, pn):
    """Upper-side (analysis) string the FST expects for a cell."""
    return '%s<v><%s><%s><%s><%s>' % (lemma, conj, tense, pol, pn)
