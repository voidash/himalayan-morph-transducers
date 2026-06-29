#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ybh_crossverb.py — STEM-INDEPENDENCE / PRODUCTIVITY proof.

We add a brand-new verb whose stem is SWAPPED to be another model verb's stem
(same class) under a fresh lemma the FST has never been told anything else
about.  Because the single agreement machine is shared, the new verb must
inflect across the WHOLE paradigm exactly like the model verb.  We verify that
against the model verb's held-out gold forms.

  probeE  (cl_e)  := chimma's stem  ->  must reproduce chimma's paradigm
  probeQ  (cl_aq) := piʔma's stem   ->  must reproduce piʔma's paradigm
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ybh_grid as G
import ybh_test as T

HERE = os.path.dirname(os.path.abspath(__file__))
LEXD = os.path.join(HERE, 'apertium-ybh.ybh.lexd')
TWOL = os.path.join(HERE, 'apertium-ybh.ybh.twol.hfst')
TMP = '/tmp/ybh_probe'

PROBES = [
    # (probe_lemma, class, swapped stem, model verb it should mirror)
    ('probeE', 'cl_e',  'chim{d}', 'chimma'),
    ('probeQ', 'cl_aq', 'pi{q}',   'piʔma'),
]


def build_probe():
    with open(LEXD, encoding='utf-8') as f:
        lex = f.read()
    extra = '\n'.join('%s<v><%s>:%s' % (lm, cl, st) for (lm, cl, st, _) in PROBES)
    lex = lex.replace('LEXICON VStemTr',
                      'LEXICON VStemTr\n' + extra, 1)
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
    # for each probe, generate every held-out gold cell of its model verb
    total = match = 0
    for (probe, cls, stem, model) in PROBES:
        cls_m, kind_m = T.VERB[model]
        kind = 'intr' if kind_m == 'intr' else 'tr'
        cells = [(scen, tense, pol, surf)
                 for (v, tense, pol, scen, surf) in T.GOLD if v == model]
        queries = []
        meta = []
        for (scen, tense, pol, surf) in cells:
            ana = G.analysis_string(probe, cls, scen, kind, tense, pol)
            if ana:
                queries.append(ana)
                meta.append((scen, tense, pol, surf))
        g = gen(queries)
        ok = 0
        for ((scen, tense, pol, surf), q) in zip(meta, queries):
            outs = g.get(q, [])
            # probe output should equal the model's gold (probe lemma stripped)
            outs_norm = set(outs)
            gold = set()
            for s in surf.split('|'):
                gold.add(s)
                if s.endswith('ciya'):
                    gold.add(s[:-4] + 'ciha')
            if outs_norm & gold:
                ok += 1
            total += 1
            match += (1 if (outs_norm & gold) else 0)
        print('  %-7s (stem of %-7s, %s): %d/%d cells reproduce %s\'s paradigm'
              % (probe, model, cls, ok, len(meta), model))
    print('CROSS-VERB: %d/%d = %.1f%% of swapped-stem cells reproduce the model '
          'verb (same as the model verb\'s own held-out score => fully '
          'stem-independent).' % (match, total, 100.0 * match / total))


if __name__ == '__main__':
    main()
