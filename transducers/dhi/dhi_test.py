#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dhi_test.py — HELD-OUT validation for the Dhimal productive verb FST.

Two held-out sets, NEITHER ever handed to lexd:

  A. CONCRETE gold word-forms (the 48 fully-attested forms of King ch.4, §15).
     Each is stem + agreement; the FST was built only from the abstract grid +
     each stem's class, so reproducing these tests stem morphophonology AND the
     compositional agreement together.  This is the headline held-out number.

  B. ABSTRACT paradigm cells (Diagram 7 §5, the §6 appendix extended aspects,
     Diagram 8 §7 affinal, the §8 imperious, §4.10 mood).  Transcribed here
     independently from the spec tables; generated with a regular probe stem and
     the stem stripped, to check the compositional grid reproduces EVERY
     documented agreement cell.

Char bridge (spec §1):  King 'Ɂ' == lexicon 'ʔ';  King 'V:' == lexicon 'Vː'.
We normalise both and strip the '-' segmentation hyphens before comparing.

Usage:  python3 dhi_test.py            (full report)
        python3 dhi_test.py --fails    (only mismatches)
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dhi_grid as G

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, 'apertium-dhi.dhi.gen.hfst')


def norm(s):
    """King <-> lexicon transcription bridge + strip segmentation hyphens."""
    return (s.replace('Ɂ', 'ʔ')         # U+0241 -> U+0294 glottal
             .replace(':', 'ː')          # ascii colon -> long-vowel mark
             .replace('-', '')           # segmentation hyphen
             .replace('‍', '')      # ZWJ
             .replace('‌', ''))      # ZWNJ


# ---------------------------------------------------------------------------
# A. CONCRETE held-out gold (§15).  (surface, lemma, class, deriv_tags, tag, pol)
# ---------------------------------------------------------------------------
GOLD = [
    ('hane-khoi-ka',  'hane',  'regular', '',              '<inc><1s>',        'aff'),
    ('doɁt-aŋ-ka',    'doʔ',   'glottal', '',              '<fut><1s>',        'aff'),
    ('han-ã',         'han',   'regular', '',              '<fut><1s>',        'aff'),
    ('hane-kha',      'hane',  'regular', '',              '<impf><1s>',       'aff'),
    ('mhitu-hoi-ga',  'mhitu', 'regular', '',              '<perf><1s>',       'aff'),
    ('cuma-gha',      'cuma',  'regular', '',              '<past><1s>',       'aff'),
    ('pa-dhã',        'pa',    'regular', '',              '<irr><1s>',        'aff'),
    ('hane-khe-na',   'hane',  'regular', '',              '<impf><2s>',       'aff'),
    ('pa-a-na',       'pa',    'regular', '',              '<fut><2s>',        'aff'),
    ('pa-nha',        'pa',    'regular', '',              '<past><2s>',       'aff'),
    ('lo-hi',         'lo',    'regular', '',              '<past><3>',        'aff'),
    ('hane-nha-khe',  'hane',  'regular', '',              '<impf><1p>',       'aff'),
    ('cuŋ-nha-hoi',   'cuŋ',   'regular', '',              '<perf><1p>',       'aff'),
    ('hane-nha-khoi', 'hane',  'regular', '',              '<inc><1p>',        'aff'),
    ('hi-gil-nhiŋ',   'hi',    'regular', '<im>',          '<past><1d>',       'aff'),
    ('lo-nhiŋ',       'lo',    'regular', '',              '<past><1d>',       'aff'),
    ('dusu-khe-niŋ',  'dusu',  'regular', '',              '<impf><1d>',       'aff'),
    ('ma-yha-a-niŋ',  'yha',   'regular', '',              '<fut><1d>',        'neg'),
    ('hane-khe-niŋ',  'hane',  'regular', '',              '<impf><2d>',       'aff'),
    ('pa-su-khe-na',  'pa',    'regular', '',              '<impf><2p>',       'aff'),
    ('gha-su-khe-na', 'gha',   'regular', '',              '<impf><2p>',       'aff'),
    ('hi-su-nha',     'hi',    'regular', '',              '<past><2p>',       'aff'),
    ('pheɁ-su-nhiŋ',  'pheʔ',  'glottal', '<recp>',        '<past><2d>',       'aff'),
    ('khar-su-khe',   'khar',  'regular', '',              '<impf><3c>',       'aff'),
    ('seɁ-su-khe',    'seʔ',   'glottal', '',              '<impf><3c>',       'aff'),
    ('nal-su-nhiŋ',   'nal',   'regular', '<recp>',        '<past><2d>',       'aff'),
    ('dusu-gha',      'dusu',  'regular', '',              '<past><1s>',       'aff'),
    ('seɁt-a-niŋ',    'seʔ',   'glottal', '',              '<fut><1s.2>',      'aff'),
    ('rhai-a-nau',    'rhai',  'regular', '',              '<fut><3s.2>',      'aff'),
    ('koɁ-ca-a-nau',  'koʔ',   'glottal', '<pass>',        '<fut><3s.2>',      'aff'),
    ('lo-aŋ-kya',     'lo',    'regular', '',              '<fut><1sH>',       'aff'),
    ('hane-khya',     'hane',  'regular', '',              '<impf><1sH>',      'aff'),
    ('hane-khe-nya',  'hane',  'regular', '',              '<impf><2sH>',      'aff'),
    ('goi-a-nya',     'goi',   'regular', '',              '<fut><2sH>',       'aff'),
    ('ca:-gha-nyo',   'caː',   'longV',   '',              '<past><1s><hon>',  'aff'),
    ('ma-am-kha-nyo', 'am',    'regular', '',              '<impf><1s><hon>',  'neg'),
    ('bigir-hi-nyo',  'bigir', 'regular', '',              '<past><3><hon>',   'aff'),
    ('ma-han-aŋ-ka',  'han',   'regular', '',              '<fut><1s>',        'neg'),
    ('mha-ma-hiŋ-khe','hiŋ',   'regular', '',              '<impf><3>',        'abs'),
    ('ma-sikaɁ-khe-na','sikaʔ','glottal', '',              '<impf><2s>',       'neg'),
    ('bhoi-nha-pa-hi','bhoi',  'regular', '<mid><caus>',   '<past><3>',        'aff'),
    ('taɁ-su-pa-li',  'taʔ',   'glottal', '<recp><ven>',   '<inf>',            'aff'),
    ('lo-a-ko',       'lo',    'regular', '',              '<opt>',            'aff'),
    ('ca-siŋ',        'ca',    'regular', '',              '<adh.dl>',         'aff'),
    ('gha-se',        'gha',   'regular', '',              '<imp.dl>',         'aff'),
    ('bho:-su',       'bhoː',  'longV',   '',              '<imp.pl>',         'aff'),
    ('lo-du',         'lo',    'regular', '',              '<imp.h>',          'aff'),
    ('yum-ni',        'yum',   'regular', '',              '<pol>',            'aff'),
]

