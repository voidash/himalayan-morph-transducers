#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dhi_audit.py — OVERGENERATION / cleanliness audit for the Dhimal FST.

Mirror of build/bantawa-prod/bap_audit.py, adapted to Dhimal's SINGLE-ARGUMENT
(S/A) agreement (King 2009).  Two checks, both must pass after any lexicon or
morphotactics change (e.g. the lexical scale-up that added 6,500+ open-class
entries in the SEPARATE BigRoot/BigVStem lexicons):

A) ILLICIT AGREEMENT BUNDLES (16) — analysis strings whose tag combination does
   NOT exist in the documented grid (dhi_grid.documented_cells): biactantial
   <A_x>/<P_y> bundles (Dhimal has no agent x patient grid), imperious
   portmanteaus outside FUT/IRR, extended aspects without <impf>, affinal on IRR,
   foreign number labels (2du/3du/1sg), and person indices on the index-less
   non-finite/mood cells.  Fed to the GENERATOR each must produce NO surface form
   — the shared, unchanged Agr machine must REJECT them (no overgenerated cells),
   even after the big lexicon doubled the productive verb count.

B) GARBAGE TOKENS (26) — Dhimal-phonotactically-plausible NON-words (real King
   segments, impossible/non-lexical shapes).  Fed to the ANALYZER each must
   return +? (unknown), proving the now-much-larger lexicon (7,936 stems) still
   rejects junk rather than spuriously analysing it.

C) ILLICIT NOMINAL CASE STACKS (9) — over-licensed case combinations that the
   SEPARATE nominal-inflection machine (dhi_noun, case/number §3.2/§3.5) must NOT
   generate: reversed/un-attested stacks, triple stacks, number-after-case,
   doubled case.  Only GEN+LOC and GEN+INST are licensed (§3.5.1).  Fed to the
   GENERATOR each must produce NO surface form, proving the bounded explicit
   pattern lines did not over-license now that 4,185 nouns inflect.

Usage: python3 dhi_audit.py
Exit status 0 iff all 16 illicit bundles AND 9 illicit stacks reject AND all 26
garbage tokens are unknown.
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, 'apertium-dhi.dhi.gen.hfst')
MORF = os.path.join(HERE, 'apertium-dhi.dhi.morf.hfst')

# ---- A) 16 illicit agreement bundles (must NOT generate) -------------------
# Probe lemma 'pa' (regular) is a real productive verb; only the tag block is
# illicit, so any surface output would prove the agreement machine overgenerates.
ILLICIT = [
    'pa<v><regular><irr><1sH>',          # affinal sg absent in IRR (perf/past/impf/fut/inc only)
    'pa<v><regular><perf><1s.2>',        # imperious 1s>2 only in FUT/IRR
    'pa<v><regular><past><1s.2>',        # imperious only FUT/IRR
    'pa<v><regular><prog><perf><1s>',    # extended aspect combines ONLY with impf
    'pa<v><regular><prog><1s>',          # aspect needs <impf> before the person index
    'pa<v><regular><pimpf><perf><1s>',   # pimpf only with impf
    'pa<v><regular><app><perf><3>',      # app only with impf
    'pa<v><regular><perf><2du>',         # foreign number label (Dhimal: 2d)
    'pa<v><regular><perf><1sg>',         # foreign label (Dhimal: 1s)
    'pa<v><regular><perf><3du>',         # no 3du (Dhimal: 3 / 3c)
    'pa<v><regular><inf><1s>',           # infinitive takes no person index
    'pa<v><regular><opt><2s>',           # optative takes no person index
    'pa<v><regular><imp><1s>',           # imperative takes no person index
    'pa<v><regular><fut><1s.2><hon>',    # imperious + honorific undefined
    'pa<v><regular><irr><1sH><hon>',     # IRR has no affinal; 1sH+hon undefined
    'pa<v><regular><perf><A_1sg><P_2sg>',# biactantial A/P bundle — Dhimal is S/A only
]

