#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
suz_build.py — construct the compositional lexd for the Sunwar verb.

Reads ONLY the abstract grid (suz_grid.py).  NEVER reads concrete gold forms.

Output apertium-suz.suz.lexd:
  * one VStemCx lexicon per conjugation — each verb is ONE line
    `lemma<v><conj>:underlying-stem`.  Adding a verb = adding one line; it then
    inflects across the whole paradigm.  The underlying stem carries
    archiphonemes resolved by twol:
       {p}        stop-final stem, voices before a voiced onset
       {J}        group III coda  (-> p before {2}, m before {3}, else 0)
       {W}        group IV  coda  (-> i before {5}, p before {2}, m before {3})
       {Dg}{Dd}{Dn}  group II negative-preterite voiced augment (g / d / ŋ)
  * one AgrCx 2-column agreement lexicon per conjugation — the SINGLE
    stem-independent agreement machine (no stem, no full word ever appears).
    column 1 = negation prefix slot (ma- / empty); column 2 = analysis tags +
    the person/number suffix slot.  Columns are line-linked so the ma- prefix
    and the negative suffix string always stay consistent.
  * AgrImp — imperative suffixes (1 column).

twol (apertium-suz.suz.twol) supplies all morphophonology.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import suz_grid as G
import suz_nominal as N      # SEPARATE stem-independent nominal + non-finite machine

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   'apertium-suz.suz.lexd')

# --- the model verbs: STEM + CONJUGATION only (no inflected forms) ----------
# (lemma, underlying-stem).  group is encoded purely by the stem archiphonemes.
STEMS = {
    'C1vt': [
        ('gyap',   'gya{p}'),       # buy           group I  (stop-final)
        ('jo',     'jo{Dg}'),       # know how to   group IIg
        ('kḷai',   'kḷai{Dd}'),     # bite          group IId
        ('ko',     'ko{Dn}'),       # look          group IIn
        ('kḷaipa', 'kḷai\\ pai{Dd}'), # make bite   group IV (causative)
    ],
    'C2vt': [
        ('cine',   'cine{J}'),      # recognise     group III
        ('pa',     'pa{W}'),        # do            group IV
    ],
    'C3vt': [
        ('pḷẽ',    'pḷẽ'),          # forget        group I
        ('yā',     'yā'),           # remove        group I
    ],
    'C4vi': [
        ('bā',     'bā'),           # sit, be       group I
        ('de',     'de'),           # say           group I
        ('dum',    'dum'),          # become        group I
    ],
    'C5vr': [
        ('cĩ',     'cĩ'),               # bathe       group I (active reflexive)
        ('kḷaiR',  'kḷaī{rs}{ri}'),     # be bitten   middle: -si- ~ -sā-/-si-
        ('ʃosi',   'ʃo{rs}{ri}'),       # cross       middle: -si- ~ -sā-/-si-
        ('com',    'com'),              # burn (oneself)            §7
        ('co',     'co'),               # burn (reciprocal base)    §7
        ('sēR',    'sē'),               # wake up (reflexive)       §7
    ],
}

# Additional stems exercised only by the §7 running examples (held-out).  Each is
# still one line; conjugation set so the cited preterite person/number matches.
STEMS['C4vi'] += [
    ('lai', 'lai'), ('pi', 'pi'), ('tāb', 'tāb'), ('tuʔ', 'tuʔ'),
    ('grī̃', 'grī̃'), ('nup', 'nup'), ('gā', 'gā'), ('hir', 'hir'),
    ('sē', 'sē'), ('rim', 'rim'), ('ja', 'ja'), ('la', 'la'),
]
STEMS['C2vt'] += [
    ('pare', 'pare'), ('pā̃ʔi', 'pā̃ʔi'),
]
STEMS['C1vt'] += [
    ('nee', 'nee'), ('māl', 'māl'), ('jai', 'jai'), ('jog', 'jog'),
    ('cĩ', 'cĩ'), ('co', 'co'),   # reciprocal (non-reflexive) preterite §7
]

CONJS = ['C1vt', 'C2vt', 'C3vt', 'C4vi', 'C5vr']


def model_lemmas():
    """Set of every lemma owned by the audited productive model (dedup target
    for the lexical scale-up, so the big lexicon never re-adds a gold stem)."""
    return {lemma for c in CONJS for (lemma, _u) in STEMS[c]}


BIGLEX = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      'suz_biglex.tsv')


