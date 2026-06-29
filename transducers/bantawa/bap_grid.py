#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bap_grid.py — THE ABSTRACT, STEM-INDEPENDENT SOURCE OF TRUTH for Bantawa (bap).

Encodes ONLY (from build/bantawa/bantawa_verb_paradigm.md):
  * the 1-prefix + 9-suffix slot template (§1)
  * the person/polarity prefix inventory (§2)
  * the biactantial agreement grid as ABSTRACT morpheme strings (§3)
  * the periphrastic negative-past schema (§5)

Every entry below is a sequence of MORPHEME pieces (person/number/TAM affixes,
archiphonemes, '>' boundaries).  NO verb stem and NO concrete inflected word
ever appears here.  build_underlying() takes NO verb argument.

bap_build.py turns this into a stem-independent lexd `LEXICON Agr*` (multi-column,
apertium-lif / Yakkha technique).  The concrete Appendix-B gold word-forms live
ONLY in bap_test.py and are the held-out test set.

Archiphonemes (resolved by apertium-bap.bap.twol):
  {T} class 1 t-augment  (t /_V , 0 else)            -> kʰat ~ kʰatt
  {S} class 2 s-augment  (s /_V , 0 else)
  {L} class 3a n~l        (l /_V , n else)            -> kon ~ kol
  {a} PAST  -a            (0 /_u , a else)
  {E} = '{G}a' exclusive  (ʔa after V , ka after C)   E suffix (sfx9)
  {j}in NEG long allomorph (-nin after C , -n after V)
