#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
klr_test.py — HELD-OUT validation for the Khaling productive verb FST.

The CONCRETE full-word gold forms below are transcribed from §6 of
klr_verb_paradigm.md (the born-digital [D] dictionary paradigm tables).  They
are the TEST SET: the FST (klr_build.py + klr_twol.py) was built from the
ABSTRACT grid + each verb's reconstructed root ONLY, and NEVER saw these forms.
This script asks the FST to GENERATE each documented cell and reports exact
(char-level, NFD, macron-normalised) held-out accuracy with named residue.

Usage: python3 klr_test.py            (full report)
       python3 klr_test.py --fails    (only mismatches)
"""

import os
import sys
import subprocess
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import klr_grid as G

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, 'apertium-klr.klr.gen.hfst')

# verb -> (class, kind)
VERB = {
    'set': ('tv', 'tr'), 'kɛt': ('tv', 'tr'), 'khɛp': ('tv', 'tr'),
    'mimt': ('tv', 'tr'), 'ɦuŋ': ('tv', 'tr'), 'ka': ('tv', 'tr'),
    'ŋɛn': ('iv', 'intr'), 'ʣhɛm': ('iv', 'intr'), 'ʔɛt': ('iv', 'intr'),
    'ghrɛ': ('iv', 'intr'),
}

ITR_ROWS = ['1s', '1di', '1de', '1pi', '1pe', '2s', '2d', '2p', '3s', '3d', '3p']
TR_ROWS = ['1s>3s', '1s>3d', '1s>3p', '1di>3', '1de>3', '1pi>3', '1pe>3',
           '2s>3s', '2s>3d', '2s>3p', '2d>3', '2p>3', '3s>3s', '3>3d', '3>3p',
           '2/3s>1s', '2/3d>1s', '2/3p>1s', '2/3>1di', '2/3>1de', '2/3>1pi',
           '2/3>1pe', '3>2s', '3>2d', '3>2p', '1s>2s', '1s>2d', '1s>2p']

GOLD = []   # (verb, kind, scen, tense, surface)


def addrows(verb, rows, npst, pst, imp=None):
    """rows aligned with npst/pst/imp lists; '' or None entry = skip."""
    for i, r in enumerate(rows):
        if npst and i < len(npst) and npst[i]:
            GOLD.append((verb, VERB[verb][1], r, 'npst', npst[i]))
        if pst and i < len(pst) and pst[i]:
            GOLD.append((verb, VERB[verb][1], r, 'pst', pst[i]))
        if imp and i < len(imp) and imp[i]:
            GOLD.append((verb, VERB[verb][1], '__IMP__' + r, 'imp', imp[i]))


# ---- intransitive (§6.1, 6.2, 6.3, 6.10) ----------------------------------
addrows('ŋɛn', ITR_ROWS,
    ['ŋɛjŋʌ', 'ŋɛːʦi', 'ŋɛːʦu', 'ŋɛjki', 'ŋɛjkʌ', 'ʔiŋɛj', 'ʔiŋɛːʦi', 'ʔiŋɛjni', 'ŋɛj', 'ŋɛːʦi', 'ŋɛjnu'],
    ['ŋɛːstʌ', 'ŋɛːsti', 'ŋɛːstu', 'ŋɛjtiki', 'ŋɛjtʌkʌ', 'ʔiŋɛːstɛ', 'ʔiŋɛːsti', 'ʔiŋɛːstɛnu', 'ŋɛːstɛ', 'ŋɛːsti', 'ŋɛːstɛnu'])
addrows('ʣhɛm', ITR_ROWS,
    ['ʣhɛmŋʌ', 'ʣhɛmi', 'ʣhɛmu', 'ʣhɛmki', 'ʣhɛmkʌ', 'ʔiʣhɛm', 'ʔiʣhɛmi', 'ʔiʣhɛmni', 'ʣhɛm', 'ʣhɛmi', 'ʣhɛmnu'],
    ['ʣhɛmʌtʌ', 'ʣhɛmiti', 'ʣhɛmutu', 'ʣhɛmtiki', 'ʣhɛmtʌkʌ', 'ʔiʣhɛ̂mtɛ', 'ʔiʣhɛmiti', 'ʔiʣhɛmtɛnu', 'ʣhɛ̂mtɛ', 'ʣhɛmiti', 'ʣhɛmtɛnu'])
addrows('ʔɛt', ITR_ROWS,
    ['ʔɛ̂jŋʌ', 'ʔɛʦi', 'ʔɛʦu', 'ʔɛçki', 'ʔɛçkʌ', 'ʔiʔɛ̂j', 'ʔiʔɛʦi', 'ʔiʔɛ̂nni', 'ʔɛ̂j', 'ʔɛʦi', 'ʔɛ̂nnu'],
    ['ʔɛstʌ', 'ʔɛsti', 'ʔɛstu', 'ʔɛçtiki', 'ʔɛçtʌkʌ', 'ʔiʔɛstɛ', 'ʔiʔɛsti', 'ʔiʔɛstɛnu', 'ʔɛstɛ', 'ʔɛsti', 'ʔɛstɛnu'])
addrows('ghrɛ', ITR_ROWS,
    ['ghrɛŋʌ', 'ghrɛji', 'ghrɛju', 'ghrɛki', 'ghrɛkʌ', 'ʔighrɛ', 'ʔighrɛji', 'ʔighrɛni', 'ghrɛ', 'ghrɛji', 'ghrɛnu'],
    ['ghrɛŋʌtʌ', 'ghrɛ̂iti', 'ghrɛ̂itu', 'ghrɛktiki', 'ghrɛktʌkʌ', 'ʔighraːtɛ', 'ʔighrɛ̂iti', 'ʔighratnu', 'ghraːtɛ', 'ghrɛ̂iti', 'ghratnu'])

# ---- transitive full (§6.4 set, §6.7 mimt, §6.9 ka) -----------------------
addrows('set', TR_ROWS,
    ['sedu', 'sedusu', 'sedunu', 'seʦi', 'seʦu', 'seçki', 'seçkʌ', 'ʔiseːdʉ', 'ʔiseːtsu', 'ʔiseːtnu',
     'ʔiseʦi', 'ʔisênni', 'seːdʉ', 'seːtsu', 'seːtnu', 'ʔisêjŋʌ', 'ʔisêjŋʌsu', 'ʔisêjŋʌnu', 'ʔiseʦi',
     'ʔiseʦu', 'ʔiseçki', 'ʔiseçkʌ', 'ʔisêj', 'ʔiseʦi', 'ʔisênni', 'sênnɛ', 'sênsu', 'sênnu'],
    ['sêːtʌ', 'sêːtʌsu', 'sêːtʌnu', 'sesti', 'sestu', 'seçtiki', 'seçtʌkʌ', 'ʔisêːtɛ', 'ʔisêːtɛsu', 'ʔisêːtɛnu',
     'ʔisesti', 'ʔisestɛnu', 'sêːtɛ', 'sêːtɛsu', 'sêːtɛnu', 'ʔisestʌ', 'ʔisestʌsu', 'ʔisestʌnu', 'ʔisesti',
     'ʔisestu', 'ʔiseçtiki', 'ʔiseçtʌkʌ', 'ʔisestɛ', 'ʔisesti', 'ʔisestɛnu', 'sêntɛni', 'sêntɛnsu', 'sêntɛnnu'])
addrows('mimt', TR_ROWS,
    ['mʌmdu', 'mʌmdusu', 'mʌmdunu', 'mimi', 'mimu', 'mʌmki', 'mʌmkʌ', 'ʔimʌmdʉ', 'ʔimʌ̂msu', 'ʔimʌ̂mnu',
     'ʔimimi', 'ʔimʌmni', 'mʌmdʉ', 'mʌ̂msu', 'mʌ̂mnu', 'ʔimʌmŋʌ', 'ʔimʌmŋʌsu', 'ʔimʌmŋʌnu', 'ʔimimi',
     'ʔimimu', 'ʔimʌmki', 'ʔimʌmkʌ', 'ʔimʌm', 'ʔimimi', 'ʔimʌmni', 'mʌmnɛ', 'mʌ̂msu', 'mʌ̂mnu'],
    ['mʌ̂mtʌ', 'mʌ̂mtʌsu', 'mʌ̂mtʌnu', 'mimiti', 'mimutu', 'mʌmtiki', 'mʌmtʌkʌ', 'ʔimʌ̂mtɛ', 'ʔimʌ̂mtɛsu', 'ʔimʌ̂mtɛnu',
     'ʔimimiti', 'ʔimimtɛnu', 'mʌ̂mtɛ', 'mʌ̂mtɛsu', 'mʌ̂mtɛnu', 'ʔimimʌtʌ', 'ʔimimʌtʌsu', 'ʔimimʌtʌnu', 'ʔimimiti',
     'ʔimimutu', 'ʔimʌmtiki', 'ʔimʌmtʌkʌ', 'ʔimîmtɛ', 'ʔimimiti', 'ʔimimtɛnu', 'mʌmtɛni', 'mʌmtɛnsu', 'mʌmtɛnnu'])
# ka (open): 1s>3 / 2s>3 / 3s>3 collapse number; map to the *>3s rows; leave *3d/*3p of 1s>3 untested
addrows('ka', TR_ROWS,
    ['kʌŋʌ', '', '', 'kɵji', 'kɵju', 'kɵki', 'kɵkʌ', 'ʔikɛ', '', '',
     'ʔikɵji', 'ʔikɵni', 'kɛ', 'kɛsu', 'kɛnu', 'ʔikɵŋʌ', 'ʔikɵŋʌsu', 'ʔikɵŋʌnu', 'ʔikɵji',
     'ʔikɵju', 'ʔikɵki', 'ʔikɵkʌ', 'ʔikɵ', 'ʔikɵji', 'ʔikɵni', 'kɵnɛ', 'kɵ̂nsu', 'kɵ̂nnu'],
    ['kûŋtʌ', '', '', 'kɵ̂iti', 'kɵ̂itu', 'kɵktiki', 'kɵktʌkʌ', 'ʔikʉtɛ', '', '',
     'ʔikɵ̂iti', 'ʔikotnu', 'kʉtɛ', 'kʉtsu', 'kʉtnu', 'ʔikɵŋʌtʌ', 'ʔikɵŋʌtʌsu', 'ʔikɵŋʌtʌnu', 'ʔikɵ̂iti',
     'ʔikɵ̂itu', 'ʔikɵktiki', 'ʔikɵktʌkʌ', 'ʔikoːtɛ', 'ʔikɵ̂iti', 'ʔikotnu', 'kɵ̂ntɛni', 'kɵ̂ntɛnsu', 'kɵ̂ntɛnnu'])

# ---- transitive partial (§6.5 kɛt, §6.6 khɛp, §6.8 ɦuŋ) --------------------
def addsparse(verb, items):
    for (scen, tense, surf) in items:
        GOLD.append((verb, VERB[verb][1], scen, tense, surf))

addsparse('kɛt', [
    ('1s>3s', 'npst', 'kɛdu'), ('1s>3s', 'pst', 'kɛ̂ːtʌ'),
    ('1di>3', 'npst', 'kɛʦi'), ('1di>3', 'pst', 'kɛsti'),
    ('1pi>3', 'npst', 'kɛçki'), ('1pi>3', 'pst', 'kɛçtiki'),
    ('2s>3s', 'npst', 'ʔikɛːdʉ'), ('2s>3s', 'pst', 'ʔikɛ̂ːtɛ'),
    ('3s>3s', 'npst', 'kɛːdʉ'), ('3s>3s', 'pst', 'kɛ̂ːtɛ'),
    ('3>3d', 'npst', 'kɛːtsu'), ('3>3d', 'pst', 'kɛ̂ːtɛsu'),
    ('2/3s>1s', 'npst', 'ʔikɛ̂jŋʌ'), ('2/3s>1s', 'pst', 'ʔikɛstʌ'),
    ('3>2s', 'npst', 'ʔikɛ̂j'), ('3>2s', 'pst', 'ʔikɛstɛ'),
    ('1s>2s', 'npst', 'kɛ̂nnɛ'), ('1s>2s', 'pst', 'kɛ̂ntɛni'),
    ('1s>2d', 'npst', 'kɛ̂nsu'), ('1s>2d', 'pst', 'kɛ̂ntɛnsu'),
    ('1s>2p', 'npst', 'kɛ̂nnu'), ('1s>2p', 'pst', 'kɛ̂ntɛnnu'),
])
addsparse('khɛp', [
    ('1s>3s', 'npst', 'khɛbu'), ('1s>3s', 'pst', 'khɛbutʌ'),
    ('1di>3', 'npst', 'khɛpi'), ('1di>3', 'pst', 'khɛpiti'),
    ('1pi>3', 'npst', 'khɛpki'), ('1pi>3', 'pst', 'khɛptiki'),
    ('2s>3s', 'npst', 'ʔikhɛːbʉ'), ('2s>3s', 'pst', 'ʔikhɛːptɛ'),
    ('3s>3s', 'npst', 'khɛːbʉ'), ('3s>3s', 'pst', 'khɛːptɛ'),
    ('3>3d', 'npst', 'khɛːpsu'), ('3>3d', 'pst', 'khɛːptɛsu'),
    ('2/3s>1s', 'npst', 'ʔikhɛ̂mŋʌ'), ('2/3s>1s', 'pst', 'ʔikhɛpʌtʌ'),
    ('3>2s', 'npst', 'ʔikhɛːp'), ('3>2s', 'pst', 'ʔikhɛptɛ'),
    ('1s>2s', 'npst', 'khɛ̂mnɛ'), ('1s>2s', 'pst', 'khɛ̂mtɛni'),
    ('1s>2d', 'npst', 'khɛ̂msu'), ('1s>2d', 'pst', 'khɛ̂mtɛnsu'),
    ('1s>2p', 'npst', 'khɛ̂mnu'), ('1s>2p', 'pst', 'khɛ̂mtɛnnu'),
])
addsparse('ɦuŋ', [
    ('1s>3s', 'npst', 'ɦuŋu'), ('1s>3s', 'pst', 'ɦuŋutʌ'),
    ('1di>3', 'npst', 'ɦʉŋi'), ('1di>3', 'pst', 'ɦʉŋiti'),
    ('1pi>3', 'npst', 'ɦuŋki'), ('1pi>3', 'pst', 'ɦuŋtiki'),
    ('2s>3s', 'npst', 'ʔiɦʉːŋʉ'), ('2s>3s', 'pst', 'ʔiɦʉ̂ŋtɛ'),
    ('3s>3s', 'npst', 'ɦʉːŋʉ'), ('3s>3s', 'pst', 'ɦʉ̂ŋtɛ'),
    ('3>3d', 'npst', 'ɦʉ̂ŋsu'), ('3>3d', 'pst', 'ɦʉ̂ŋtɛsu'),
    ('2/3s>1s', 'npst', 'ʔiɦūːŋʌ'), ('2/3s>1s', 'pst', 'ʔiɦʉŋʌtʌ'),
    ('3>2s', 'npst', 'ʔiɦuŋ'), ('3>2s', 'pst', 'ʔiɦʉ̂ŋtɛ'),
    ('1s>2s', 'npst', 'ɦūːnɛ'), ('1s>2s', 'pst', 'ɦuntɛni'),
    ('1s>2d', 'npst', 'ɦûnsu'), ('1s>2d', 'pst', 'ɦuntɛnsu'),
    ('1s>2p', 'npst', 'ɦûnnu'), ('1s>2p', 'pst', 'ɦuntɛnnu'),
])

# ---- imperatives (partial; §3.3 note + §6) --------------------------------
IMP = [
    ('set', '2s>3', 'seːde'), ('set', '2>3d', 'seʦije'), ('set', '2>3p', 'sesnuje'),
    ('set', '2s>1s', 'seʦʌje'), ('set', '2d>1s', 'seʦʌsuje'), ('set', '2p>1s', 'seʦʌnuje'),
    ('set', '2>1de', 'seʦuje'), ('set', '2>1pe', 'seçkʌje'),
    ('mimt', '2s>3', 'mʌmde'), ('mimt', '2>3d', 'mimije'), ('mimt', '2>3p', 'mimnuje'),
    ('mimt', '2s>1s', 'mimʌje'), ('mimt', '2>1de', 'mimuje'), ('mimt', '2>1pe', 'mʌmkʌje'),
    ('ŋɛn', '2s', 'ŋɛːʦe'), ('ŋɛn', '2d', 'ŋɛːʦije'), ('ŋɛn', '2p', 'ŋɛːsnuje'),
    ('ʣhɛm', '2s', 'ʣhɛ̂mje'), ('ʣhɛm', '2d', 'ʣhɛmije'), ('ʣhɛm', '2p', 'ʣhɛmnuje'),
]
for (v, scen, surf) in IMP:
    GOLD.append((v, VERB[v][1], scen, 'imp', surf))


def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if c != '̄')


def run():
    only_fails = '--fails' in sys.argv
    items = []
    for (verb, kind, scen, tense, surf) in GOLD:
        cls = VERB[verb][0]
        ana = G.analysis_string(verb, cls, scen, kind, tense)
        items.append(((verb, kind, scen, tense, surf), ana))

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
    by_para = {}
    by_verb = {}
    for ((verb, kind, scen, tense, surf), ana) in items:
        if ana is None:
            continue
        n += 1
        key = (tense,)
        by_para.setdefault(tense, [0, 0])[1] += 1
        by_verb.setdefault(verb, [0, 0])[1] += 1
        outs = gen.get(ana, [])
        outsn = set(norm(o) for o in outs)
        hit = norm(surf) in outsn
        if hit:
            ok += 1
            by_para[tense][0] += 1
            by_verb[verb][0] += 1
        else:
            fails.append((verb, scen, tense, surf, outs, ana))

    if not only_fails:
        print('=== KHALING held-out generation accuracy (char-level, NFD) ===')
        print('OVERALL: %d / %d = %.1f%%' % (ok, n, 100.0 * ok / n))
        print()
        print('by tense:')
        for k in sorted(by_para):
            o, t = by_para[k]
            print('  %-6s %3d/%3d  %5.1f%%' % (k, o, t, 100.0 * o / t))
        print('by verb:')
        for k in sorted(by_verb):
            o, t = by_verb[k]
            print('  %-6s %3d/%3d  %5.1f%%' % (k, o, t, 100.0 * o / t))
        print()
    print('=== mismatches (%d) ===' % len(fails))
    for (verb, scen, tense, surf, outs, ana) in fails:
        got = ','.join(outs) if outs else '(none/+?)'
        print('%-6s %-10s %-4s gold=%-12s got=%s' % (verb, scen, tense, surf, got))
    return ok, n


if __name__ == '__main__':
    run()
