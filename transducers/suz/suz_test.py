#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
suz_test.py — HELD-OUT validation for the Sunwar verb transducer.

The gold word-forms are PARSED DIRECTLY from build/suz/suz_verb_paradigm.md
(§6 full worked paradigms, the §6 header imperatives, and the §7 running-example
forms).  These forms were NEVER given to the lexd: suz_build.py only ever sees
the abstract grid (suz_grid.py) + each verb's stem+conjugation.  This script asks
the FST to GENERATE every documented cell and reports exact (character-level)
held-out accuracy, overall and by paradigm, with the named residue.

Usage:  python3 suz_test.py            (full report)
        python3 suz_test.py --fails    (also list every mismatch)
"""

import os
import re
import sys
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import suz_grid as G

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, 'apertium-suz.suz.gen.hfst')
SPEC = os.path.normpath(os.path.join(HERE, '..', 'suz', 'suz_verb_paradigm.md'))

# section number -> (lemma, conjugation) ; matches the stems in suz_build.py
SECT = {
    '6.1':  ('gyap',   'C1vt'),
    '6.2':  ('jo',     'C1vt'),
    '6.3':  ('kḷai',   'C1vt'),
    '6.4':  ('ko',     'C1vt'),
    '6.5':  ('kḷaipa', 'C1vt'),
    '6.6':  ('cine',   'C2vt'),
    '6.7':  ('pa',     'C2vt'),
    '6.8':  ('pḷẽ',    'C3vt'),
    '6.9':  ('yā',     'C3vt'),
    '6.10': ('bā',     'C4vi'),
    '6.11': ('de',     'C4vi'),
    '6.12': ('dum',    'C4vi'),
    '6.13': ('cĩ',     'C5vr'),
    '6.14': ('kḷaiR',  'C5vr'),
    '6.15': ('ʃosi',   'C5vr'),
}

COLMAP = {
    'non-pret':       ('npt', 'aff'),
    'neg.non-pret':   ('npt', 'neg'),
    'preterite':      ('pt',  'aff'),
    'neg.preterite':  ('pt',  'neg'),
    'simplex':        ('simplex', 'aff'),
}

ROWMAP = {'1s': '1s', '2s': '2s', '3s': '3s', '1d': '1d', '2d': '2d',
          '3d': '3d', '3dhon': '3dh', '3dh': '3dh', '1p': '1p', '2p': '2p',
          '3p': '3p'}


def expand_paren_optionals(form):
    """Expand single '(x)' optional groups in a gold form -> set of variants."""
    i = form.find('(')
    if i < 0:
        return {form}
    j = form.find(')', i)
    inner = form[i + 1:j]
    rest = form[j + 1:]
    out = set()
    for tail in expand_paren_optionals(rest):
        out.add(form[:i] + inner + tail)
        out.add(form[:i] + tail)
    return out


def clean_cell(raw):
    """Turn a gold table cell into a set of accepted surface forms (or None)."""
    s = raw.strip()
    if not s or s in ('—', '–', 'n.a.', '— (n.a.)', '– (n.a.)'):
        return None
    if 'n.a.' in s:
        return None
    # strip flag markers ' ⚑F1' etc and anything after them on the cell
    s = re.sub(r'\s*⚑\S*.*$', '', s).strip()
    # '(bare stem)' / '(bare)' notations: keep the bare form
    s = re.sub(r'\s*\(bare[^)]*\)', '', s).strip()
    # drop explanatory parentheticals that contain '=' or spaces
    s = re.sub(r'\s*\([^)]*[=][^)]*\)', '', s).strip()
    s = re.sub(r'\s*\([^)]*\s[^)]*\)', '', s).strip()
    if not s:
        return None
    forms = set()
    for alt in s.split('~'):
        alt = alt.strip()
        if not alt:
            continue
        forms |= expand_paren_optionals(alt)
    forms = {f for f in forms if f and 'n.a' not in f}
    return forms or None


def parse_md():
    """Parse §6 paradigm tables, §6 header imperatives, §7 forms.
    Returns list of gold dicts: lemma, conj, tense, pol, pn, accepted(set), src."""
    txt = open(SPEC, encoding='utf-8').read()
    lines = txt.splitlines()
    gold = []

    cur = None         # (sect, lemma, conj)
    header_cols = None
    for ln in lines:
        m = re.match(r'^###\s+(6\.\d+)\b', ln)
        if m:
            sect = m.group(1)
            cur = (sect,) + SECT.get(sect, (None, None))
            header_cols = None
            # parse imperative from the header line: 'Imp: a / b / c'
            mi = re.search(r'Imp:\s*([^\n|]+?)\s*$', ln)
            if mi and cur[1]:
                parts = [p.strip() for p in mi.group(1).split('/') if p.strip()]
                pn_order = ['2s', '2d', '2p', '2pp']
                for k, raw in enumerate(parts):
                    if k >= len(pn_order):
                        break
                    acc = clean_cell(raw)
                    if acc:
                        gold.append(dict(lemma=cur[1], conj=cur[2], tense='imp',
                                         pol='aff', pn=pn_order[k], accepted=acc,
                                         src=sect + ' imp'))
            continue
        if cur and cur[1] and ln.lstrip().startswith('|'):
            cells = [c.strip() for c in ln.strip().strip('|').split('|')]
            # header row?
            low = [c.lower() for c in cells]
            if any(c in COLMAP for c in low):
                header_cols = low
                continue
            if set(''.join(cells)) <= set('-: '):   # separator row
                continue
            if header_cols is None:
                continue
            row_label = cells[0]
            pn = ROWMAP.get(row_label)
            if pn is None:
                continue
            for ci, colname in enumerate(header_cols):
                if colname not in COLMAP:
                    continue
                if ci >= len(cells):
                    continue
                acc = clean_cell(cells[ci])
                if not acc:
                    continue
                tense, pol = COLMAP[colname]
                if tense == 'simplex' and cur[2] != 'C3vt':
                    continue
                gold.append(dict(lemma=cur[1], conj=cur[2], tense=tense,
                                 pol=pol, pn=pn, accepted=acc,
                                 src=sect))
    return gold


# ---------------------------------------------------------------------------
# §7 HELD-OUT running-example forms (Borchers §5.6–§5.15, §4).  Each is annotated
# with (lemma, conj, deriv-pre, tense, pol, pn, deriv-post) so the FST can be
# asked to generate it; the gold surface is the §7 table form (dots removed).
# These exercise the documented sub-systems: UNEX -bā-, IMM -di-, REC -mui/-mum-,
# RM -sā-, FUT -lā.
# ---------------------------------------------------------------------------
SEVEN = [
    # lemma  conj    deriv     tense pol  pn   post     gold
    ('lai',  'C4vi', '',       'npt','aff','1s','',     'lainun'),
    ('pi',   'C4vi', '',       'npt','aff','1s','',     'pinun'),
    ('tāb',  'C4vi', '',       'npt','aff','2s','',     'tābne'),
    ('tuʔ',  'C4vi', '',       'npt','aff','1d','',     'tuʔnasku'),
    ('pare', 'C2vt', '',       'npt','aff','3s','',     'pareba'),
    ('bā',   'C4vi', '',       'npt','aff','3s','',     'bāba'),
    ('de',   'C4vi', '',       'pt', 'aff','3s','',     'deta'),
    ('grī̃', 'C4vi', '',       'pt', 'aff','3s','',     'grī̃ta'),
    ('nup',  'C4vi', '',       'pt', 'aff','3s','',     'nupt'),
    ('nee',  'C1vt', '',       'pt', 'aff','3s','',     'neetu'),
    ('gā',   'C4vi', '',       'pt', 'aff','3p','',     'gātem'),
    ('hir',  'C4vi', '<unex>', 'pt', 'aff','2p','',     'hirbātinī̃'),
    ('hir',  'C4vi', '<unex>', 'pt', 'aff','3p','',     'hirbāteme'),
    ('cĩ',   'C5vr', '',       'pt', 'aff','1s','',     'cĩsāṅ'),
    ('com',  'C5vr', '',       'pt', 'aff','3p','',     'comsām'),
    ('sē',   'C4vi', '',       'pt', 'aff','1s','',     'sētī'),
    ('sēR',  'C5vr', '',       'pt', 'aff','1s','',     'sēsāṅ'),
    ('ʃosi', 'C5vr', '',       'pt', 'aff','3s','',     'ʃosāu'),
    ('cĩ',   'C1vt', '<rec>',  'pt', 'aff','3p','',     'cĩmumtem'),
    ('cĩ',   'C5vr', '<rec>',  'pt', 'aff','1s','',     'cĩmuisāṅ'),
    ('co',   'C1vt', '<rec>',  'pt', 'aff','3p','',     'comumtem'),
    ('co',   'C5vr', '<rec>',  'pt', 'aff','3p','',     'comuisām'),
    ('rim',  'C4vi', '<imm>',  'imp','aff','2p','',     'rimdin'),
    ('ja',   'C4vi', '<imm>',  'npt','aff','3s','',     'jadiba'),
    ('jog',  'C1vt', '',       'npt','aff','3s','<fut>','jogalā'),
    ('māl',  'C1vt', '',       'npt','aff','1s','',     'mālnun'),
    ('cine', 'C2vt', '',       'npt','aff','2s','',     'cinene'),
    ('jai',  'C1vt', '',       'npt','aff','2s','',     'jaine'),
    ('la',   'C4vi', '',       'npt','aff','2s','',     'lane'),
    ('pā̃ʔi','C2vt', '',       'npt','aff','2p','',     'pā̃ʔininī̃'),
]


def seven_gold():
    out = []
    for (lemma, conj, deriv, tense, pol, pn, post, gold) in SEVEN:
        ana = '%s<v><%s>%s<%s><%s><%s>%s' % (lemma, conj, deriv, tense, pol,
                                             pn, post)
        out.append(dict(lemma=lemma, conj=conj, tense='§7', pol=pol, pn=pn,
                        accepted={gold}, src='§7', ana=ana))
    return out


def generate(analyses):
    res = subprocess.run(['hfst-lookup', '-q', GEN],
                         input='\n'.join(analyses) + '\n',
                         capture_output=True, text=True)
    out = {}
    for line in res.stdout.splitlines():
        if not line.strip():
            continue
        p = line.split('\t')
        if len(p) >= 2:
            inp, surf = p[0], p[1]
            if surf.endswith('+?'):
                out.setdefault(inp, [])
            else:
                out.setdefault(inp, []).append(surf)
    return out


def run():
    only_fails = '--fails' in sys.argv
    gold = parse_md() + seven_gold()
    analyses = []
    for g in gold:
        if 'ana' not in g:
            g['ana'] = G.analysis_string(g['lemma'], g['conj'], g['tense'],
                                         g['pol'], g['pn'])
        analyses.append(g['ana'])
    gen = generate(analyses)

    n = ok = 0
    by = {}
    fails = []
    for g in gold:
        n += 1
        key = (g['tense'], g['pol'])
        by.setdefault(key, [0, 0])
        by[key][1] += 1
        outs = set(gen.get(g['ana'], []))
        hit = bool(outs & g['accepted'])
        if hit:
            ok += 1
            by[key][0] += 1
        else:
            fails.append((g, outs))

    if not only_fails:
        print('=== Sunwar verb — HELD-OUT generation accuracy ===')
        print('overall: %d / %d = %.1f%%' % (ok, n, 100.0 * ok / n))
        print()
        print('by paradigm (tense, polarity):')
        for k in sorted(by):
            o, t = by[k]
            print('  %-18s %3d/%3d  %5.1f%%' % (str(k), o, t, 100.0 * o / t))
        # by conjugation
        byc = {}
        for g in gold:
            byc.setdefault(g['conj'], [0, 0])
            byc[g['conj']][1] += 1
            outs = set(gen.get(g['ana'], []))
            if outs & g['accepted']:
                byc[g['conj']][0] += 1
        print()
        print('by conjugation:')
        for k in sorted(byc):
            o, t = byc[k]
            print('  %-6s %3d/%3d  %5.1f%%' % (k, o, t, 100.0 * o / t))
        print()
    print('=== mismatches (%d) ===' % len(fails))
    if only_fails or True:
        for (g, outs) in fails:
            got = ','.join(sorted(outs)) if outs else '(none/+?)'
            acc = '|'.join(sorted(g['accepted']))
            print('%-7s %-8s %-4s %-4s %-8s gold=%-22s got=%s' %
                  (g['lemma'], g['conj'], g['tense'], g['pol'], g['pn'],
                   acc, got))
    return ok, n


if __name__ == '__main__':
    run()
