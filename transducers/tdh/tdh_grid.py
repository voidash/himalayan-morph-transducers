#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tdh_grid.py — THE ABSTRACT, STEM-INDEPENDENT SOURCE OF TRUTH for Thulung (tdh).

Encodes ONLY:
  * the biactantial A x P x TAM portmanteau agreement grid of ABSTRACT
    person/number/tense suffix strings (Tables 1-3 of tdh_verb_paradigm.md) --
    morpheme pieces only, NO stem, NO inflected word ever appears here;
  * the stem-allomorph SELECTION tables (Tables 4-5: which stem 1/2/3 a given
    cell uses, keyed by class + person/number + tense + transitivity);
  * the negation circuit (prefix mi-, + irrealis as past exponent, §2);
  * the imperative (§8).

tdh_build.py turns this into a stem-independent multi-column lexd (apertium-lif
Agr technique).  The concrete inflected gold word-forms (§7) are NEVER read here;
they live only in tdh_test.py and are the held-out test set.

Suffix strings carry archiphonemes resolved by twol:
  {p}  1s>3s NPST linking p  (-> 0 after a labial p/m or a vowel, else p)
  {U}  1s>3s PST 3P vowel before -to  (-> u after a vowel stem, else 0)
  {T}  PAST -t augment  (-> t / k s t c _ ; ɖ / p ʔ _ ; r / i ŋ l r _ ; n / _ n)
  {i}  3p>3s PST epenthetic i in -m{i}ri (-> i after a consonant, else 0)
