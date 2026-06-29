#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dhi_grid.py — THE ABSTRACT, STEM-INDEPENDENT SOURCE OF TRUTH for Dhimal verbs.

Dhimal (King 2009) finite agreement is SINGLE-ARGUMENT (S/A) nominative: the
verb indexes exactly ONE core argument (intransitive S or transitive A).  There
is ONE person/number dimension crossed with TAM.  This is NOT a biactantial
agent x patient grid (cf. Yakkha).

This module encodes ONLY:
  * the TAM cores            (PERF -hoi, PAST -hi, IMPF -khe, FUT -aŋ~-a,
                              INC -khoi, IRR -dhaŋ~-dha)              §4.7
  * the person/number indices (pre-TAM plural -su / -nha ; post-TAM
                              non-plural -ka/-ga/-ã, -na, -niŋ)        §4.6
  * the number-conditioned affix ORDER (plural index PRECEDES TAM,
                              non-plural index FOLLOWS TAM)            Diagram 7
  * the portmanteau FUSIONS computed COMPOSITIONALLY by rule
        - past aspiration   hi+ga->gha, hi+na->nha, hi+niŋ->nhiŋ
        - imperfective 1s   khe+ka->kha
        - future 1s         nasalisation  a->ã , dha->dhã
        - affinal singular  index -a -> -ya   (ga->gya, na->nya, ...)
  * the extended aspects     PROG -doŋ, PIMPF -gha, APP -sa, PAST-PROG -doŋ-gha
  * the affinal register     dedicated 1sH/2sH portmanteaus, else +nyo  §4.6.12
  * the imperious transitives 1s>2 -niŋ, 3s>2 -nau  (the ONLY tr cells)  §4.6.10
  * mood / nonfinite         INF -li, OPT -ko, adhortative, imperative   §4.10
  * negation                 prefixal  ma- (NEG) / mha-ma- (ABS)          §4.4

NO stem, NO concrete inflected word ever appears here.  Every string below is a
pure agreement/TAM morpheme piece.  dhi_build.py turns these into a single
stem-independent `LEXICON Agr`; the concrete §15 gold word-forms live ONLY in
dhi_test.py and are the held-out test set.

