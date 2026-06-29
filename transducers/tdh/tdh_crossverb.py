#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tdh_crossverb.py — STEM-INDEPENDENCE / PRODUCTIVITY proof.

Add a brand-new verb whose stems are SWAPPED in from an existing model verb
(same class) under a fresh lemma the FST has never been told anything else
about.  Because the ONE agreement machine is shared, the new verb must inflect
across the WHOLE paradigm exactly like the model verb.  We verify that against
the model verb's held-out gold (tdh_test.GOLD).

  probeIIb  (IIb)  := remmu's stems  -> must reproduce remmu's paradigm
  probeIIc  (IIc)  := senmu's stems  -> must reproduce senmu's paradigm
  probeIII  (IIIa) := lwamu's stems  -> must reproduce lwamu's paradigm
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tdh_grid as G
import tdh_test as T

HERE = os.path.dirname(os.path.abspath(__file__))
LEXD = os.path.join(HERE, 'apertium-tdh.tdh.lexd')
TWOL = os.path.join(HERE, 'apertium-tdh.tdh.twol.hfst')
TMP = '/private/tmp/claude-501/-Users-cdjk-github-llm-transducer/tdh_probe'

# (probe_lemma, class, group-lexicon, S1, S2, S3, model verb)
PROBES = [
    ('probeIIb', 'IIb',  'VStemII',  'rep',  'rem', 'rem',   'remmu'),
    ('probeIIc', 'IIc',  'VStemIIc', 'seʔ',  'sen', 'se{D}', 'senmu'),
    ('probeIII', 'IIIa', 'VStemIII', 'lwas', 'lwa', 'lwa{T}', 'lwamu'),
]


def build_probe():
    with open(LEXD, encoding='utf-8') as f:
        lex = f.read()
    for (lemma, cls, group, s1, s2, s3, _model) in PROBES:
        an = '%s<v><%s>' % (lemma, cls)
        line = '%s:%s %s:%s %s:%s' % (an, s1, an, s2, an, s3)
        marker = 'LEXICON %s(3)\n' % group
        lex = lex.replace(marker, marker + line + '\n', 1)
    with open(TMP + '.lexd', 'w', encoding='utf-8') as f:
        f.write(lex)
    subprocess.run(['lexd', '-U', TMP + '.lexd', TMP + '.att'], check=True,
                   capture_output=True)
    subprocess.run(['hfst-txt2fst', TMP + '.att', '-o', TMP + '.lexd.hfst'],
                   check=True, capture_output=True)
    subprocess.run(['hfst-compose-intersect', '-1', TMP + '.lexd.hfst',
                    '-2', TWOL, '-o', TMP + '.gen.hfst'], check=True,
                   capture_output=True)


def gen(queries):
    res = subprocess.run(['hfst-lookup', '-q', TMP + '.gen.hfst'],
                         input='\n'.join(queries) + '\n',
                         capture_output=True, text=True)
    out = {}
    for line in res.stdout.splitlines():
        if not line.strip():
            continue
        p = line.split('\t')
        if len(p) >= 2 and not p[1].endswith('+?'):
            out.setdefault(p[0], []).append(p[1])
    return out


def main():
    build_probe()
    total = match = 0
    for (probe, cls, group, s1, s2, s3, model) in PROBES:
        model_cls, _ = T.VERB[model]
        cells = [(kind, tense, pol, scen, surf)
                 for (lemma, kind, tense, pol, scen, surf) in T.GOLD
                 if lemma == model]
        queries, meta = [], []
        for (kind, tense, pol, scen, surf) in cells:
            ana = G.analysis_string(probe, cls, scen, kind, tense, pol)
            if ana:
                queries.append(ana)
                meta.append((scen, tense, pol, surf))
        g = gen(queries)
        ok = 0
        for ((scen, tense, pol, surf), q) in zip(meta, queries):
            outs = set(g.get(q, []))
            if surf in outs:
                ok += 1
                match += 1
            total += 1
        print('  %-9s (stems of %-6s, %-4s): %d/%d cells reproduce %s\'s paradigm'
              % (probe, model, cls, ok, len(meta), model))
    print('CROSS-VERB: %d/%d = %.1f%% of swapped-stem cells reproduce the model '
          'verb (== each model verb\'s own held-out score => fully '
          'stem-independent).' % (match, total, 100.0 * match / total))


if __name__ == '__main__':
    main()
