#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
suz_audit.py — OVERGENERATION / cleanliness audit for the Sunwar (suz) FST,
mirroring build/bantawa-prod/bap_audit.py but adapted to Sunwar's SUBJECT-
conjugation architecture (no biactantial agent×patient grid).

Two checks (both must pass after any lexicon/morphotactics change):

A) ILLICIT AGREEMENT / TAM BUNDLES (16) — analysis strings whose cell does NOT
   exist in the abstract grid (suz_grid.py): the affirmative honorific dual
   <3dh> (Borchers "n.a." in the affirmative), the C3-only <simplex> applied to
   another conjugation, an imperative on a non-2nd person / with negative or
   non-imperative person, and non-existent person/TAM labels.  Fed to the
   GENERATOR, each must produce NO surface form: the shared agreement machine
   must REJECT them, proving it does not overgenerate cells even after the
   lexical scale-up wired 60 new verbs through it.

B) GARBAGE TOKENS (28) — Sunwar-phonotactic-plausible NON-words built from real
   Borchers segments (ṅ ʃ ʔ ḷ ...) in impossible / non-lexical shapes.  Fed to
   the ANALYZER, each must return +? (unknown).  Proves the scaled lexicon
   (5289 roots + 60 inflecting verbs) still rejects junk rather than spuriously
   analysing it.

Usage: python3 suz_audit.py
Exit status 0 iff all 16 rejected AND all 28 unknown.
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, 'apertium-suz.suz.gen.hfst')
MORF = os.path.join(HERE, 'apertium-suz.suz.morf.hfst')

# ---- A) illicit agreement / TAM bundles (must NOT generate) -----------------
# (1) the original 16 verb-agreement / TAM bundles, PLUS (2) nominal bundles
# that the constrained case/number machine must REJECT: case-on-case STACKING
# (Sunwar attests none), case-before-number ordering, double number, a possessive
# prefix bundle (Sunwar has no possessive morphology), and non-existent cases.
ILLICIT = [
    'gyap<v><C1vt><pt><aff><3dh>',        # 3dh affirmative is n.a. (neg only)
    'gyap<v><C1vt><npt><aff><3dh>',        # 3dh affirmative n.a.
    'bā<v><C4vi><npt><aff><3dh>',          # 3dh affirmative n.a.
    'bā<v><C4vi><pt><aff><3dh>',           # 3dh affirmative n.a.
    'pa<v><C2vt><pt><aff><3dh>',           # 3dh affirmative n.a.
    'pḷẽ<v><C3vt><npt><aff><3dh>',         # 3dh affirmative n.a.
    'gyap<v><C1vt><simplex><aff><3s>',     # simplex is C3vt-only
    'cine<v><C2vt><simplex><aff><2s>',     # simplex is C3vt-only
    'ʃosi<v><C5vr><simplex><aff><3s>',     # simplex is C3vt-only
    'gyap<v><C1vt><imp><aff><3s>',         # imperative is 2nd person only
    'gyap<v><C1vt><imp><aff><1s>',         # imperative is 2nd person only
    'gyap<v><C1vt><imp><neg><2s>',         # imperative is affirmative only
    'gyap<v><C1vt><npt><aff><1pe>',        # no exclusive 1pe person label
    'gyap<v><C1vt><pt><aff><4s>',          # no 4th person
    'gyap<v><C1vt><fut><aff><3s>',         # <fut> is a DerivPost slot, not a tense
    'gyap<v><C1vt><cond><aff><3s>',        # no conditional tense in the grid
    # ---- nominal overgeneration (case/number machine must reject) ----
    'acā<n><ins><gen>',                    # CASE STACKING (no stacking in Sunwar)
    'acā<n><gen><ins>',                    # case stacking, other order
    'acā<n><obj><poss>',                   # case stacking
    'acā<n><abl><obj>',                    # case stacking
    'acā<n><obj><du>',                     # case BEFORE number (wrong order)
    'acā<n><poss><pl>',                    # case before number
    'acā<n><du><pl>',                      # two number markers
    'acā<n><pl><du>',                      # two number markers
    'go<prn><ins><obj>',                   # pronoun case stacking
    'go<prn><obj><du>',                    # pronoun case before number
    'acā<n><px1sg>',                       # NO possessive morphology in Sunwar
    'acā<n><nom>',                         # non-existent case
    'acā<n><erg>',                         # non-existent case label (it is <ins>)
]