Vowel coalescence  a+u -> o  (ca+u -> co , da+u -> do) is a twol rule.
Bantawa has NO nasal assimilation (unlike Yakkha): prefixes are fixed.
"""

# ===========================================================================
# §3b/§3c  TRANSITIVE grid.  scen 'A>P' -> dict with:
#   apfx : affirmative person prefix (also used by PT-AFF and on PT-NEG 'da')
#   asuf : NPT-AFF suffix pieces (morpheme list, slot order)
#   npfx : NPT-NEG person prefix
#   nsuf : NPT-NEG suffix pieces
#   ptsuf: optional explicit PT-AFF suffix override (else ['{a}']+asuf)
# Pieces are literal surface morphs except: 'ng' (1s, allomorph chosen in
# build), '{a}' (past), 'E' (exclusive -> '{G}a'), 'NIN' (-> '{j}in').
# Transcribed from Appendix B.9 (kʰatma) segmentation, p.397-399.
# ===========================================================================
TRANS = {
 '1sg>2sg':   dict(apfx='',  asuf=['na'],            npfx='ɨ',  nsuf=['na','n']),
 '1sg>2du':   dict(apfx='',  asuf=['na','ci'],       npfx='ɨ',  nsuf=['na','n','ci','n']),
 '1sg>2pl':   dict(apfx='',  asuf=['na','nin'],      npfx='ɨ',  nsuf=['na','minin']),
 '1sg>3sg':   dict(apfx='',  asuf=['u','ng'],        npfx='ɨ',  nsuf=['n','ɨŋ']),
 '1sg>3nsg':  dict(apfx='',  asuf=['u','ng','cɨ','ŋ'], npfx='ɨ', nsuf=['n','ɨŋ','cɨ','ŋ']),

 '1du.excl>2sg': dict(apfx='', asuf=['ni'],          npfx='ɨ',  nsuf=['ni','n']),
 '1du.excl>3sg': dict(apfx='', asuf=['c','u','E'],   npfx='ɨ',  nsuf=['c','u','n','E']),
 '1du.excl>3nsg':dict(apfx='', asuf=['c','u','ci','E'],npfx='ɨ',nsuf=['c','u','n','ci','n','E']),
 '1pl.excl>2sg': dict(apfx='', asuf=['ni'],          npfx='ɨ',  nsuf=['ni','n']),
 '1pl.excl>3sg': dict(apfx='', asuf=['u','m','E'],   npfx='ɨ',  nsuf=['im','in','E']),
 '1pl.excl>3nsg':dict(apfx='', asuf=['u','m','cɨ','m','E'],npfx='ɨ',nsuf=['im','in','ci','n','E']),

 '1du.incl>3sg': dict(apfx='', asuf=['c','u'],       npfx='ɨ',  nsuf=['c','u','n']),
 '1du.incl>3nsg':dict(apfx='', asuf=['c','u','ci'],  npfx='ɨ',  nsuf=['c','u','n','ci','n']),
 '1pl.incl>3sg': dict(apfx='', asuf=['u','m'],       npfx='ɨ',  nsuf=['im','in']),
 '1pl.incl>3nsg':dict(apfx='', asuf=['u','m','cɨ','m'],npfx='ɨ',nsuf=['im','in','ci','n']),

 '2sg>1sg':   dict(apfx='tɨ', asuf=['ng'],           npfx='tɨ', nsuf=['n','ɨŋ']),
 '2sg>1du':   dict(apfx='tɨ', asuf=['ni'],           npfx='tɨ', nsuf=['ni','minin']),
 '2sg>1pl':   dict(apfx='tɨ', asuf=['ni'],           npfx='tɨ', nsuf=['ni','minin']),
 '2sg>3sg':   dict(apfx='tɨ', asuf=['u'],            npfx='tɨ', nsuf=['na','n']),
 '2sg>3nsg':  dict(apfx='tɨ', asuf=['u','ci'],       npfx='tɨ', nsuf=['na','n','ci','n']),

 '2du>1sg':   dict(apfx='tɨ', asuf=['ng','ŋ','cɨ','ŋ'], npfx='tɨ', nsuf=['n','ɨŋ','cɨ','ŋ'],
                   ptsuf=['{a}','ŋ','cɨ','ŋ']),
 '2du>1du':   dict(apfx='tɨ', asuf=['ni'],           npfx='tɨ', nsuf=['ni','minin']),
 '2du>1pl':   dict(apfx='tɨ', asuf=['ni'],           npfx='tɨ', nsuf=['ni','minin']),
 '2du>3sg':   dict(apfx='tɨ', asuf=['c','u'],        npfx='tɨ', nsuf=['na','n','ci','n']),
 '2du>3nsg':  dict(apfx='tɨ', asuf=['c','u','ci'],   npfx='tɨ', nsuf=['na','n','ci','nan']),

 '2pl>1sg':   dict(apfx='tɨ', asuf=['ng','ŋ','nɨŋ'], npfx='tɨ', nsuf=['n','ɨŋ','mɨnɨŋ']),
 '2pl>1du':   dict(apfx='tɨ', asuf=['ni'],           npfx='tɨ', nsuf=['ni','minin']),
 '2pl>1pl':   dict(apfx='tɨ', asuf=['ni'],           npfx='tɨ', nsuf=['ni','minin']),
 '2pl>3sg':   dict(apfx='tɨ', asuf=['u','m'],        npfx='tɨ', nsuf=['na','minin']),
 '2pl>3nsg':  dict(apfx='tɨ', asuf=['u','m','cu','m'],npfx='tɨ',nsuf=['na','n','nimin','ci','n']),

 '3sg>1sg':   dict(apfx='ɨ',  asuf=['ng'],           npfx='ɨ',  nsuf=['n','ɨŋ']),
 '3sg>1du':   dict(apfx='nɨ', asuf=['a','ci','E'],   npfx='nɨ', nsuf=['ci','n','E']),
 '3sg>1pl':   dict(apfx='nɨ', asuf=['in','E'],       npfx='nɨ', nsuf=['im','in','E']),
 '3sg>1du.incl': dict(apfx='nɨ', asuf=['ci'],        npfx='nɨ', nsuf=['ci','n']),
 '3sg>1pl.incl': dict(apfx='mɨ', asuf=[],            npfx='mɨ', nsuf=['ni','n']),
 '3sg>2sg':   dict(apfx='nɨ', asuf=[],               npfx='nɨ', nsuf=['na','n']),
 '3sg>2du':   dict(apfx='nɨ', asuf=['ci'],           npfx='nɨ', nsuf=['na','n','ci','n']),
 '3sg>2pl':   dict(apfx='nɨ', asuf=['in'],           npfx='nɨ', nsuf=['na','minin']),
 '3sg>3sg':   dict(apfx='',  asuf=['u'],             npfx='ɨ',  nsuf=['u','n']),
 '3sg>3nsg':  dict(apfx='',  asuf=['u','ci'],        npfx='ɨ',  nsuf=['u','n','ci','n']),

 '3du>1sg':   dict(apfx='ɨ',  asuf=['ng','ŋ','cɨ','ŋ'], npfx='ɨ', nsuf=['n','ɨŋ','cɨ','ŋ']),
 '3du>1du':   dict(apfx='nɨ', asuf=['a','ci','E'],   npfx='nɨ', nsuf=['ci','n','E']),
 '3du>1pl':   dict(apfx='nɨ', asuf=['in','E'],       npfx='nɨ', nsuf=['im','in','E']),
 '3du>3sg':   dict(apfx='ɨ',  asuf=['c','u'],        npfx='ɨ',  nsuf=['c','u','n']),
 '3du>3nsg':  dict(apfx='ɨ',  asuf=['c','u','ci'],   npfx='ɨ',  nsuf=['c','u','n','ci','n']),

 '3pl>1sg':   dict(apfx='nɨ', asuf=['ng'],           npfx='nɨ', nsuf=['n','ɨŋ']),
 '3pl>3sg':   dict(apfx='ɨ',  asuf=[],               npfx='nɨ', nsuf=['u','n']),
 '3pl>3nsg':  dict(apfx='mɨ', asuf=['u','ci'],       npfx='nɨ', nsuf=['u','n','ci','n']),
}

# Scenarios whose PT-AFF takes NO extra past -a: the 1ns>2 / 2>1ns portmanteau
# (-na/-ni), and the 3>1ns.excl cells that already carry an inherent linking -a.
def _no_pt_a(asuf):
    return bool(asuf) and asuf[0] in ('na', 'ni', 'a')

# the periphrastic-past auxiliary 'da'; its vowel coalesces with 3.P -u -> do.
DA = 'd{o}'

# ===========================================================================
# §3a  INTRANSITIVE grid (11 cells).  Fields:
#   apfx/asuf  : NPT-AFF ;  npfx/nsuf : NPT-NEG ; no_a : skip past -a ;
#   ptneg : (pfx, use_da, suf)  explicit (antipassive sometimes drops 'da')
#   imp   : optional (pfx, suf) affirmative imperative ; impneg (pfx,use_da,suf)
# ===========================================================================
INTR = {
 '1sg':  dict(apfx='',  asuf=['ng'],        npfx='ɨ', nsuf=['n','ɨŋ'],
              ptneg=('', False, ['ng'])),
 '1du.excl': dict(apfx='', asuf=['c','a'],  npfx='ɨ', nsuf=['ci','n','E'],
              ptsuf=['{a}','ci','a'], ptneg=('', True, ['c','a'])),
 '1pl.excl': dict(apfx='', asuf=['in','E'], npfx='ɨ', nsuf=['im','in','E'], no_a=True,
              ptneg=('', True, ['ŋ','E'])),
 '1du.incl': dict(apfx='', asuf=['ci'],     npfx='ɨ', nsuf=['ci','n'],
              ptneg=('', True, ['ci'])),
 '1pl.incl': dict(apfx='', asuf=['in'],     npfx='ɨ', nsuf=['im','in'], no_a=True,
              ptneg=('', True, ['n'])),
 '2sg':  dict(apfx='tɨ', asuf=[],           npfx='tɨ', nsuf=['na','n'],
              ptneg=('tɨ', True, []),
              imp=('', ['{a}']), impneg=('', True, [])),
 '2du':  dict(apfx='tɨ', asuf=['ci'],       npfx='tɨ', nsuf=['na','n','ci'],
              ptneg=('tɨ', True, ['ci']),
              imp=('', ['{a}','ci']), impneg=('', True, ['ci'])),
 '2pl':  dict(apfx='tɨ', asuf=['in'],       npfx='tɨ', nsuf=['na','minin'], no_a=True,
              ptneg=('tɨ', True, ['nin']),
              imp=('', ['in']), impneg=('', True, ['nin'])),
 '3sg':  dict(apfx='',  asuf=[],            npfx='ɨ', nsuf=['NIN'],
              ptneg=('', False, [])),
 '3du':  dict(apfx='',  asuf=['ci'],        npfx='ɨ', nsuf=['ci','n'],
              ptneg=('', False, ['ci'])),
 '3pl':  dict(apfx='mɨ', asuf=[],           npfx='nɨ', nsuf=['NIN'],
              ptneg=('mɨ', True, [])),
}

VOWELS = set('aeiouɨ')


def agent_of(scen):
    return scen.split('>')[0] if '>' in scen else scen


def _excl(scen):
    """sfx9 E present iff a 1du.excl/1pl.excl participates (NOT for the -ni
    1ns>2 / 2>1ns portmanteau, NOT for 1sg)."""
    parts = scen.split('>')
    return any(p in ('1du.excl', '1pl.excl') for p in parts)


def _piece_surface(p):
    """expand a grid token to its lexd-surface morph (pre-twol)."""
    if p == 'E':
        return '{G}a'
    if p == 'NIN':
        return '{j}in'
    if p == '{a}':
        return '{a}'
    return p


def _fix_1s(pieces):
    """choose the 1s -ŋ allomorph by left context (stem-independent):
       first piece (after stem)        -> 'ŋa'
       after past {a} or a vowel-final  -> 'ŋ'
       (the post-neg-n -ɨŋ is stored explicitly, never via 'ng')."""
    out = []
    for i, p in enumerate(pieces):
        if p != 'ng':
            out.append(p)
            continue
        if i == 0:
            out.append('ŋa')
        else:
            prev = out[-1]
            # da (d{o}) and the past {a} both supply a linking vowel -> bare -ŋ
            if prev in ('{a}', DA) or (prev and prev[-1] in VOWELS):
                out.append('ŋ')
            else:
                out.append('ŋa')
    return out


def _render(pieces):
    """pieces -> '>'-joined lexd surface, with a leading '>' stem boundary."""
    pieces = _fix_1s(pieces)
    surf = [_piece_surface(p) for p in pieces]
    return '>' + '>'.join(surf) if surf else ''


def _pt_suffix(d):
    """PT-AFF suffix pieces for a TRANS/INTR cell (before 1s/render)."""
    if 'ptsuf' in d:
        return list(d['ptsuf'])
    asuf = list(d['asuf'])
    if _no_pt_a(asuf) or d.get('no_a'):
        return asuf
    return ['{a}'] + asuf


TENSE_TAGS = {
    'npst': '<npst>',
    'pst':  '<pst>',
    'imp':  '<imp>',
}


def _tags(kind, scen, tense, pol):
    t = TENSE_TAGS[tense] + ('<neg>' if pol == 'neg' else '')
    if kind == 'intr':
        return t + '<S_' + scen.replace('.', '') + '>'
    a, p = scen.split('>')
    return t + '<A_' + a.replace('.', '') + '><P_' + p.replace('.', '') + '>'


def build_underlying(scen, kind, tense, pol):
    """Return (col1_surface, col2_surface, tags) for one paradigm cell.
    STEM-INDEPENDENT: takes NO verb.  col1 = pre-stem prefix region (incl.
    'man>' for PT-NEG); col2 = post-stem suffix region (leading '>' boundary).
    """
    grid = INTR if kind == 'intr' else TRANS
    if scen not in grid:
        return None
    d = grid[scen]

    if kind == 'tr':
        return _build_tr(scen, d, tense, pol)
    return _build_intr(scen, d, tense, pol)


def _build_tr(scen, d, tense, pol):
    apfx, asuf = d['apfx'], list(d['asuf'])
    npfx, nsuf = d['npfx'], list(d['nsuf'])
    excl = _excl(scen)

    def add_E(pieces):
        # E already encoded in stored lists where present; nothing to do.
        return pieces

    if tense == 'npst' and pol == 'aff':
        col1 = (apfx + '>') if apfx else ''
        return (col1, _render(asuf), _tags('tr', scen, 'npst', 'aff'))
    if tense == 'npst' and pol == 'neg':
        col1 = (npfx + '>') if npfx else ''
        return (col1, _render(nsuf), _tags('tr', scen, 'npst', 'neg'))
    if tense == 'pst' and pol == 'aff':
        col1 = (apfx + '>') if apfx else ''
        return (col1, _render(_pt_suffix(d)), _tags('tr', scen, 'pst', 'aff'))
    if tense == 'pst' and pol == 'neg':
        # periphrastic: man-Σ {apfx}-da-{suffix}.  'da' supplies the linking -a,
        # so strip any leading past {a} / inherent linking 'a' from the suffix.
        pts = _pt_suffix(d)
        if pts and pts[0] in ('{a}', 'a'):
            pts = pts[1:]
        da_pieces = [DA] + pts
        if apfx:
            # ordering C: man-Σ {pfx}-da-...  ('{w}' word gap; '>' would let the
            # stem geminate before a vowel prefix.  space-normalised in test)
            col2 = '{w}' + apfx + _render(da_pieces)
        else:
            col2 = _render(da_pieces)
        return ('man>', col2, _tags('tr', scen, 'pst', 'neg'))
    return None


def _build_intr(scen, d, tense, pol):
    apfx, asuf = d['apfx'], list(d['asuf'])
    npfx, nsuf = d['npfx'], list(d['nsuf'])

    if tense == 'npst' and pol == 'aff':
        col1 = (apfx + '>') if apfx else ''
        return (col1, _render(asuf), _tags('intr', scen, 'npst', 'aff'))
    if tense == 'npst' and pol == 'neg':
        col1 = (npfx + '>') if npfx else ''
        return (col1, _render(nsuf), _tags('intr', scen, 'npst', 'neg'))
    if tense == 'pst' and pol == 'aff':
        col1 = (apfx + '>') if apfx else ''
        return (col1, _render(_pt_suffix(d)), _tags('intr', scen, 'pst', 'aff'))
    if tense == 'pst' and pol == 'neg':
        pfx, use_da, suf = d['ptneg']
        pieces = ([DA] + suf) if use_da else suf
        if pfx:
            col2 = '{w}' + pfx + _render(pieces)
        else:
            col2 = _render(pieces)
        return ('man>', col2, _tags('intr', scen, 'pst', 'neg'))
    if tense == 'imp' and pol == 'aff':
        if 'imp' not in d:
            return None
        pfx, suf = d['imp']
        col1 = (pfx + '>') if pfx else ''
        return (col1, _render(suf), _tags('intr', scen, 'imp', 'aff'))
    if tense == 'imp' and pol == 'neg':
        if 'impneg' not in d:
            return None
        pfx, use_da, suf = d['impneg']
        pieces = ([DA] + suf) if use_da else suf
        if pfx:
            col2 = '>' + pfx + _render(pieces)
        else:
            col2 = _render(pieces)
        return ('man>', col2, _tags('intr', scen, 'imp', 'neg'))
    return None


def analysis_string(lemma, cls, scen, kind, tense, pol):
    built = build_underlying(scen, kind, tense, pol)
    if built is None:
        return None
    _, _, tags = built
    return '%s<v><%s>%s' % (lemma, cls, tags)