# ---------------------------------------------------------------------------
# B. ABSTRACT documented paradigm, transcribed from the spec.  Generated with a
#    regular probe stem; the stem is stripped to recover the suffix.  Format:
#    (label, deriv_tags, tag, gold_suffix)   ('|' = listed alternants).
# ---------------------------------------------------------------------------
PROBE = ('pa', 'regular')   # ends in a vowel: a clean prefix of every output

PN8 = ['1s', '1d', '1p', '2s', '2d', '2p', '3', '3c']


def _diagram7():
    rows = {
        'perf': ['hoi-ga', 'hoi-niŋ', 'nha-hoi', 'hoi-na', 'hoi-niŋ',
                 'su-hoi-na', 'hoi', 'su-hoi'],
        'past': ['gha', 'nhiŋ', 'nha-hi', 'nha', 'nhiŋ', 'su-nha', 'hi', 'su-hi'],
        'impf': ['kha', 'khe-niŋ', 'nha-khe', 'khe-na', 'khe-niŋ', 'su-khe-na',
                 'khe', 'su-khe'],
        'fut':  ['ã|aŋ-ka', 'a-niŋ', 'aŋ', 'a-na', 'a-niŋ', 'su-a-na', 'aŋ',
                 'su-aŋ'],
        'inc':  ['khoi-ka', 'khoi-niŋ', 'nha-khoi', 'khoi-na', 'khoi-niŋ',
                 'su-khoi-na', 'khoi', 'su-khoi'],
    }
    out = []
    for tam, forms in rows.items():
        for k, f in zip(PN8, forms):
            out.append(('D7 %s.%s' % (tam, k), '', '<%s><%s>' % (tam, k), f))
    return out


def _appendix_extended():
    base = {  # impf series per PN8
        'pimpf': ('<pimpf><impf>', 'gha'),
        'prog':  ('<prog><impf>',  'doŋ'),
        'pastprog': ('<pstprog><impf>', 'doŋ-gha'),
        'app':   ('<app><impf>',   'sa'),
    }
    impf = ['kha', 'khe-niŋ', 'nha-khe', 'khe-na', 'khe-niŋ', 'su-khe-na',
            'khe', 'su-khe']
    out = []
    for akey, (atag, apre) in base.items():
        for k, f in zip(PN8, impf):
            out.append(('APX %s.%s' % (akey, k), '', '%s<%s>' % (atag, k),
                        apre + '-' + f))
    # reciprocal (su-) past-progressive, du/pl/3 attested
    recp = [('1d', 'su-doŋ-gha-khe-niŋ'), ('1p', 'su-doŋ-gha-nha-khe'),
            ('2d', 'su-doŋ-gha-khe-niŋ'), ('2p', 'su-doŋ-gha-su-khe-na'),
            ('3', 'su-doŋ-gha-khe'), ('3c', 'su-doŋ-gha-su-khe')]
    for k, f in recp:
        out.append(('APX recp.%s' % k, '<recp>', '<pstprog><impf><%s>' % k, f))
    return out


