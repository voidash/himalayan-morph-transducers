#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tdh_build.py — construct the compositional lexd for the Thulung verb.

Reads ONLY the abstract grid / stem-selection tables from tdh_grid.py.  NEVER
reads the concrete gold word-forms.  Output (apertium-tdh.tdh.lexd):

  * LEXICON VStemI / VStemII / VStemIIc / VStemIII : the model verbs, each as a
    single line  `lemma<v><class>:S1 lemma<v><class>:S2 lemma<v><class>:S3`
    (multi-column: stem1/stem2/stem3).  Adding a verb = ONE line.
  * LEXICON Agr<GROUP>_S<k> : the stem-independent agreement machine, one
    partition per (class-group, stem-role).  Each is the apertium-lif 2-column
    lexicon: col1 = the negation prefix slot (mi- or empty), col2 = analysis
    tags + the portmanteau suffix.  col(1)/col(2) are row-linked so the mi-
    circuit stays consistent.  No stem and no full word ever appears in an Agr.

The PATTERN pairs VStem<GROUP>(k) with Agr<GROUP>_S<k>, so the stem allomorph
chosen for a cell is exactly the one Tables 4-5 prescribe.  twol
(apertium-tdh.tdh.twol) resolves the archiphonemes / boundary sandhi.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tdh_grid as G

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   'apertium-tdh.tdh.lexd')

# ---- model verbs: (lemma, class, stem1, stem2, stem3) ---------------------
# stems are abstract pieces with archiphonemes ({T} past augment, {D} IIc
# retroflex augment).  NO inflected word here.
VERBS = [
    # group VStemII  (Table 4 stem map)
    ('rjamu',  'IIa',  'rjak',  'rja',  'rja'),
    ('remmu',  'IIb',  'rep',   'rem',  'rem'),
    ('romu',   'IIa',  'rok',   'ro',   'ro'),     # intransitive 'come'
    # group VStemIIc
    ('senmu',  'IIc',  'seʔ',   'sen',  'se{D}'),
    ('bremu',  'IIc',  'brer',  'bre',  'bre{D}'),
    # group VStemIII (Table 5 stem map)
    ('lwamu',  'IIIa', 'lwas',  'lwa',  'lwa{T}'),
    ('tsamu',  'IIIb', 'tsai',  'tsa',  'tsa{T}'),
    ('ɖumu',   'IIIc', 'ɖuŋ',   'ɖu',   'ɖu{T}'),
    # group VStemI (invariant)
    ('jalmu',  'I',    'jal',   'jal',  'jal'),
    ('malmu',  'I',    'mal',   'mal',  'mal'),
    ('kurmu',  'I',    'kur',   'kur',  'kur'),
]

# group -> representative class for the stem-role table
GROUP_REP = {'VStemI': 'I', 'VStemII': 'IIa', 'VStemIIc': 'IIc', 'VStemIII': 'IIIa'}

# imperative stem-role per group
IMP_STEM = {
    'VStemI':   {'2s': 'S1', '2d': 'S1', '2p': 'S1'},
    'VStemII':  {'2s': 'S1', '2d': 'S1', '2p': 'S1'},
    'VStemIIc': {'2s': 'S1', '2d': 'S3', '2p': 'S3'},
    'VStemIII': {'2s': 'S1', '2d': 'S2', '2p': 'S2'},
}

TENSES = ['npst', 'pst']
POLS = ['aff', 'neg']


def all_cells():
    """Yield (kind, scen, tense, pol) for every documented cell."""
    # transitive
    for (a, p) in sorted(set(list(G.TR_NPST) + list(G.TR_PST)
                             + [(a, '3s') for a in G.ROWS])):
        for tense in TENSES:
            for pol in POLS:
                yield ('tr', '%s>%s' % (a, p), tense, pol)
    # intransitive
    for r in G.ROWS:
        for tense in TENSES:
            for pol in POLS:
                yield ('intr', r, tense, pol)
    # imperative
    for r in ('2s', '2d', '2p'):
        for pol in POLS:
            yield ('imp', r, tense, pol) if False else ('imp', r, 'npst', pol)