'>'  is the morpheme boundary (deleted by twol).
"""

# ---------------------------------------------------------------------------
# Person/number rows in canonical table order.
# ---------------------------------------------------------------------------
ROWS = ['1s', '1de', '1di', '1pe', '1pi', '2s', '2d', '2p', '3s', '3d', '3p']

# ===========================================================================
# TABLE 1 — INTRANSITIVE  (S + TAM portmanteau).  Abstract suffix strings.
# ===========================================================================
INTR_NPST = {
    '1s': 'ŋu',                        # intransitive 1s is -ŋu (not the -u of tr.)
    '1de': 'tsuku', '1di': 'tsi', '1pe': 'ku', '1pi': 'ɖi',
    '2s': 'na', '2d': 'tsi', '2p': 'ni',
    '3s': '', '3d': 'tsi', '3p': 'mi',
}
INTR_PST = {
    '1s': 'ŋoro', '1de': 'tsoko', '1di': 'tsi', '1pe': 'toko', '1pi': 'ɖi',
    '2s': 'na', '2d': 'tsi', '2p': 'ni',
    '3s': '{T}a', '3d': 'tsi', '3p': 'miri',
}

# ===========================================================================
# TABLE 2/3 — TRANSITIVE, the fully documented A/3s patient column.
# These are the cells for which §7 gives concrete gold word-forms.
# Abstract suffix morpheme strings (archiphonemes only).
# ===========================================================================
TR3S_NPST = {
    '1s': '{p}u', '1de': 'tsuku', '1di': 'tsi', '1pe': 'ku', '1pi': 'i',
    '2s': 'na', '2d': 'tsi', '2p': 'ni',
    '3s': 'ʉ', '3d': 'tsi', '3p': 'mi',
}
TR3S_PST = {
    '1s': '{U}to', '1de': 'tsoko', '1di': 'tsi', '1pe': 'toko', '1pi': '{T}i',
    '2s': 'na', '2d': 'tsi', '2p': 'ni',
    '3s': '{T}ʉ', '3d': 'tsi', '3p': 'm{i}ri',
}

# ===========================================================================
# TABLE 2/3 — the rest of the biactantial grid (other patient columns), for
# COVERAGE.  No concrete gold word exists for these in this 25pp source, so they
# are generated but not in the held-out count.  Suffix strings transcribed
# verbatim from the decoded tables (morpheme pieces, abstract).  '/' = printed
# free variants (both accepted).  Empty entries = [gap], silently skipped.
# Keyed (agent, patient).
# ===========================================================================
TR_NPST = {
    ('1s', '2s'): 'ni', ('1s', '2d'): 'nitsi', ('1s', '2p'): 'nini',
    ('1s', '3d'): 'utsi', ('1s', '3p'): 'umi',
    ('1de', '2s'): 'tsuku',
    ('1di', '3s'): 'tsi',
    ('1pe', '2s'): 'ku',
    ('1pi', '3s'): 'i', ('1pi', '3d'): 'itsi', ('1pi', '3p'): 'i',
    ('2s', '1s'): 'ŋi', ('2s', '1de'): 'ŋitsi/tsiki', ('2s', '1pe'): 'ki',
    ('2d', '1s'): 'ŋitsi', ('2d', '1de'): 'tsiki', ('2d', '1di'): 'tsiki',
    ('2p', '1s'): 'ŋini', ('2p', '1de'): 'kini', ('2p', '1di'): 'kini',
    ('3s', '1s'): 'ŋi', ('3s', '1de'): 'ŋitsi/tsiki', ('3s', '1di'): 'tsiki',
    ('3s', '1pe'): 'ki', ('3s', '1pi'): 'sa', ('3s', '2s'): 'na', ('3s', '2d'): 'na',
    ('3s', '2p'): 'nimi', ('3s', '3d'): 'ʉtsi', ('3s', '3p'): 'ʉmi',
    ('3d', '1s'): 'ŋitsi', ('3d', '1de'): 'ŋitsi/tsiki', ('3d', '1di'): 'sa',
    ('3d', '1pe'): 'sa/kini', ('3d', '1pi'): 'sami', ('3d', '2s'): 'natsi',
    ('3d', '2d'): 'natsi', ('3d', '2p'): 'nimi/nitsi', ('3d', '3d'): 'ʉtsi', ('3d', '3p'): 'ʉtsi',
    ('3p', '1s'): 'ŋimi', ('3p', '1de'): 'tsiki', ('3p', '1di'): 'sami',
    ('3p', '1pe'): 'sami/kimi', ('3p', '1pi'): 'sami', ('3p', '2s'): 'nami',
    ('3p', '2d'): 'nitsi/natsimi', ('3p', '2p'): 'nimi', ('3p', '3d'): 'ʉtsi/mi', ('3p', '3p'): 'mi',
}
TR_PST = {
    ('1s', '2s'): 'ni', ('1s', '2d'): 'nitsi', ('1s', '2p'): 'nini',
    ('1s', '3d'): 'totsi', ('1s', '3p'): 'tomi',
    ('1de', '2s'): 'tsoko',
    ('1di', '3s'): 'tsi',
    ('1pe', '2s'): 'toko',
    ('1pi', '3s'): 'li',
    ('2s', '1s'): 'ŋiri', ('2s', '1de'): 'tsiki', ('2s', '1pe'): 'tiki',
    ('2d', '1s'): 'ŋiritsi', ('2d', '1de'): 'tsiki',
    ('2p', '1s'): 'ŋirini', ('2p', '1de'): 'tiki/tsiki',
    ('3s', '1s'): 'ŋiri', ('3s', '1de'): 'tsiki', ('3s', '1di'): 'tsiki/saɖɖatsi',
    ('3s', '1pe'): 'tiki', ('3s', '1pi'): 'saɖɖa', ('3s', '2s'): 'na', ('3s', '2d'): 'natsi',
    ('3s', '2p'): 'nimi', ('3s', '3d'): 'lʉtsi', ('3s', '3p'): 'lʉmi',
    ('3d', '1s'): 'ŋiritsi', ('3d', '1de'): 'tsiki', ('3d', '1di'): 'saɖɖatsi',
    ('3d', '1pe'): 'tiki', ('3d', '1pi'): 'saɖɖa', ('3d', '2s'): 'natsi',
    ('3d', '2d'): 'natsi', ('3d', '3d'): 'lʉtsi', ('3d', '3p'): 'lʉmi',
    ('3p', '1s'): 'ŋirimi', ('3p', '1de'): 'tsikimi', ('3p', '1di'): 'saɖɖami',
    ('3p', '1pe'): 'tikimi', ('3p', '1pi'): 'saɖɖami', ('3p', '2s'): 'nami',
    ('3p', '2d'): 'natsimi', ('3p', '2p'): 'nimi', ('3p', '3d'): 'miri', ('3p', '3p'): 'miri',
}
# Big 3-patient past portmanteaux for the 3rd-person-agent rows: -lʉ etc.
TR_PST[('3s', '3s')] = 'lʉ'
TR_PST[('3d', '3s')] = 'lʉtsi'
TR_PST[('3p', '3s')] = 'miri'
TR_NPST[('3s', '3s')] = 'ʉ'
TR_NPST[('3d', '3s')] = 'ʉtsi'
TR_NPST[('3p', '3s')] = 'mi'

# ===========================================================================
# IMPERATIVE (§8).  Built on stem1 (2s), stem2 (2d/2p).  -a / -tsi / -ni;
# class IIb takes -ra for the 2s.  Encoded as suffix strings.
# ===========================================================================
IMP = {'2s': 'a', '2d': 'tsi', '2p': 'ni'}

# ===========================================================================
# STEM SELECTION  (Tables 4-5).  stem_role(cls, row, tense, kind) -> 'S1'|'S2'|'S3'.
# class keys: 'I','IIa','IIb','IIc','IIIa','IIIb','IIIc'.
# tense in {'npst','pst'} ; kind in {'tr','intr'}.
# ===========================================================================
# Table 4 (class II): (tr.npst, tr.pst, intr.npst, intr.pst) stem numbers.
_T4 = {
    '1s':  (1, 1, 2, 2), '1de': (2, 1, 2, 1), '1di': (2, 1, 2, 1),
    '1pe': (2, 1, 2, 1), '1pi': (1, 1, 1, 1), '2s':  (2, 1, 2, 1),
    '2d':  (2, 1, 2, 1), '2p':  (2, 1, 2, 1), '3s':  (1, 1, 2, 1),
    '3d':  (2, 1, 2, 1), '3p':  (2, 2, 2, 2),
}
# Table 5 (class III): stem numbers (3 = stem2 + past -t).
_T5 = {
    '1s':  (2, 2, 2, 2), '1de': (2, 3, 2, 3), '1di': (2, 3, 2, 3),
    '1pe': (2, 3, 2, 3), '1pi': (1, 1, 1, 1), '2s':  (2, 3, 2, 3),
    '2d':  (2, 3, 2, 3), '2p':  (2, 3, 2, 3), '3s':  (1, 1, 2, 3),
    '3d':  (2, 3, 2, 3), '3p':  (2, 2, 2, 2),
}
# class IIc has 3 stems and behaves like class III for the past (set/seɖ stem3).
_T_IIc = dict(_T5)
_T_IIc['1s'] = (1, 3, 2, 3)   # IIc 1s npst uses stem1 (seʔ-pu); pst stem3 (set-to)
_T_IIc['3s'] = (1, 1, 2, 3)   # IIc 3s npst stem1 (ser-ʉ); pst stem1 (seɖ-ɖʉ)
_T_IIc['3p'] = (2, 1, 2, 2)   # IIc 3p npst stem2 (sen-mi); pst stem1 (seʔ-miri)


def stem_role(cls, row, tense, kind):
    """Return 'S1'|'S2'|'S3' for a cell, from Tables 4-5."""
    if cls == 'I':
        return 'S1'                       # invariant
    if cls.startswith('III'):
        tab = _T5
    elif cls == 'IIc':
        tab = _T_IIc
    else:
        tab = _T4
    idx = {'tr': {'npst': 0, 'pst': 1}, 'intr': {'npst': 2, 'pst': 3}}[kind][tense]
    n = tab[row][idx]
    return 'S%d' % n


# ===========================================================================
# CLASS membership of the stem lexicons (which VStem sub-lexicon a class goes
# to) and whether a class has a real stem3.
# ===========================================================================
def stem_lexicon_of(cls):
    if cls == 'I':
        return 'VStemI'
    if cls in ('IIa', 'IIb'):
        return 'VStemII'
    if cls == 'IIc':
        return 'VStemIIc'
    return 'VStemIII'


# ===========================================================================
# TAGS
# ===========================================================================
def tense_tag(tense):
    return {'npst': '<npst>', 'pst': '<pst>'}[tense]


def cell_tags(kind, row=None, agent=None, patient=None):
    if kind == 'intr':
        return '<S_%s>' % row
    return '<A_%s><P_%s>' % (agent, patient)


# ===========================================================================
# BUILD UNDERLYING  — stem-independent prefix/suffix/tags for one cell.
# Returns (prefix_underlying, suffix_underlying, analysis_tags) or None.
# kind: 'tr'|'intr'|'imp'.  For 'tr', scen='A>P'; for 'intr'/'imp', scen=row.
# ===========================================================================
def build_underlying(cls, scen, kind, tense, pol):
    neg = (pol == 'neg')

    if kind == 'imp':
        if scen not in IMP:
            return None
        suf = IMP[scen]
        # IIb 2s imperative is -ra (the labial stem rep- + -ra)
        if cls == 'IIb' and scen == '2s':
            suf = 'ra'
        tags = '<imp>' + cell_tags('intr', row=scen)
        prefix = 'mi' if neg else ''
        return (prefix, suf, '<imp>' + ('<neg>' if neg else '') + cell_tags('intr', row=scen))

    if kind == 'intr':
        if scen not in ROWS:
            return None
        # negation uses the NON-PAST agreement column regardless of tense (§2)
        eff_tense = 'npst' if neg else tense
        table = INTR_NPST if eff_tense == 'npst' else INTR_PST
        suf = table[scen]
        tags = tense_tag(tense) + ('<neg>' if neg else '') + cell_tags('intr', row=scen)
    else:
        a, p = scen.split('>')
        eff_tense = 'npst' if neg else tense
        if p == '3s':
            table = TR3S_NPST if eff_tense == 'npst' else TR3S_PST
            if a not in table:
                return None
            suf = table[a]
        else:
            table = TR_NPST if eff_tense == 'npst' else TR_PST
            if (a, p) not in table:
                return None
            suf = table[(a, p)]
        tags = tense_tag(tense) + ('<neg>' if neg else '') + cell_tags('tr', agent=a, patient=p)

    # negation: prefix mi-, and the irrealis -wa as the PAST exponent (§2).
    prefix = 'mi' if neg else ''
    if neg and tense == 'pst':
        # irrealis -wa is the past-tense exponent under negation (§2, §6.6.1)
        suf = (suf + '>' if suf else '') + 'wa'

    return (prefix, suf, tags)


def analysis_string(lemma, cls, scen, kind, tense, pol):
    built = build_underlying(cls, scen, kind, tense, pol)
    if built is None:
        return None
    _, _, tags = built
    return '%s<v><%s>%s' % (lemma, cls, tags)