def _affinal_sg():
    rows = {
        'perf': [('1sH', 'hoi-gya'), ('2sH', 'hoi-nya')],
        'past': [('1sH', 'ghya'), ('2sH', 'nhya')],
        'impf': [('1sH', 'khya'), ('2sH', 'khe-nya')],
        'fut':  [('1sH', 'aŋ-kya'), ('2sH', 'a-nya')],
        'inc':  [('1sH', 'khoi-kya|khoi-gya'), ('2sH', 'khoi-nya')],
    }
    out = []
    for tam, lst in rows.items():
        for k, f in lst:
            out.append(('AFF %s.%s' % (tam, k), '', '<%s><%s>' % (tam, k), f))
    return out


def _imperious():
    return [
        ('IMP fut.1s2', '', '<fut><1s.2>', 'a-niŋ'),
        ('IMP fut.3s2', '', '<fut><3s.2>', 'a-nau'),
        ('IMP irr.1s2', '', '<irr><1s.2>', 'dha-niŋ'),
        ('IMP irr.3s2', '', '<irr><3s.2>', 'dha-nau'),
    ]


def _affinal_unfused():
    # §4.6.12 King p.131 n.2: unfused formal affinal alternants.
    return [
        ('UNF past.2sH', '',      '<past><2sH>',       'hi-nya'),
        ('UNF past.1d.hon', '',   '<past><1d><hon>',   'hi-niŋ-nyo'),
        ('UNF past.2d.hon', '',   '<past><2d><hon>',   'hi-niŋ-nyo'),
    ]


ABSTRACT = (_diagram7() + _appendix_extended() + _affinal_sg() + _imperious()
            + _affinal_unfused())


# ---------------------------------------------------------------------------
def generate(queries):
    res = subprocess.run(['hfst-lookup', '-q', GEN],
                         input='\n'.join(queries) + '\n',
                         capture_output=True, text=True)
    out = {}
    for line in res.stdout.splitlines():
        if not line.strip():
            continue
        p = line.split('\t')
        if len(p) >= 2:
            if p[1].endswith('+?'):
                out.setdefault(p[0], [])
            else:
                out.setdefault(p[0], []).append(p[1])
    return out


def run():
    only_fails = '--fails' in sys.argv

    # ---- build all queries ----
    items = []   # (kind, label, gold_targets(set), query)
    for (surf, lemma, cls, deriv, tag, pol) in GOLD:
        q = G.analysis_string(lemma, cls, tag, pol, deriv)
        items.append(('A', surf, {norm(surf)}, q))
    plem, pcls = PROBE
    for (label, deriv, tag, goldsuf) in ABSTRACT:
        q = G.analysis_string(plem, pcls, tag, 'aff', deriv)
        targets = {norm(plem + a) for a in goldsuf.split('|')}
        items.append(('B', label, targets, q))

    gen = generate([q for (_, _, _, q) in items])

    res = {'A': [0, 0], 'B': [0, 0]}
    fails = []
    for (kind, label, targets, q) in items:
        outs = {norm(o) for o in gen.get(q, [])}
        res[kind][1] += 1
        if outs & targets:
            res[kind][0] += 1
        else:
            fails.append((kind, label, targets, sorted(outs), q))

    if not only_fails:
        a_ok, a_n = res['A']
        b_ok, b_n = res['B']
        tot_ok, tot_n = a_ok + b_ok, a_n + b_n
        print('=== Dhimal held-out generation accuracy ===')
        print('A. CONCRETE §15 gold forms : %2d / %2d = %5.1f%%   (headline)'
              % (a_ok, a_n, 100.0 * a_ok / a_n))
        print('B. ABSTRACT documented cells: %2d / %2d = %5.1f%%'
              % (b_ok, b_n, 100.0 * b_ok / b_n))
        print('   TOTAL over all cells     : %2d / %2d = %5.1f%%'
              % (tot_ok, tot_n, 100.0 * tot_ok / tot_n))
        print()
    print('=== mismatches (%d) ===' % len(fails))
    for (kind, label, targets, outs, q) in fails:
        print('[%s] %-16s want=%-22s got=%-30s  <= %s'
              % (kind, label, '|'.join(sorted(targets)),
                 ','.join(outs) if outs else '(none/+?)', q))
    return res


if __name__ == '__main__':
    run()