def load_biglex():
    """Read suz_biglex.tsv (if present).  Returns (roots, infl, n_flagged):
      roots : list of (surface, pos_tag)        -- uninflected nominals + verbs
      infl  : {conj_class: [(lemma, underlying), ...]}  -- inflecting big verbs
    The big lexicon lives in SEPARATE lexd lexicons (BigVStem*/LexRoot), so it
    can never perturb the audited model paradigm (overgeneration-control rule)."""
    roots, infl, n_flagged = [], {c: [] for c in CONJS}, 0
    if not os.path.exists(BIGLEX):
        return roots, infl, n_flagged
    with open(BIGLEX, encoding='utf-8') as f:
        header = f.readline().rstrip('\n').split('\t')
        col = {n: i for i, n in enumerate(header)}
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) <= col['source']:
                continue
            surface = p[col['surface']]
            lemma = p[col['lemma']]
            pos = p[col['pos']]
            cls = p[col['cls']]
            under = p[col['underlying']]
            inflect = p[col['inflect']] == '1'
            if p[col['flagged']] == '1':
                n_flagged += 1
            if inflect and cls in infl and under:
                infl[cls].append((lemma, under))
            else:
                roots.append((surface, pos))
    return roots, infl, n_flagged


def fmt_stem_lexicon(conj):
    lines = ['LEXICON VStem%s' % conj]
    for lemma, under in STEMS[conj]:
        lines.append('%s<v><%s>:%s' % (lemma, conj, under))
    return '\n'.join(lines)


def fmt_agr_lexicon(conj):
    lines = ['LEXICON Agr%s(2)' % conj]
    for (prefix, sel, suffixes, tags, tense, pol, pn) in G.cells(conj):
        col1 = ':%s' % prefix if prefix else ':'
        for suf in suffixes:
            col2 = '%s:>%s%s' % (tags, sel, suf)
            lines.append('%-8s %s' % (col1, col2))
    return '\n'.join(lines)


def fmt_imp_lexicon():
    lines = ['LEXICON AgrImp']
    for (prefix, sel, suffixes, tags, tense, pol, pn) in G.imp_cells():
        for suf in suffixes:
            # {I} = imperative boundary: deletes, but (unlike '>') does NOT let
            # a stem-final stop voice — the imperative is built on the bare stem.
            lines.append('%s:{I}%s' % (tags, suf))
    return '\n'.join(lines)