# ---- B) garbage tokens (must analyse to +?) --------------------------------
# original 28 non-words, PLUS garbage stems carrying a real nominal case/number
# or non-finite suffix: the new affix machine must NOT rescue a non-root stem
# (proves number/case/non-finite attach only to genuine roots, not to junk).
GARBAGE = [
    'ptkptk', 'tkaptkap', 'ksrap', 'pkt', 'srk', 'ṅṅṅ', 'ʔʔʔ', 'ḷḷḷ',
    'kakakaka', 'pupupupu', 'titititi', 'momomomo', 'brbrbr', 'kḷkḷkḷ',
    'ʃʃʃ', 'soscos', 'jojojojo', 'dededede', 'tʔkʔ', 'ṅkrap', 'spsp',
    'ḷaḷaḷaḷa', 'cʔcʔcʔ', 'gdgdgd', 'ṅaṅaṅaṅa', 'kwakwakwa', 'glaṅglaṅ',
    'rprprp',
    # garbage stem + genuine nominal/non-finite affix -> must still be +?
    'ptkmi', 'srkkali', 'pktke', 'ṅṅṅṅa', 'tkapla', 'ksrapniʃi',
    'pktpuki', 'srkca', 'ptkʃo', 'soscosca', 'glaṅmi', 'rprpkali',
]

# ---- C) POSITIVE acceptance: well-formed inflected nominals + non-finite verb
# forms MUST analyse (NOT +?) — proves the new SEPARATE machine actually fires.
WELLFORMED = [
    'acāmi', 'acākali', 'acāke', 'acāṅa', 'acāpuki', 'acāniʃi', 'acāpukimi',
    'mekokali', 'gopuki',                  # noun+case / number / pronoun+case
    'gyapca', 'bāca', 'cineca', 'paca',    # infinitive (citation) forms
    'gyapo', 'magyapo', 'gyapci',          # verbal noun (incl. neg) + temporal
]


def lookup(strings, fst):
    res = subprocess.run(['hfst-lookup', '-q', fst],
                         input='\n'.join(strings) + '\n',
                         capture_output=True, text=True)
    out = {}
    for line in res.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split('\t')
        if len(parts) < 2:
            continue
        inp, val = parts[0], parts[1]
        if val.endswith('+?'):
            out.setdefault(inp, [])
        else:
            out.setdefault(inp, []).append(val)
    return out


def main():
    print('=== A) illicit bundles must NOT generate (%d) ===' % len(ILLICIT))
    g = lookup(ILLICIT, GEN)
    bad_a = [(q, g.get(q, [])) for q in ILLICIT if g.get(q, [])]
    print('rejected (no surface): %d / %d' % (len(ILLICIT) - len(bad_a),
                                              len(ILLICIT)))
    for q, outs in bad_a:
        print('  LEAK %s -> %s' % (q, outs))

    print('=== B) garbage tokens must analyse to +? (%d) ===' % len(GARBAGE))
    a = lookup(GARBAGE, MORF)
    bad_b = [(q, a.get(q, [])) for q in GARBAGE if a.get(q, [])]
    print('unknown (+?): %d / %d' % (len(GARBAGE) - len(bad_b), len(GARBAGE)))
    for q, outs in bad_b:
        print('  ACCEPT %s -> %s' % (q, outs))

    print('=== C) well-formed inflected forms must ANALYSE (%d) ==='
          % len(WELLFORMED))
    w = lookup(WELLFORMED, MORF)
    bad_c = [q for q in WELLFORMED if not w.get(q, [])]
    print('analysed: %d / %d' % (len(WELLFORMED) - len(bad_c), len(WELLFORMED)))
    for q in bad_c:
        print('  REJECT %s -> (none/+?)' % q)

    ok = (not bad_a) and (not bad_b) and (not bad_c)
    print('\nAUDIT %s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
