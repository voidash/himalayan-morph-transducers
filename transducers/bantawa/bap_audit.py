#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bap_audit.py — OVERGENERATION / cleanliness audit for the Bantawa FST.

Two checks (both must pass after any lexicon/morphotactics change):

A) ILLICIT AGREEMENT BUNDLES (16) — analysis strings whose <A_x>/<P_y> person
   combination does NOT exist in the biactantial grid (reflexive 1>1 / 2>2, the
   collapsed 3du/3pl PATIENT that must surface as <P_3nsg>, and non-agent person
   labels).  Fed to the GENERATOR, each must produce NO surface form: the shared
   agreement machine must REJECT them, proving it does not overgenerate cells.

B) GARBAGE TOKENS (28) — Bantawa-phonotactic-plausible NON-words.  Fed to the
   ANALYZER, each must return +? (unknown).  Proves the (now larger) lexicon
   still rejects junk rather than spuriously analysing it.

Usage: python3 bap_audit.py
Exit status 0 iff all 16 rejected AND all 28 unknown.
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, 'apertium-bap.bap.gen.hfst')
MORF = os.path.join(HERE, 'apertium-bap.bap.morf.hfst')

# ---- A) 16 illicit agreement bundles (must NOT generate) -------------------
ILLICIT = [
    'kʰatma<v><cl_1t><npst><A_1sg><P_1sg>',     # 1>1 reflexive (absent)
    'kʰatma<v><cl_1t><npst><A_1sg><P_1du>',     # 1>1 (absent)
    'kʰatma<v><cl_1t><npst><A_1sg><P_1pl>',     # 1>1 (absent)
    'kʰatma<v><cl_1t><npst><A_2sg><P_2sg>',     # 2>2 reflexive (absent)
    'kʰatma<v><cl_1t><npst><A_2sg><P_2du>',     # 2>2 (absent)
    'kʰatma<v><cl_1t><npst><A_2sg><P_2pl>',     # 2>2 (absent)
    'kʰatma<v><cl_1t><npst><A_3sg><P_3du>',     # 3du patient must be <P_3nsg>
    'kʰatma<v><cl_1t><npst><A_3sg><P_3pl>',     # 3pl patient must be <P_3nsg>
    'kʰatma<v><cl_1t><npst><A_3pl><P_3pl>',     # collapsed 3nsg only
    'kʰatma<v><cl_1t><npst><A_3du><P_3du>',     # collapsed 3nsg only
    'kʰatma<v><cl_1t><npst><A_1duincl><P_1sg>',  # incl agent on 1 (absent)
    'kʰatma<v><cl_1t><npst><A_1plincl><P_2sg>',  # incl agent on 2 (absent)
    'kʰatma<v><cl_1t><npst><A_2pl><P_2sg>',     # 2>2 (absent)
    'kʰatma<v><cl_1t><npst><A_1du><P_1du>',     # 1>1 + non-agent label
    'kʰatma<v><cl_1t><pst><A_1sg><P_1sg>',      # 1>1 past
    'kʰatma<v><cl_1t><pst><A_2sg><P_2sg>',      # 2>2 past
]

# ---- B) 28 garbage tokens (must analyse to +?) -----------------------------
# Bantawa-phonotactic-plausible nonsense: real segments, impossible/non-lexical
# shapes.  None is a valid stem, inflection, infinitive, nominalisation, closed
# word or mined form.
GARBAGE = [
    'ŋapʰuŋ', 'tʰikʰra', 'sokʰsokʰ', 'mraŋ', 'kʰŋkʰŋ', 'pprat', 'ttsam',
    'nɨnɨnɨ', 'kʰatkʰatkʰat', 'womwomwom', 'jʰujʰu', 'dʰadʰadʰa', 'ŋɨŋɨŋɨ',
    'tʰwoptʰwop', 'srakraka', 'cʰucʰucʰu', 'pforpfor', 'kʷebkʷeb', 'lkʰaplkʰap',
    'mpʰokmpʰok', 'ŋkʰrap', 'tʰaʔtʰaʔtʰaʔ', 'bʰrumbʰrum', 'glaŋglaŋ', 'rprprp',
    'huhuhuhu', 'cakʰcakʰ', 'tɨŋtɨŋtɨŋ',
]


def gen_outputs(strings, fst):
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
    g = gen_outputs(ILLICIT, GEN)
    bad_a = []
    for q in ILLICIT:
        outs = g.get(q, [])
        if outs:
            bad_a.append((q, outs))
    rej_a = len(ILLICIT) - len(bad_a)
    print('rejected (no surface): %d / %d' % (rej_a, len(ILLICIT)))
    for q, outs in bad_a:
        print('  LEAK %s -> %s' % (q, outs))

    print('=== B) garbage tokens must analyse to +? (%d) ===' % len(GARBAGE))
    a = gen_outputs(GARBAGE, MORF)
    bad_b = []
    for q in GARBAGE:
        outs = a.get(q, [])
        if outs:
            bad_b.append((q, outs))
    unk_b = len(GARBAGE) - len(bad_b)
    print('unknown (+?): %d / %d' % (unk_b, len(GARBAGE)))
    for q, outs in bad_b:
        print('  ACCEPT %s -> %s' % (q, outs))

    ok = (not bad_a) and (not bad_b)
    print('\nAUDIT %s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
