#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bap_test.py — HELD-OUT validation for the Bantawa verb FST.

The CONCRETE full-word gold forms below are transcribed from Appendix B of
Doornenbal (2009) as quoted in build/bantawa/bantawa_verb_paradigm.md
(B.9 kʰatma transitive §3c; B.10 cama samples; B.2 konma intransitive §3a;
imperatives).  They are the TEST SET: the FST was built WITHOUT ever seeing
them, only from the abstract grid + each verb's stem+class.

Usage:  python3 bap_test.py          (full report)
        python3 bap_test.py --fails  (only mismatches)
"""

import os
import sys
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bap_grid as G

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, 'apertium-bap.bap.gen.hfst')

VERB = {
    'kʰatma': ('cl_1t', 'tr'),
    'cama':   ('cl_3v', 'tr'),
    'konma':  ('cl_3l', 'intr'),
    'tama':   ('cl_3v', 'intr'),
}

GOLD = []  # (verb, kind, tense, pol, scen, surface)


def add(verb, kind, tense, pol, scen, surf):
    GOLD.append((verb, kind, tense, pol, scen, surf))


# ===========================================================================
# B.9  kʰatma  TRANSITIVE  (NPT.AFF | NPT.NEG)  — §3c segmentation
# ===========================================================================
KHAT_NPT = [
 ('1sg>2sg',  'kʰatna',       'ɨkʰatnan'),
 ('1sg>2du',  'kʰatnaci',     'ɨkʰatnancin'),
 ('1sg>2pl',  'kʰatnanin',    'ɨkʰatnaminin'),
 ('1sg>3sg',  'kʰattuŋ',      'ɨkʰatnɨŋ'),
 ('1sg>3nsg', 'kʰattuŋcɨŋ',   'ɨkʰatnɨŋcɨŋ'),
 ('1du.excl>2sg', 'kʰatni',   'ɨkʰatnin'),
 ('1du.excl>3sg', 'kʰatcuʔa', 'ɨkʰatcunka'),
 ('1du.excl>3nsg','kʰatcuciʔa','ɨkʰatcuncinka'),
 ('1pl.excl>3sg', 'kʰattumka', 'ɨkʰattiminka'),
 ('1pl.excl>3nsg','kʰattumcɨmka','ɨkʰattimincinka'),
 ('1du.incl>3sg', 'kʰatcu',   'ɨkʰatcun'),
 ('1du.incl>3nsg','kʰatcuci', 'ɨkʰatcuncin'),
 ('1pl.incl>3sg', 'kʰattum',  'ɨkʰattimin'),
 ('1pl.incl>3nsg','kʰattumcɨm','ɨkʰattimincin'),
 ('2sg>1sg',  'tɨkʰatŋa',     'tɨkʰatnɨŋ'),
 ('2sg>1du',  'tɨkʰatni',     'tɨkʰatniminin'),
 ('2sg>3sg',  'tɨkʰattu',     'tɨkʰatnan'),
 ('2sg>3nsg', 'tɨkʰattuci',   'tɨkʰatnancin'),
 ('2du>1sg',  'tɨkʰatŋaŋcɨŋ', 'tɨkʰatnɨŋcɨŋ'),
 ('2du>3sg',  'tɨkʰatcu',     'tɨkʰatnancin'),
 ('2du>3nsg', 'tɨkʰatcuci',   'tɨkʰatnancinan'),
 ('2pl>1sg',  'tɨkʰatŋaŋnɨŋ', 'tɨkʰatnɨŋmɨnɨŋ'),
 ('2pl>3sg',  'tɨkʰattum',    'tɨkʰatnaminin'),
 ('2pl>3nsg', 'tɨkʰattumcum', 'tɨkʰatnannimincin'),
 ('3sg>1sg',  'ɨkʰatŋa',      'ɨkʰatnɨŋ'),
 ('3sg>1du',  'nɨkʰattaciʔa', 'nɨkʰatcinka'),
 ('3sg>1pl',  'nɨkʰattinka',  'nɨkʰattiminka'),
 ('3sg>1du.incl', 'nɨkʰatci', 'nɨkʰatcin'),
 ('3sg>1pl.incl', 'mɨkʰat',   'mɨkʰatnin'),
 ('3sg>2sg',  'nɨkʰat',       'nɨkʰatnan'),
 ('3sg>2du',  'nɨkʰatci',     'nɨkʰatnancin'),
 ('3sg>2pl',  'nɨkʰattin',    'nɨkʰatnaminin'),
 ('3sg>3sg',  'kʰattu',       'ɨkʰattun'),
 ('3sg>3nsg', 'kʰattuci',     'ɨkʰattuncin'),
 ('3du>1sg',  'ɨkʰatŋaŋcɨŋ',  'ɨkʰatnɨŋcɨŋ'),
 ('3du>1du',  'nɨkʰattaciʔa', 'nɨkʰatcinka'),
 ('3du>1pl',  'nɨkʰattinka',  'nɨkʰattiminka'),
 ('3du>3sg',  'ɨkʰatcu',      'ɨkʰatcun'),
 ('3du>3nsg', 'ɨkʰatcuci',    'ɨkʰatcuncin'),
 ('3pl>1sg',  'nɨkʰatŋa',     'nɨkʰatnɨŋ'),
 ('3pl>3sg',  'ɨkʰat',        'nɨkʰattun'),
 ('3pl>3nsg', 'mɨkʰattuci',   'nɨkʰattuncin'),
]
for scen, aff, neg in KHAT_NPT:
    add('kʰatma', 'tr', 'npst', 'aff', scen, aff)
    add('kʰatma', 'tr', 'npst', 'neg', scen, neg)

# B.9 kʰatma  PT.AFF | PT.NEG  (§3c second block)
KHAT_PT = [
 ('1sg>2sg',  'kʰatna',       'mankʰatdana'),
 ('1sg>3sg',  'kʰattuŋ',      'mankʰatdoŋ'),
 ('1sg>3nsg', 'kʰattuŋcɨŋ',   'mankʰatdoŋcɨŋ'),
 ('1du.excl>3sg', 'kʰattacuʔa','mankʰatdacuʔa'),
 ('1pl.excl>3sg', 'kʰattumka', 'mankʰatdomka'),
 ('1du.incl>3sg', 'kʰattacu',  'mankʰatdacu'),
 ('1pl.incl>3sg', 'kʰattum',   'mankʰatdom'),
 ('2sg>1sg',  'tɨkʰattaŋ',    'mankʰat tɨdaŋ'),
 ('2sg>3sg',  'tɨkʰattu',     'mankʰat tɨdo'),
 ('2du>1sg',  'tɨkʰattaŋcɨŋ', 'mankʰat tɨdaŋcɨŋ'),
 ('2pl>3sg',  'tɨkʰattum',    'mankʰat tɨdom'),
 ('3sg>1sg',  'ɨkʰattaŋ',     'mankʰat ɨdaŋ'),
 ('3sg>1du',  'nɨkʰattaciʔa', 'mankʰat nɨdaciʔa'),
 ('3sg>1pl.incl', 'mɨkʰatta', 'mankʰat mɨda'),
 ('3sg>2sg',  'nɨkʰatta',     'mankʰat nɨda'),
 ('3sg>3sg',  'kʰattu',       'mankʰatdo'),
 ('3sg>3nsg', 'kʰattuci',     'mankʰatdoci'),
 ('3du>3sg',  'ɨkʰattacu',    'mankʰat ɨdacu'),
 ('3pl>1sg',  'nɨkʰattaŋ',    'mankʰat nɨdaŋ'),
 ('3pl>3sg',  'ɨkʰatta',      'mankʰat ɨda'),
 ('3pl>3nsg', 'mɨkʰattuci',   'mankʰat mɨdoci'),
]
for scen, aff, neg in KHAT_PT:
    add('kʰatma', 'tr', 'pst', 'aff', scen, aff)
    add('kʰatma', 'tr', 'pst', 'neg', scen, neg)

# ===========================================================================
# B.10  cama  TRANSITIVE samples (§7 held-out gold lines + §3c notes)
# ===========================================================================
add('cama', 'tr', 'pst',  'aff', '1sg>3sg', 'coŋ')      # ca+u->co +ŋ  (B.10/§3c)
add('cama', 'tr', 'npst', 'neg', '3sg>3sg', 'ɨcan')     # ɨ-ca-n        (§7)
add('cama', 'tr', 'npst', 'aff', '3pl>3nsg', 'mɨcaci')  # mɨ-ca-ci      (§7)

# ===========================================================================
# B.2  konma  INTRANSITIVE  (§3a concrete: 1s, 3s, 3p + 2s IMP)
# ===========================================================================
# (P NPT | N NPT | P PT | N PT)
KON = [
 ('1sg', 'konŋa', 'ɨkonnɨŋ', 'kolaŋ', 'mankonŋa'),
 ('3sg', 'kon',   'ɨkonnin', 'kola',  'mankon'),
 ('3pl', 'mɨkon', 'nɨkonnin','mɨkola','mankonmɨda'),
]
for scen, pnpt, nnpt, ppt, npt in KON:
    add('konma', 'intr', 'npst', 'aff', scen, pnpt)
    add('konma', 'intr', 'npst', 'neg', scen, nnpt)
    add('konma', 'intr', 'pst',  'aff', scen, ppt)
    add('konma', 'intr', 'pst',  'neg', scen, npt)
add('konma', 'intr', 'imp', 'aff', '2sg', 'kola')
add('konma', 'intr', 'imp', 'neg', '2sg', 'mankonda')


def norm(s):
    return s.replace(' ', '')


def run():
    only_fails = '--fails' in sys.argv
    items = []
    for (verb, kind, tense, pol, scen, surf) in GOLD:
        cls, _ = VERB[verb]
        ana = G.analysis_string(verb, cls, scen, kind, tense, pol)
        items.append(((verb, kind, tense, pol, scen, surf), ana))

    queries = '\n'.join(a for (_, a) in items if a) + '\n'
    res = subprocess.run(['hfst-lookup', '-q', GEN], input=queries,
                         capture_output=True, text=True)
    gen = {}
    for line in res.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split('\t')
        if len(parts) >= 2:
            inp, out = parts[0], parts[1]
            if out.endswith('+?'):
                gen.setdefault(inp, [])
            else:
                gen.setdefault(inp, []).append(out)

    n = ok = 0
    fails = []
    by = {}
    for ((verb, kind, tense, pol, scen, surf), ana) in items:
        n += 1
        key = (tense, pol)
        by.setdefault(key, [0, 0])
        by[key][1] += 1
        outs = gen.get(ana, []) if ana else []
        gold = {norm(g) for g in surf.split('|')}
        hit = any(norm(o) in gold for o in outs)
        if hit:
            ok += 1
            by[key][0] += 1
        else:
            fails.append((verb, tense, pol, scen, surf, outs, ana))

    if not only_fails:
        print('=== held-out generation accuracy ===')
        print('overall: %d / %d = %.1f%%' % (ok, n, 100.0 * ok / n))
        print()
        print('by paradigm (tense, polarity):')
        for k in sorted(by):
            o, t = by[k]
            print('  %-16s %3d/%3d  %5.1f%%' % (str(k), o, t, 100.0 * o / t))
        print()
    print('=== mismatches (%d) ===' % len(fails))
    for (verb, tense, pol, scen, surf, outs, ana) in fails:
        got = ','.join(outs) if outs else '(none/+?)'
        print('%-7s %-5s %-4s %-14s gold=%-16s got=%s' %
              (verb, tense, pol, scen, surf, got))
    return ok, n


if __name__ == '__main__':
    run()