All affix strings are King-romanisation surface with '>' morpheme boundaries
(deleted by twol).  Stem allomorphy ({T} glottal /t/, {K} long-vowel /k/) lives
in the stem and is resolved by twol — never baked here.
"""

# ---------------------------------------------------------------------------
# Person/number inventory (the single agreement dimension).
#   pre  = pre-TAM plural index  (slot +5, PRECEDES the TAM core)
#   post = post-TAM non-plural index (slot +7, FOLLOWS the TAM core)
# ---------------------------------------------------------------------------
PN = [
    # key   pre     post
    ('1s',  None,  '1s'),
    ('1d',  None,  'niŋ'),
    ('1p',  'nha', None),
    ('2s',  None,  'na'),
    ('2d',  None,  'niŋ'),
    ('2p',  'su',  'na'),
    ('3',   None,  None),
    ('3c',  'su',  None),
]
PN_MAP = {k: (pre, post) for (k, pre, post) in PN}

# Affinal singular dedicated portmanteaus: which *base* post-index they fuse
# from (1sH from the 1s index, 2sH from the 2s -na index), §4.6.12.1-2.
AFFINAL_SG = [('1sH', '1s'), ('2sH', 'na')]

# The five TAM that Diagram 7 / Diagram 8 tabulate, plus IRR (§4.7.1.4, §9).
CORE_TAM = ['perf', 'past', 'impf', 'fut', 'inc', 'irr']

# TAM cores (full / final allomorph).
CORE = {
    'perf': 'hoi',
    'past': 'hi',
    'impf': 'khe',
    'fut':  'aŋ',
    'inc':  'khoi',
    'irr':  'dhaŋ',
}
# reduced FUT/IRR allomorph used before a person index or the optative -ko.
RED = {'fut': 'a', 'irr': 'dha'}

# extended derived aspects = aspect prefix + the imperfective agreement series.
ASPECTS = [
    ('prog',     '<prog>',          'doŋ'),
    ('pimpf',    '<pimpf>',         'gha'),
    ('app',      '<app>',           'sa'),
    ('pastprog', '<pstprog>',       'doŋ>gha'),
]


def affinalize(idx):
    """Affinal singular: replace a trailing -a of the index with -ya
    (ga->gya, ka->kya, na->nya, kha->khya, gha->ghya, nha->nhya)."""
    if idx.endswith('a'):
        return idx[:-1] + 'ya'
    return idx


def aspirate_past(post):
    """Past portmanteau: the past -h- aspirates a following consonant index.
    hi+ga->gha, hi+na->nha, hi+niŋ->nhiŋ  (the past core -hi is consumed)."""
    return {'ga': 'gha', 'na': 'nha', 'niŋ': 'nhiŋ'}[post]


def _join(parts):
    return '>'.join(p for p in parts if p)


def realize_1s(tam, affinal):
    """The 1s (and affinal-1s) post-TAM exponent, fused per TAM.  Returns a list
    of surface alternants (FUT 1s has two: nasal -ã and emphatic -aŋ-ka)."""
    if tam == 'perf':
        out = ['hoi>' + ('gya' if affinal else 'ga')]
    elif tam == 'past':
        out = ['ghya' if affinal else 'gha']          # hi+ga fused
    elif tam == 'impf':
        out = ['khya' if affinal else 'kha']          # khe+ka fused
    elif tam == 'inc':
        out = ['khoi>' + ('kya' if affinal else 'ka')]
    elif tam == 'fut':
        if affinal:
            out = ['aŋ>kya']                           # affinal 1s: emphatic only
        else:
            out = ['ã', 'aŋ>ka']                       # nasalisation OR emphatic
    elif tam == 'irr':
        out = ['dhã'] if not affinal else ['dhaŋ>kya']
    else:
        raise ValueError(tam)
    return out


def realize(tam, pre, post, affinal=False):
    """Return the list of surface suffix alternants for one (TAM, pre, post)
    cell, '>'-joined.  This is the compositional heart: pre-index + TAM core +
    post-index, with the documented fusions applied."""
    pre_parts = [pre] if pre else []

    # 1p is UNMARKED in FUT/IRR (= 3): drop the -nha pre-index (§4.6.6 read-off).
    if pre == 'nha' and tam in ('fut', 'irr'):
        pre_parts = []
        post = None

    if post == '1s':
        return [_join(pre_parts + [x]) for x in realize_1s(tam, affinal)]

    if post is None:
        core = CORE[tam]
        outs = [_join(pre_parts + [core])]
        if tam in ('fut', 'irr') and pre != 'su':
            # FUT 3 free variant -a ~ -aŋ (appendix); keep both.
            outs.append(_join(pre_parts + [RED[tam]]))
        elif tam in ('fut', 'irr') and pre == 'su':
            outs.append(_join(pre_parts + [RED[tam]]))
        return outs

    # post is 'niŋ' or 'na'
    if tam == 'past':
        idx = aspirate_past(post)
        if affinal:
            idx = affinalize(idx)
        return [_join(pre_parts + [idx])]
    core = RED[tam] if tam in ('fut', 'irr') else CORE[tam]
    idx = affinalize(post) if affinal else post
    return [_join(pre_parts + [core, idx])]


# ---------------------------------------------------------------------------
# The documented Agr cells.  Each is (tagstr, [surface alternants]).
#   tagstr is the analysis tag block AFTER  lemma<v><class>  and BEFORE polarity
#   (e.g. '<impf><1s>').  No lemma, no stem.
# ---------------------------------------------------------------------------
def documented_cells():
    cells = []

    # --- 1. CORE simple paradigm: 6 TAM x 8 person/number (Diagram 7 / §6) ---
    for tam in CORE_TAM:
        for (k, pre, post) in PN:
            tag = '<%s><%s>' % (tam, k)
            cells.append((tag, realize(tam, pre, post)))

    # --- 2. AFFINAL singular dedicated portmanteaus (Diagram 8) -------------
    #        past 2s also has the more-formal UNFUSED -hi-nya beside fused -nhya
    #        (§4.6.12, King p.131 n.2).
    for tam in ['perf', 'past', 'impf', 'fut', 'inc']:
        for (k, base_post) in AFFINAL_SG:
            tag = '<%s><%s>' % (tam, k)
            alts = realize(tam, None, base_post, affinal=True)
            if tam == 'past' and k == '2sH':
                alts = alts + ['hi>nya']
            cells.append((tag, alts))

    # --- 3. AFFINAL non-singular = standard form + addressee clitic -nyo ----
    #        (every standard person except the two dedicated singulars)
    for tam in ['perf', 'past', 'impf', 'fut', 'inc']:
        for (k, pre, post) in PN:
            tag = '<%s><%s><hon>' % (tam, k)
            alts = [a + '>nyo' for a in realize(tam, pre, post)]
            # past 1d/2d also have the unfused formal -hi-niŋ-nyo (n.2)
            if tam == 'past' and k in ('1d', '2d'):
                alts.append('hi>niŋ>nyo')
            cells.append((tag, alts))

    # --- 4. IMPERIOUS transitive portmanteaus (the ONLY tr cells, §4.6.10) --
    for tam in ['fut', 'irr']:
        core = RED[tam]
        cells.append(('<%s><1s.2>' % tam, [core + '>niŋ']))
        cells.append(('<%s><3s.2>' % tam, [core + '>nau']))

    # --- 5. EXTENDED derived aspects = aspect prefix + IMPF series (§6) -----
    for (akey, atag, apre) in ASPECTS:
        for (k, pre, post) in PN:
            impf_alts = realize('impf', pre, post)
            tag = '%s<impf><%s>' % (atag, k)
            cells.append((tag, [apre + '>' + s for s in impf_alts]))
        # appendix lists affinal-singular extended cells too (e.g. gha-khya)
        for (k, base_post) in AFFINAL_SG:
            impf_alts = realize('impf', None, base_post, affinal=True)
            tag = '%s<impf><%s>' % (atag, k)
            cells.append((tag, [apre + '>' + s for s in impf_alts]))

    # --- 6. MOOD / non-finite (§4.10, §4.2.2) ------------------------------
    cells.append(('<inf>',        ['li']))
    cells.append(('<opt>',        ['a>ko']))        # FUT + OPT, 3rd person
    cells.append(('<adh.dl>',     ['siŋ']))
    cells.append(('<adh.pl>',     ['aine']))        # vowel-onset: exposes coda
    cells.append(('<imp>',        ['']))            # bare-stem imperative
    cells.append(('<imp.dl>',     ['se']))
    cells.append(('<imp.pl>',     ['su']))
    cells.append(('<imp.h>',      ['du']))
    cells.append(('<pol>',        ['ni']))

    return cells


# ---------------------------------------------------------------------------
# Polarity (prefixal): aff (none) / neg ma- / abs mha-ma-  (§4.4)
# ---------------------------------------------------------------------------
POLARITIES = ['aff', 'neg', 'abs']
POL_PREFIX = {'aff': '', 'neg': 'ma>', 'abs': 'mha>ma>'}
POL_TAG = {'aff': '', 'neg': '<neg>', 'abs': '<abs>'}


def analysis_string(lemma, cls, tagstr, pol='aff', deriv_tags=''):
    """The exact upper-side (analysis) string the FST expects for a cell.
       lemma<v><class>{deriv_tags}{tagstr}{poltag}"""
    return '%s<v><%s>%s%s%s' % (lemma, cls, deriv_tags, tagstr, POL_TAG[pol])


if __name__ == '__main__':
    cells = documented_cells()
    print('documented Agr cells: %d' % len(cells))
    for (tag, alts) in cells:
        print('%-28s %s' % (tag, ' | '.join(alts)))