# ---- B) 26 garbage tokens (must analyse to +?) -----------------------------
# Dhimal-phonotactic-plausible nonsense: real King segments, impossible/
# non-lexical shapes.  None is a valid stem, inflection, infinitive, root or
# closed word in the gold core OR the big (Webonary + King 2009) lexicon.
GARBAGE = [
    'ŋrapŋrap', 'kheʔkheʔkheʔ', 'phulphulphul', 'srakraka', 'glaŋglaŋ',
    'mpʈok', 'ŋkʈrap', 'bʈumbʈum', 'cʈucʈucʈu', 'lkʈaplkʈap', 'tʈamtʈam',
    'khʈokhʈo', 'womwomwom', 'jhujhujhu', 'dhadhadha', 'tʈwoptʈwop', 'rprprp',
    'huhuhuhuhu', 'cakhcakhcakh', 'sokhsokhsokh', 'mraŋmraŋ', 'bhrumbhrum',
    'tʈaʔtʈaʔtʈaʔ', 'ŋolŋolŋol', 'khrapkhrap', 'plawplaw',
]

# ---- C) ILLICIT NOMINAL CASE STACKS (9) — must NOT generate -----------------
# The nominal inflection machine (dhi_noun) is bounded to King's attested
# stacking: number precedes case; the ONLY case-on-case stacks are GEN+LOC and
# GEN+INST in headless NPs (§3.5.1).  Probe noun 'dama' (road) is a real <n><big>
# root, so any surface output for these tag bundles would prove the case machine
# over-licenses stacking.  Each fed to the GENERATOR must produce NO surface.
ILLICIT_NOM = [
    'dama<n><big><loc><gen>',          # reversed: only GEN+LOC licensed, not LOC+GEN
    'dama<n><big><ins><gen>',          # reversed: only GEN+INST, not INST+GEN
    'dama<n><big><dat><loc>',          # DAT does not stack
    'dama<n><big><gen><loc><dat>',     # triple stack (max is two)
    'dama<n><big><loc><pl>',           # number must PRECEDE case, not follow
    'dama<n><big><gen><gen>',          # no doubled case
    'dama<n><big><circ><loc>',         # CIRC does not stack
    'dama<n><big><loc><ins>',          # LOC does not head a stack (only GEN does)
    'dama<n><big><dat><dat>',          # no doubled case
]


def outputs(strings, fst):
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
    print('=== A) illicit agreement bundles must NOT generate (%d) ===' % len(ILLICIT))
    g = outputs(ILLICIT, GEN)
    bad_a = [(q, g[q]) for q in ILLICIT if g.get(q)]
    print('rejected (no surface): %d / %d' % (len(ILLICIT) - len(bad_a), len(ILLICIT)))
    for q, outs in bad_a:
        print('  LEAK %s -> %s' % (q, outs))

    print('=== B) garbage tokens must analyse to +? (%d) ===' % len(GARBAGE))
    a = outputs(GARBAGE, MORF)
    bad_b = [(q, a[q]) for q in GARBAGE if a.get(q)]
    print('unknown (+?): %d / %d' % (len(GARBAGE) - len(bad_b), len(GARBAGE)))
    for q, outs in bad_b:
        print('  ACCEPT %s -> %s' % (q, outs))

    print('=== C) illicit nominal case stacks must NOT generate (%d) ==='
          % len(ILLICIT_NOM))
    c = outputs(ILLICIT_NOM, GEN)
    bad_c = [(q, c[q]) for q in ILLICIT_NOM if c.get(q)]
    print('rejected (no surface): %d / %d'
          % (len(ILLICIT_NOM) - len(bad_c), len(ILLICIT_NOM)))
    for q, outs in bad_c:
        print('  LEAK %s -> %s' % (q, outs))

    ok = (not bad_a) and (not bad_b) and (not bad_c)
    print('\nAUDIT %s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