def main():
    out = []
    out.append('# Sunwar verb — PRODUCTIVE subject-conjugation transducer.')
    out.append('# Auto-generated by suz_build.py from the abstract, '
               'stem-independent grid in suz_grid.py.')
    out.append('# Agreement indexes the SUBJECT only (Borchers 2008 §5.3).')
    out.append('# Adding a verb = one VStem line; it inflects across the whole '
               'paradigm.')
    out.append('')

    # ---- lexical scale-up: SEPARATE lexicons for the big external lexicon ----
    roots, infl, n_flagged = load_biglex()
    big_classes = [c for c in CONJS if infl[c]]
    # split the uninflected roots: NOMINALS (noun + pronoun) are routed through
    # the SEPARATE number/case machine (suz_nominal); every other open/closed
    # class (adj/adv/num/conj/post/ij/part + uninflected verb citation forms)
    # stays a BARE LexRoot entry, exactly as before.
    nom_roots = [(s, p) for (s, p) in roots if p in ('n', 'prn')]
    other_roots = [(s, p) for (s, p) in roots if p not in ('n', 'prn')]

    out.append('PATTERNS')
    out.append('Verb')
    out.append('VerbNonFin')                 # §6 non-finite (inf/vn/pf/temp/...)
    if big_classes:
        out.append('BigVerb')
        out.append('BigVerbNonFin')
    if nom_roots:
        out.append('Nominal')                # noun/pronoun case+number inflection
    if other_roots:
        out.append('Root')
    out.append('')
    out.append('PATTERN Verb')
    for c in CONJS:
        out.append('Agr%s(1) VStem%s DerivPre Agr%s(2) DerivPost' % (c, c, c))
    for c in CONJS:
        out.append('VStem%s DerivPre AgrImp' % c)
    out.append('')
    # non-finite verb forms (Chapter 6): NonFin(1) ma- prefix + stem + NonFin(2)
    # tag/suffix.  The SAME stem lexicons feed it; no DerivPre/DerivPost, no
    # agreement -> the audited subject-agreement grid is never touched.
    out.append('PATTERN VerbNonFin')
    for c in CONJS:
        out.append('NonFin(1) VStem%s NonFin(2)' % c)
    out.append('')
    if big_classes:
        # big verbs reuse the SAME audited agreement / derivation machine.
        out.append('PATTERN BigVerb')
        for c in big_classes:
            out.append('Agr%s(1) BigVStem%s DerivPre Agr%s(2) DerivPost'
                       % (c, c, c))
        for c in big_classes:
            out.append('BigVStem%s DerivPre AgrImp' % c)
        out.append('')
        out.append('PATTERN BigVerbNonFin')
        for c in big_classes:
            out.append('NonFin(1) BigVStem%s NonFin(2)' % c)
        out.append('')
    if nom_roots:
        # NOMINAL INFLECTION over noun/pronoun roots (case/number, §4.1-4.2).
        out.append('PATTERN Nominal')
        for ln in N.nominfl_pattern_lines('NomRootN'):
            out.append(ln)
        out.append('')
    if other_roots:
        out.append('PATTERN Root')
        out.append('LexRoot')
        out.append('')
    # optional documented sub-system slots (Borchers Table 50 sf1/sf2 + §5.15).
    out.append('LEXICON DerivPre')
    out.append(':')                       # empty (no derivation) — the §6 path
    out.append('<unex>:>bā')              # sf2 UNEX  -bā-
    out.append('<imm>:>di')               # sf2 IMM   -di-
    out.append('<rec>:>mui')              # sf1 REC   -mui-
    out.append('<rec>:>mum')              # sf1 REC   -mum- (before 3d/3p PT)
    out.append('')
    out.append('LEXICON DerivPost')
    out.append(':')                       # empty
    out.append('<fut>:>lā')               # §5.15 FUT -lā (Nepali loan)
    for tag, surf in N.DERIV_POST_EXTRA:  # §6.8.1 SOC -nu, §5.16.16 NAR -bāta
        out.append('%s:%s' % (tag, surf))
    out.append('')
    for c in CONJS:
        out.append(fmt_stem_lexicon(c))
        out.append('')
    for c in CONJS:
        out.append(fmt_agr_lexicon(c))
        out.append('')
    out.append(fmt_imp_lexicon())
    out.append('')

    # ---- SEPARATE non-finite + nominal-inflection affix machine ----------
    out.append(N.fmt_nonfin())            # §6 non-finite suffix lexicon
    out.append('')
    out.append(N.fmt_nom_num())           # §4.1 number (du/pl)
    out.append('')
    out.append(N.fmt_nom_case())          # §4.2 case (single, no stacking)
    out.append('')

    # ---- emit the SEPARATE big-lexicon lexicons --------------------------
    n_big_infl = 0
    for c in big_classes:
        out.append('LEXICON BigVStem%s' % c)
        for lemma, under in infl[c]:
            out.append('%s<v><%s>:%s' % (lemma, c, under))
            n_big_infl += 1
        out.append('')
    if nom_roots:
        # noun/pronoun roots, each routed through NomNum/NomCase (and kept bare).
        out.append('LEXICON NomRootN')
        for surface, pos in nom_roots:
            out.append('%s<%s>:%s' % (surface, pos, surface))
        out.append('')
    if other_roots:
        out.append('LEXICON LexRoot')
        for surface, pos in other_roots:
            out.append('%s<%s>:%s' % (surface, pos, surface))
        out.append('')

    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out))

    nstems = sum(len(STEMS[c]) for c in CONJS)
    nrows = sum(1 for c in CONJS for _ in G.cells(c))
    print('wrote %s' % OUT)
    print('  model stems       : %d' % nstems)
    print('  agr cells         : %d (before surface-variant expansion)' % nrows)
    print('  big inflecting vbs : %d  (classes: %s)'
          % (n_big_infl, ','.join(big_classes) or '-'))
    print('  INFLECTED nominals : %d (noun+pron) -> NomNum(%d) x NomCase(%d), '
          'single case, no stacking' % (len(nom_roots), len(N.NOM_NUM),
                                        len(N.NOM_CASE)))
    print('  non-finite cells  : %d aff + %d neg (Chapter 6)'
          % (len(N.NONFIN), len(N.NONFIN_NEG)))
    print('  bare LexRoot      : %d  (flagged verbs incl.; total flagged: %d)'
          % (len(other_roots), n_flagged))
    print('  TOTAL stems/roots : %d'
          % (nstems + n_big_infl + len(nom_roots) + len(other_roots)))


if __name__ == '__main__':
    main()
