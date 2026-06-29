#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tdh_test.py — HELD-OUT validation for the Thulung verb FST.

The CONCRETE full-word gold forms below are transcribed from §7-§8 of
tdh_verb_paradigm.md (decoded: «->ŋ, y->ʉ, £->ɖ, ¢->ʔ).  They are the TEST SET:
the FST (tdh_build.py) was built WITHOUT ever seeing them, only from the abstract
grid + each verb's stem+class.  This script asks the FST to GENERATE each cell
and reports exact-match held-out accuracy with a named-residue breakdown.

Usage:  python3 tdh_test.py [--fails]
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tdh_grid as G

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, 'apertium-tdh.tdh.gen.hfst')

# lemma -> (class, kind)
VERB = {
    'rjamu': ('IIa', 'tr'), 'remmu': ('IIb', 'tr'), 'senmu': ('IIc', 'tr'),
    'lwamu': ('IIIa', 'tr'), 'tsamu': ('IIIb', 'tr'), 'ɖumu': ('IIIc', 'tr'),
    'jalmu': ('I', 'tr'), 'romu': ('IIa', 'tr'), 'bremu': ('IIc', 'tr'),
}

ROWS = G.ROWS
GOLD = []   # (lemma, kind, tense, pol, scen, surface)


def addpara(lemma, npst, pst):
    """A/3s paradigm: 11 rows, NPST then PST surface forms (hyphens removed)."""
    for r, a, p in zip(ROWS, npst, pst):
        scen = '%s>3s' % r
        if a:
            GOLD.append((lemma, 'tr', 'npst', 'aff', scen, a.replace('-', '')))
        if p:
            GOLD.append((lemma, 'tr', 'pst', 'aff', scen, p.replace('-', '')))


# ---- §7.1 Class II ---------------------------------------------------------
addpara('rjamu',
    ['rjak-pu','rja-tsuku','rja-tsi','rja-ku','rjak-i','rja-na','rja-tsi','rja-ni','rjak-ʉ','rja-tsi','rja-mi'],
    ['rjak-to','rjak-tsoko','rjak-tsi','rjak-toko','rjak-ti','rjak-na','rjak-tsi','rjak-ni','rjak-tʉ','rjak-tsi','rja-mri'])
addpara('remmu',
    ['rep-u','rem-tsuku','rem-tsi','rem-ku','rep-i','rem-na','rem-tsi','rem-ni','rep-ʉ','rem-tsi','rem-mi'],
    ['rep-to','rep-tsoko','rep-tsi','rep-ku','rep-ɖi','rep-na','rep-tsi','rep-ni','rep-ɖʉ','rep-tsi','rep-miri'])
addpara('senmu',
    ['seʔ-pu','sen-tsuku','sen-tsi','sen-ku','ser-i','sen-na','sen-tsi','sen-ni','ser-ʉ','sen-tsi','sen-mi'],
    ['set-to','set-tsoko','set-tsi','set-toko','seɖ-ɖi','seɖ-na','set-tsi','seɖ-ni','seɖ-ɖʉ','set-tsi','seʔ-miri'])

# ---- §7.2 Class III --------------------------------------------------------
addpara('lwamu',
    ['la-u','lwa-tsuku','lwa-tsi','lwa-ku','lwas-i','lwa-na','lwa-tsi','lwa-ni','lwas-ʉ','lwa-tsi','lwa-mi'],
    ['la-uto','lwat-tsoko','lwat-tsi','lwat-toko','lwas-ti','lwan-na','lwat-tsi','lwan-ni','lwas-tʉ','lwat-tsi','lwa-mri'])
addpara('tsamu',
    ['tsa-u','tsa-tsuku','tsa-tsi','tsa-ku','tsa-i','tsa-na','tsa-tsi','tsa-ni','tsa-ʉ','tsa-tsi','tsa-mi'],
    ['tsa-uto','tsat-tsoko','tsat-tsi','tsat-toko','tsai-ri','tsan-na','tsat-tsi','tsan-ni','tsai-rʉ','tsat-tsi','tsa-mri'])
addpara('ɖumu',
    ['ɖu-u','ɖu-tsuku','ɖu-tsi','ɖu-ku','ɖuŋ-i','ɖu-na','ɖu-tsi','ɖu-ni','ɖuŋ-ʉ','ɖu-tsi','ɖu-mi'],
    ['ɖu-uto','ɖut-tsoko','ɖut-tsi','ɖut-toko','ɖuŋ-ri','ɖun-na','ɖut-tsi','ɖun-ni','ɖuŋ-rʉ','ɖut-tsi','ɖu-mri'])

# ---- §8 imperative ---------------------------------------------------------
def addimp(lemma, s2s, s2d, s2p):
    for scen, surf in (('2s', s2s), ('2d', s2d), ('2p', s2p)):
        if surf:
            GOLD.append((lemma, 'imp', 'npst', 'aff', scen, surf.replace('-', '')))

addimp('jalmu', 'jal-a', 'jal-tsi', 'jal-ni')
addimp('romu',  'rok-a', 'rok-tsi', 'rok-ni')
addimp('bremu', 'brer-a', 'bret-tsi', 'breɖ-ni')
addimp('remmu', 'rep-ra', None, 'rep-ni')
addimp('ɖumu',  'ɖuŋ-a', 'ɖu-tsi', 'ɖu-ni')

# ---- §2 negation (core-verb attestation) -----------------------------------
GOLD.append(('lwamu', 'tr', 'pst', 'neg', '1pe>3s', 'milwakuwa'))


def run():
    only_fails = '--fails' in sys.argv
    items = []
    for (lemma, kind, tense, pol, scen, surf) in GOLD:
        cls, _ = VERB[lemma]
        ana = G.analysis_string(lemma, cls, scen, kind, tense, pol)
        items.append(((lemma, kind, tense, pol, scen, surf), ana))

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
    for ((lemma, kind, tense, pol, scen, surf), ana) in items:
        n += 1
        bucket = (kind, tense, pol)
        by.setdefault(bucket, [0, 0])
        by[bucket][1] += 1
        outs = gen.get(ana, []) if ana else []
        hit = surf in outs
        if hit:
            ok += 1
            by[bucket][0] += 1
        else:
            fails.append((lemma, kind, tense, pol, scen, surf, outs, ana))

    if not only_fails:
        print('=== Thulung held-out generation accuracy ===')
        print('overall: %d / %d = %.1f%%' % (ok, n, 100.0 * ok / n))
        print()
        print('by paradigm (kind, tense, polarity):')
        for k in sorted(by):
            o, t = by[k]
            print('  %-26s %3d/%3d  %5.1f%%' % (str(k), o, t, 100.0 * o / t))
        print()
    print('=== mismatches (%d) ===' % len(fails))
    for (lemma, kind, tense, pol, scen, surf, outs, ana) in fails:
        got = ','.join(outs) if outs else '(none/+?)'
        print('%-7s %-5s %-4s %-9s gold=%-12s got=%s' %
              (lemma, tense, pol, scen, surf, got))
    return ok, n


if __name__ == '__main__':
    run()
