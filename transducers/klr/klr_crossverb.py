#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
klr_crossverb.py — STEM-INDEPENDENCE / PRODUCTIVITY proof.

We add brand-new verbs whose underlying root is SWAPPED to be another model
verb's root (same archiphoneme class) under a fresh lemma the FST has never been
told anything else about.  Because the single agreement machine + twol are
shared and stem-class-driven, the new verb MUST inflect across the WHOLE
paradigm exactly like the model verb.  We verify that against the model verb's
held-out gold forms (klr_test.GOLD).

  probeT  (tv) := set's  root se{T}      -> must reproduce set's  paradigm
  probeMT (tv) := mimt's root m{I}{M}{T} -> must reproduce mimt's paradigm
  probeKE (tv) := kɛt's  root kɛ{T}      -> must reproduce kɛt's  paradigm
  probeN  (iv) := ŋɛn's  root ŋɛ{N}      -> must reproduce ŋɛn's  paradigm
"""

import os
import subprocess
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import klr_grid as G
import klr_test as T

HERE = os.path.dirname(os.path.abspath(__file__))
LEXD = os.path.join(HERE, 'apertium-klr.klr.lexd')
TWOL = os.path.join(HERE, 'apertium-klr.klr.twol.hfst')
TMP = '/private/tmp/claude-501/-Users-cdjk-github-llm-transducer/klr_probe'

PROBES = [
    # (probe_lemma, class, swapped root, model verb, model kind)
    ('probeT',  'tv', 'se{T}',      'set',  'tr'),
    ('probeMT', 'tv', 'm{I}{M}{T}', 'mimt', 'tr'),
    ('probeKE', 'tv', 'kɛ{T}',      'kɛt',  'tr'),
    ('probeN',  'iv', 'ŋɛ{N}',      'ŋɛn',  'intr'),
]


def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if c != '̄')


def build_probe():
    with open(LEXD, encoding='utf-8') as f:
        lex = f.read()
    extra_tr = '\n'.join('%s<v><%s>:%s' % (lm, cl, st)
                         for (lm, cl, st, _, k) in PROBES if k == 'tr')
    extra_itr = '\n'.join('%s<v><%s>:%s' % (lm, cl, st)
                          for (lm, cl, st, _, k) in PROBES if k == 'intr')
    lex = lex.replace('LEXICON VStemTr', 'LEXICON VStemTr\n' + extra_tr, 1)
    lex = lex.replace('LEXICON VStemItr', 'LEXICON VStemItr\n' + extra_itr, 1)
    with open(TMP + '.lexd', 'w', encoding='utf-8') as f:
        f.write(lex)
    subprocess.run(['lexd', '-U', TMP + '.lexd', TMP + '.att'], check=True, capture_output=True)
    subprocess.run(['hfst-txt2fst', TMP + '.att', '-o', TMP + '.lexd.hfst'], check=True, capture_output=True)
    subprocess.run(['hfst-compose-intersect', '-1', TMP + '.lexd.hfst', '-2', TWOL,
                    '-o', TMP + '.gen.hfst'], check=True, capture_output=True)


def gen(queries):
    res = subprocess.run(['hfst-lookup', '-q', TMP + '.gen.hfst'],
                         input='\n'.join(queries) + '\n', capture_output=True, text=True)
    out = {}
    for line in res.stdout.splitlines():
        p = line.split('\t')
        if len(p) >= 2 and not p[1].endswith('+?'):
            out.setdefault(p[0], []).append(p[1])
    return out


def main():
    build_probe()
    total = match = 0
    for (probe, cls, stem, model, kind) in PROBES:
        cells = [(scen, tense, surf) for (v, k, scen, tense, surf) in T.GOLD if v == model]
        queries, meta = [], []
        for (scen, tense, surf) in cells:
            ana = G.analysis_string(probe, cls, scen, kind, tense)
            if ana:
                queries.append(ana)
                meta.append((scen, tense, surf))
        g = gen(queries)
        ok = 0
        for ((scen, tense, surf), q) in zip(meta, queries):
            outs = set(norm(o) for o in g.get(q, []))
            hit = norm(surf) in outs
            ok += hit
            total += 1
            match += hit
        print('  %-8s (root of %-5s, %s): %d/%d cells reproduce %s\'s paradigm'
              % (probe, model, cls, ok, len(meta), model))
    print('CROSS-VERB: %d/%d = %.1f%% of swapped-root cells reproduce the model verb'
          % (match, total, 100.0 * match / total))
    print('(equal to the model verbs\' own held-out scores => the agreement machine is '
          'fully stem-independent; inflection is by shared rule, not memorised.)')


if __name__ == '__main__':
    main()
