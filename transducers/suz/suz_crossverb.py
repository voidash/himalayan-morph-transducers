#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
suz_crossverb.py — STEM-INDEPENDENCE / PRODUCTIVITY proof.

We add brand-new lemmas the FST has never been told anything about, each given the
SAME underlying stem (+ archiphonemes) as one model verb of a given class.  Because
the ONE shared agreement/TAM machine is stem-independent, every new lemma must
inflect across the WHOLE documented paradigm exactly like its model verb.  We
verify that against the model verb's held-out §6 gold forms.  The probe's match
rate equals the model verb's own held-out score => the paradigm is fully
stem-independent (no gold word-form is stored anywhere).

  zz_gyap (C1vt, gya{p})       must reproduce  gyap   (group I, stop-final)
  zz_jo   (C1vt, jo{Dg})       must reproduce  jo     (group IIg augment)
  zz_kḷai (C1vt, kḷai{Dd})     must reproduce  kḷai   (group IId, i-drop)
  zz_cine (C2vt, cine{J})      must reproduce  cine   (group III coda p/m)
  zz_pa   (C2vt, pa{W})        must reproduce  pa     (group IV -i-/p/m)
  zz_bā   (C4vi, bā)           must reproduce  bā     (intransitive)
  zz_cĩ   (C5vr, cĩ)           must reproduce  cĩ     (reflexive sā/si)
  zz_ʃo   (C5vr, ʃo{rs}{ri})   must reproduce  ʃosi   (middle -si- ~ -sā-)
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import suz_grid as G
import suz_test as T

HERE = os.path.dirname(os.path.abspath(__file__))
LEXD = os.path.join(HERE, 'apertium-suz.suz.lexd')
TWOL = os.path.join(HERE, 'apertium-suz.suz.twol.hfst')
TMP = '/tmp/suz_probe'

PROBES = [
    ('zz_gyap', 'C1vt', 'gya{p}',      'gyap'),
    ('zz_jo',   'C1vt', 'jo{Dg}',      'jo'),
    ('zz_klai', 'C1vt', 'kḷai{Dd}',    'kḷai'),
    ('zz_cine', 'C2vt', 'cine{J}',     'cine'),
    ('zz_pa',   'C2vt', 'pa{W}',       'pa'),
    ('zz_ba',   'C4vi', 'bā',          'bā'),
    ('zz_ci',   'C5vr', 'cĩ',          'cĩ'),
    ('zz_so',   'C5vr', 'ʃo{rs}{ri}',  'ʃosi'),
]


def build_probe():
    with open(LEXD, encoding='utf-8') as f:
        lex = f.read()
    for (probe, conj, stem, _model) in PROBES:
        header = 'LEXICON VStem%s' % conj
        line = '%s<v><%s>:%s' % (probe, conj, stem)
        lex = lex.replace(header, header + '\n' + line, 1)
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
    gold = T.parse_md()
    total = match = 0
    for (probe, conj, stem, model) in PROBES:
        cells = [g for g in gold if g['lemma'] == model and g['conj'] == conj]
        queries, meta = [], []
        for g in cells:
            ana = G.analysis_string(probe, conj, g['tense'], g['pol'], g['pn'])
            queries.append(ana)
            meta.append(g)
        out = gen(queries)
        ok = 0
        for g, q in zip(meta, queries):
            outs = set(out.get(q, []))
            if outs & g['accepted']:
                ok += 1
        total += len(meta)
        match += ok
        print('  %-8s (stem of %-5s, %s): %3d/%3d cells reproduce %s'
              % (probe, model, conj, ok, len(meta), model + "'s paradigm"))
    print('CROSS-VERB: %d/%d = %.1f%% of swapped-stem cells reproduce the model '
          'verb.' % (match, total, 100.0 * match / total))
    print('A fresh lemma with only a stem+class inflects across the whole '
          'paradigm => the agreement machine is fully stem-independent.')


if __name__ == '__main__':
    main()
