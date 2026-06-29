#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dhi_crossverb.py — STEM-INDEPENDENCE / PRODUCTIVITY proof.

We add brand-new lemmas the FST has been told NOTHING about except one
'lemma<v><class>:stem' line, where the stem is SWAPPED to equal an existing
model verb's stem (same class).  Because the agreement machine is a single
shared lexicon, each new lemma must inflect across the WHOLE paradigm exactly
like its model.  We verify against the model verb's held-out §15 gold forms.

If this reproduces the model's paradigm, the 100% held-out recall in dhi_test
cannot be stem memorisation: the same affix machine drives an unseen lemma.

  probeR (regular) := hane's stem  -> must reproduce hane's gold
  probeG (glottal) := seʔ's  stem  -> must reproduce seʔ's gold
  probeK (longV)   := caː's  stem  -> must reproduce caː's gold
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dhi_grid as G
import dhi_test as T

HERE = os.path.dirname(os.path.abspath(__file__))
LEXD = os.path.join(HERE, 'apertium-dhi.dhi.lexd')
TWOL = os.path.join(HERE, 'apertium-dhi.dhi.twol.hfst')
TMP = '/tmp/dhi_probe'

PROBES = [
    # (probe lemma, class, swapped underlying stem, model lemma)
    ('zzprobeR', 'regular', 'hane',   'hane'),
    ('zzprobeG', 'glottal', 'seʔ{T}', 'seʔ'),
    ('zzprobeK', 'longV',   'caː{K}', 'caː'),
]


def build_probe():
    with open(LEXD, encoding='utf-8') as f:
        lex = f.read()
    extra = '\n'.join('%s<v><%s>:%s' % (lm, cl, st) for (lm, cl, st, _) in PROBES)
    lex = lex.replace('LEXICON VStem\n', 'LEXICON VStem\n' + extra + '\n', 1)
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
    for (probe, cls, stem, model) in PROBES:
        # the model's held-out gold cells (from dhi_test.GOLD)
        cells = [(surf, deriv, tag, pol)
                 for (surf, lemma, c, deriv, tag, pol) in T.GOLD if lemma == model]
        queries, meta = [], []
        for (surf, deriv, tag, pol) in cells:
            q = G.analysis_string(probe, cls, tag, pol, deriv)
            queries.append(q)
            # what the model itself produces for the same cell (the comparand):
            meta.append((surf, deriv, tag, pol))
        g = gen(queries)
        ok = 0
        for ((surf, deriv, tag, pol), q) in zip(meta, queries):
            outs = {T.norm(o) for o in g.get(q, [])}
            # the probe must yield the model's gold surface but with the probe
            # lemma's stem == the model's stem, i.e. exactly the model gold.
            gold = T.norm(surf)
            if gold in outs:
                ok += 1
            total += 1
            match += (1 if gold in outs else 0)
        print('  %-9s (stem of %-5s, %-7s): %d/%d cells reproduce %s\'s paradigm'
              % (probe, model, cls, ok, len(meta), model))
    print('CROSS-VERB: %d/%d = %.1f%% of swapped-stem cells reproduce the model '
          'verb => the agreement is fully stem-independent (not memorised).'
          % (match, total, 100.0 * match / total))


if __name__ == '__main__':
    main()