def cell_stem_role(group, kind, scen, tense, pol):
    rep = GROUP_REP[group]
    if kind == 'imp':
        return IMP_STEM[group][scen]
    # negation re-uses the NON-PAST agreement column AND its stem (§2)
    eff_tense = 'npst' if pol == 'neg' else tense
    row = scen.split('>')[0] if kind == 'tr' else scen
    return G.stem_role(rep, row, eff_tense, kind)


def build_agr_partitions():
    """For each group, partition every documented agr entry by stem-role.
    Returns {group: {role: [(prefix, tags, suffix), ...]}}."""
    parts = {g: {'S1': [], 'S2': [], 'S3': []} for g in GROUP_REP}
    seen = {g: set() for g in GROUP_REP}
    for group in GROUP_REP:
        rep = GROUP_REP[group]
        for (kind, scen, tense, pol) in all_cells():
            built = G.build_underlying(rep, scen, kind, tense, pol)
            if built is None:
                continue
            prefix, suffix, tags = built
            role = cell_stem_role(group, kind, scen, tense, pol)
            key = (role, prefix, tags, suffix)
            if key in seen[group]:
                continue
            seen[group].add(key)
            parts[group][role].append((prefix, tags, suffix))
    return parts


def fmt_stem_lexicon():
    """One multi-column line per verb: lemma:S1  lemma:S2  lemma:S3."""
    groups = {'VStemI': [], 'VStemII': [], 'VStemIIc': [], 'VStemIII': []}
    for (lemma, cls, s1, s2, s3) in VERBS:
        g = G.stem_lexicon_of(cls)
        an = '%s<v><%s>' % (lemma, cls)
        line = '%s:%s %s:%s %s:%s' % (an, s1, an, s2, an, s3)
        groups[g].append(line)
    out = []
    for g, lines in groups.items():
        out.append('LEXICON %s(3)' % g)   # 3 columns: stem1 / stem2 / stem3
        out.extend(lines)
        out.append('')
    return '\n'.join(out)


def fmt_agr_lexicon(name, rows):
    lines = ['LEXICON %s(2)' % name]
    for (prefix, tags, suffix) in rows:
        # col1: negation prefix slot.  col2: tags + portmanteau suffix.
        col1 = (':%s>' % prefix) if prefix else ':'
        col2 = '%s:>%s' % (tags, suffix)
        lines.append('%-8s %s' % (col1, col2))
    return '\n'.join(lines)


def main():
    parts = build_agr_partitions()

    out = []
    out.append('# Thulung verb — PRODUCTIVE biactantial transducer.')
    out.append('# Auto-generated by tdh_build.py from the abstract grid in '
               'tdh_grid.py.  Adding a verb = ONE stem line.')
    out.append('')
    out.append('PATTERNS')
    out.append('Verb')
    out.append('')
    out.append('PATTERN Verb')
    # pair each stem column with the agr partition that uses that stem
    role_idx = {'S1': 1, 'S2': 2, 'S3': 3}
    for group in ('VStemI', 'VStemII', 'VStemIIc', 'VStemIII'):
        for role in ('S1', 'S2', 'S3'):
            if not parts[group][role]:
                continue
            agr = 'Agr_%s_%s' % (group, role)
            out.append('%s(1) %s(%d) %s(2)'
                       % (agr, group, role_idx[role], agr))
    out.append('')
    out.append(fmt_stem_lexicon())
    for group in ('VStemI', 'VStemII', 'VStemIIc', 'VStemIII'):
        for role in ('S1', 'S2', 'S3'):
            rows = parts[group][role]
            if not rows:
                continue
            out.append(fmt_agr_lexicon('Agr_%s_%s' % (group, role), rows))
            out.append('')

    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out))

    print('wrote %s' % OUT)
    for group in ('VStemI', 'VStemII', 'VStemIIc', 'VStemIII'):
        for role in ('S1', 'S2', 'S3'):
            n = len(parts[group][role])
            if n:
                print('  %-18s %-3s : %d agr rows' % (group, role, n))
    print('  verbs: %d' % len(VERBS))


if __name__ == '__main__':
    main()
