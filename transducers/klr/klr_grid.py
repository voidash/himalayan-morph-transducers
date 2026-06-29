#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
klr_grid.py — THE ABSTRACT, STEM-INDEPENDENT SOURCE OF TRUTH for Khaling (klr).

Encodes ONLY (klr_verb_paradigm.md):
  * the 9-slot template (§2): one prefix + stem + suffix slots
  * the biactantial agreement grid (§3.2/§3.3): 28 transitive A>P cells and
    11 intransitive S cells, given as ABSTRACT (prefix, stem-treatment LABEL,
    suffix) triples.  NO stem and NO concrete inflected word ever appears here.
  * the per-cell STEM-TREATMENT LABEL (§3.3 "Σ-label" column) — a stem-INDEPENDENT
    grammatical feature naming WHICH alternant the cell selects.  twol turns
    (label + underlying root archiphonemes) into the surface stem; the label is
    realised as the empty string but conditions the morphophonology (§4.2/§4.3).
    This is the "non-local copy via lexd flag" the build requires: the agreement
    machine carries the alternant flag, twol resolves flag+root -> surface.

The concrete gold word-forms (§6) are NEVER read here; they live only in
klr_test.py and are the held-out test set.

LABELS (stem-treatment classes, derived from §3.3 + §4.2/§4.3, NOT from gold):
  NPST:
    Ndb   direct-back     (1s>3 ; -u/-usu/-unu)        final voices, vowel back
    Ndl   direct-long     (2s>3s,3s>3s ; -ʉ)           final voices, CVC vowel long
    Nnl   number-long     (2s>3d/p,3>3d/p ; -su/-nu)   final stays, CVC vowel long
    Ndual dual            (-i/-u dual)                 final affricates / simplifies
    N1p   first-plural    (-ki/-kʌ)                    final fricativises / simplifies
    Nnas  strong-nasal    (2p>3,3>2p,1s>2 ; -ni/-nɛ/-su/-nu) final nasalises (+F)
    Nlen  strong-lenition (2/3>1s,3>2s ; -ŋʌ/none)     final lenites (+F)
  PST (all suffixes carry the -t- past marker):
    Pdir  direct          (1s>3,2s>3,3>3)              vowel long+falling, final drops
    P1p   first-plural    (1p ; -tiki/-tʌkʌ)           final fricativises
    P1s2  1>2             (1s>2 ; -tɛni/-tɛnsu/-tɛnnu) final nasalises (+F)
    Pelse dual/inverse/2  (everything else)            final -> affricate s
  IMP:
    Itr2s tr 2s>3 imperative   ; Idu/Ipl imperative dual/plural ; intransitive
    Ii2s/Ii2d/Ii2p intransitive imperative.  (smaller, partial gold.)
"""

# ---------------------------------------------------------------------------
# TRANSITIVE A>P grid (§3.3, the canonical 28-cell layout).  Each cell:
#   scen -> { tense: (prefix, label, suffix) }
# prefix is 'ʔi' (inverse / 2) or '' ; suffix is the post-stem material whose
# first segment conditions the final-consonant rule (twol).  All three fields
# are stem-INDEPENDENT (identical for every transitive verb).
# ---------------------------------------------------------------------------

# (prefix, npst_label, npst_suf, pst_label, pst_suf)
TRANS = {
    '1s>3s':   ('',   'Ndb',  'u',     'Pdb',   'tʌ'),
    '1s>3d':   ('',   'Ndb',  'usu',   'Pdb',   'tʌsu'),
    '1s>3p':   ('',   'Ndb',  'unu',   'Pdb',   'tʌnu'),
    '1di>3':   ('',   'Ndual','i',     'Pelse', 'iti'),
    '1de>3':   ('',   'Ndual','u',     'Pelse', 'utu'),
    '1pi>3':   ('',   'N1p',  'ki',    'P1p',   'tiki'),
    '1pe>3':   ('',   'N1p',  'kʌ',    'P1p',   'tʌkʌ'),
    '2s>3s':   ('ʔi', 'Ndl',  'ʉ',     'Pdir',  'tɛ'),
    '2s>3d':   ('ʔi', 'Nnl',  'su',    'Pdir',  'tɛsu'),
    '2s>3p':   ('ʔi', 'Nnl',  'nu',    'Pdir',  'tɛnu'),
    '2d>3':    ('ʔi', 'Ndual','i',     'Pelse', 'iti'),
    '2p>3':    ('ʔi', 'Nnas', 'ni',    'Pelse', 'tɛnu'),
    '3s>3s':   ('',   'Ndl',  'ʉ',     'Pdir',  'tɛ'),
    '3>3d':    ('',   'Nnl',  'su',    'Pdir',  'tɛsu'),
    '3>3p':    ('',   'Nnl',  'nu',    'Pdir',  'tɛnu'),
    '2/3s>1s': ('ʔi', 'Nlen', 'ŋʌ',    'Pelse', 'ʌtʌ'),
    '2/3d>1s': ('ʔi', 'Nlen', 'ŋʌsu',  'Pelse', 'ʌtʌsu'),
    '2/3p>1s': ('ʔi', 'Nlen', 'ŋʌnu',  'Pelse', 'ʌtʌnu'),
    '2/3>1di': ('ʔi', 'Ndual','i',     'Pelse', 'iti'),
    '2/3>1de': ('ʔi', 'Ndual','u',     'Pelse', 'utu'),
    '2/3>1pi': ('ʔi', 'N1p',  'ki',    'P1p',   'tiki'),
    '2/3>1pe': ('ʔi', 'N1p',  'kʌ',    'P1p',   'tʌkʌ'),
    '3>2s':    ('ʔi', 'Nlen', '',      'Pelse', 'tɛ'),
    '3>2d':    ('ʔi', 'Ndual','i',     'Pelse', 'iti'),
    '3>2p':    ('ʔi', 'Nnas', 'ni',    'Pelse', 'tɛnu'),
    '1s>2s':   ('',   'Nnas', 'nɛ',    'P1s2',  'tɛni'),
    '1s>2d':   ('',   'Nnas', 'su',    'P1s2',  'tɛnsu'),
    '1s>2p':   ('',   'Nnas', 'nu',    'P1s2',  'tɛnnu'),
}

# Imperative transitive cells (§3.3 note, partial).  tense key 'imp'.
TRANS_IMP = {
    '2s>3':   ('', 'Itr2s', 'e'),
    '2>3d':   ('', 'Ndual', 'ije'),
    '2>3p':   ('', 'Ipl',   'nuje'),
    '2s>1s':  ('', 'Ndual', 'ʌje'),
    '2d>1s':  ('', 'Ndual', 'ʌsuje'),
    '2p>1s':  ('', 'Ndual', 'ʌnuje'),
    '2>1de':  ('', 'Ndual', 'uje'),
    '2>1pe':  ('', 'N1p',   'kʌje'),
}

# ---------------------------------------------------------------------------
# INTRANSITIVE S grid (§3.1).  Same LABEL set as the transitive (proves the
# agreement machine is stem-independent AND transitivity-shared at the
# morphophonology level).  scen -> (prefix, npst_label, npst_suf, pst_label, pst_suf)
# ---------------------------------------------------------------------------
INTR = {
    '1s':   ('',   'Nlen', 'ŋʌ',  'Pelse', 'ʌtʌ'),
    '1di':  ('',   'Ndual','i',   'Pelse', 'iti'),
    '1de':  ('',   'Ndual','u',   'Pelse', 'utu'),
    '1pi':  ('',   'N1p',  'ki',  'P1p',   'tiki'),
    '1pe':  ('',   'N1p',  'kʌ',  'P1p',   'tʌkʌ'),
    '2s':   ('ʔi', 'Nlen', '',    'Pelse', 'tɛ'),
    '2d':   ('ʔi', 'Ndual','i',   'Pelse', 'iti'),
    '2p':   ('ʔi', 'Nnas', 'ni',  'Pelse', 'tɛnu'),
    '3s':   ('',   'Nlen', '',    'Pelse', 'tɛ'),
    '3d':   ('',   'Ndual','i',   'Pelse', 'iti'),
    '3p':   ('',   'Nnas', 'nu',  'Pelse', 'tɛnu'),
}

INTR_IMP = {
    '2s':  ('', 'Ii2s', 'e'),
    '2d':  ('', 'Ndual','ije'),
    '2p':  ('', 'Ipl',  'nuje'),
}

# ---------------------------------------------------------------------------
TENSES = ['npst', 'pst']     # imp added separately per grid


def _tags(scen, kind, tense):
    t = '<%s>' % tense
    if kind == 'intr':
        return t + '<S_' + scen.replace('.', '').replace('/', '').replace('>', '') + '>'
    a, p = scen.split('>')
    return t + '<A_' + a.replace('/', '').replace('.', '') + '><P_' + p.replace('.', '') + '>'


def build_underlying(scen, kind, tense):
    """Return (prefix_surface, label, suffix_surface, tags) for a cell, or None.

    Everything is STEM-INDEPENDENT.  label is the alternant flag consumed by
    twol; prefix/suffix are morphophonemic surface strings.
    """
    grid = INTR if kind == 'intr' else TRANS
    if tense == 'imp':
        igrid = INTR_IMP if kind == 'intr' else TRANS_IMP
        if scen not in igrid:
            return None
        pre, lab, suf = igrid[scen]
        return (pre, lab, suf, _tags(scen, kind, 'imp'))
    if scen not in grid:
        return None
    pre, nlab, nsuf, plab, psuf = grid[scen]
    if tense == 'npst':
        return (pre, nlab, nsuf, _tags(scen, kind, 'npst'))
    if tense == 'pst':
        return (pre, plab, psuf, _tags(scen, kind, 'pst'))
    raise ValueError('tense ' + tense)


def analysis_string(lemma, cls, scen, kind, tense):
    """The exact upper-side (analysis) string the FST expects for a cell."""
    built = build_underlying(scen, kind, tense)
    if built is None:
        return None
    _, _, _, tags = built
    return '%s<v><%s>%s' % (lemma, cls, tags)


# Full list of (scen, kind, tense) cells the machine covers.
def all_cells():
    cells = []
    for scen in TRANS:
        for t in ('npst', 'pst'):
            cells.append((scen, 'tr', t))
    for scen in TRANS_IMP:
        cells.append((scen, 'tr', 'imp'))
    for scen in INTR:
        for t in ('npst', 'pst'):
            cells.append((scen, 'intr', t))
    for scen in INTR_IMP:
        cells.append((scen, 'intr', 'imp'))
    return cells


if __name__ == '__main__':
    c = all_cells()
    print('transitive cells :', sum(1 for x in c if x[1] == 'tr'))
    print('intransitive cells:', sum(1 for x in c if x[1] == 'intr'))
    print('total cells       :', len(c))
    labels = set()
    for (scen, kind, tense) in c:
        b = build_underlying(scen, kind, tense)
        if b:
            labels.add(b[1])
    print('labels used       :', sorted(labels))
