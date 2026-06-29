#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dhi_build.py — construct the compositional lexd for the Dhimal verb.

Reads ONLY the abstract grid (dhi_grid.documented_cells) + the stem class list.
It NEVER reads the concrete §15 gold word-forms.  Output apertium-dhi.dhi.lexd:

  * LEXICON VStem : 'lemma<v><class>:underlying-stem'  (one line per verb;
    the gold-cited test stems PLUS the open-class verbs from dhi_stems.tsv).
    underlying-stem carries archiphonemes resolved by twol:
        {T} = glottal-class deletable /t/   (-Ɂt; surfaces /t/ before a vowel)
        {K} = long-vowel-class deletable /k/ (-Vːk; surfaces /k/ before a vowel)
  * LEXICON Pol(1)/Pol(2) : prefixal polarity, multi-column so the ma-/mha-ma-
    prefix surface (col 1, front) stays consistent with the <neg>/<abs> tag
    (col 2, end).  Negation in Dhimal is purely prefixal (§4.4) — no suffix.
  * LEXICON Deriv : optional stem-adjacent derivation (recip/voice/deixis), the
    only place a verb gains an argument-changing morpheme (§4.8-4.9).
  * LEXICON Agr : the ONE stem-independent agreement+TAM machine, generated
    compositionally by dhi_grid.  No stem, no full word-form ever appears.

twol (apertium-dhi.dhi.twol) does the morphophonology (stem allomorphy + sandhi).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dhi_grid as G
import dhi_noun as NOUN

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'apertium-dhi.dhi.lexd')
ALPHA_OUT = os.path.join(HERE, 'dhi_alphabet.txt')
STEMS_TSV = '/Users/cdjk/github/llm/transducer/build/dhi/dhi_stems.tsv'

# ---------------------------------------------------------------------------
# Gold-cited test stems (§15) — listed here ONLY as STEM+CLASS (productive
# lexicon entries), NEVER as inflected forms.  lemma : (class, underlying).
# ---------------------------------------------------------------------------
GOLD_STEMS = {
    'hane':  ('regular', 'hane'),     # go/leave
    'han':   ('regular', 'han'),      # go
    'mhitu': ('regular', 'mhitu'),    # be hungry
    'cuma':  ('regular', 'cuma'),     # bring
    'pa':    ('regular', 'pa'),       # do/make
    'lo':    ('regular', 'lo'),       # come
    'dusu':  ('regular', 'dusu'),     # meet
    'hi':    ('regular', 'hi'),       # be/stay
    'gha':   ('regular', 'gha'),      # play
    'khar':  ('regular', 'khar'),     # cry
    'nal':   ('regular', 'nal'),      # know
    'rhai':  ('regular', 'rhai'),     # claw
    'goi':   ('regular', 'goi'),      # must
    'am':    ('regular', 'am'),       # drink
    'bigir': ('regular', 'bigir'),    # be broken
    'hiŋ':   ('regular', 'hiŋ'),      # listen
    'yum':   ('regular', 'yum'),      # sit
    'bhoi':  ('regular', 'bhoi'),     # break
    'ca':    ('regular', 'ca'),       # eat
    'yha':   ('regular', 'yha'),      # remain
    'cuŋ':   ('regular', 'cuŋ'),      # be cold
    # glottal class: surface stem ends -ʔ, underlying -ʔt (/t/ in {T})
    'doʔ':   ('glottal', 'doʔ{T}'),   # say
    'seʔ':   ('glottal', 'seʔ{T}'),   # kill
    'koʔ':   ('glottal', 'koʔ{T}'),   # pull
    'taʔ':   ('glottal', 'taʔ{T}'),   # put
    'sikaʔ': ('glottal', 'sikaʔ{T}'), # feel queasy
    'pheʔ':  ('glottal', 'pheʔ{T}'),  # beat
    # long-vowel class: surface stem ends -Vː, underlying -Vːk (/k/ in {K})
    'caː':   ('longV',   'caː{K}'),   # take
    'bhoː':  ('longV',   'bhoː{K}'),  # search
}

# ---------------------------------------------------------------------------
# Optional stem-adjacent derivation (slots +1..+3).  Empty entry first.
#   recip -su (+1) ; voice CAUS -pa / MID -nha / PASS -ca / DIR -pi (+2) ;
#   deixis DIST -pu / INTEN -lha / IM -gil / REL -dhi / VEN -pa (+3).
# Plus the documented stacked combos (MID+CAUS, RECIP+VEN).
# ---------------------------------------------------------------------------
DERIV = [
    ('',                  ''),           # no derivation (the default)
    ('<recp>',            'su'),
    ('<caus>',            'pa'),
    ('<mid>',             'nha'),
    ('<pass>',            'ca'),
    ('<dir>',             'pi'),
    ('<dist>',            'pu'),
    ('<inten>',           'lha'),
    ('<im>',              'gil'),
    ('<rel>',             'dhi'),
    ('<ven>',             'pa'),
    ('<mid><caus>',       'nha>pa'),     # indirect causative (ex.696)
    ('<recp><ven>',       'su>pa'),      # ex.341  taɁ-su-pa-li
    ('<recp><caus>',      'su>pa'),
    ('<dir><recp>',       'pi>su'),      # ex.337  doɁ-pi-su-khe (DIR + COL)
]

# ---------------------------------------------------------------------------
# Open-class stem ingestion: convert dhi_stems.tsv IPA -> King romanisation.
# ---------------------------------------------------------------------------
INVENTORY = set('aeiouəʌãĩõũ' + 'ː' + 'pbtdkgcjshmnŋlrwy' + 'ʔ' + 'zʈɖ')


def conv(s):
    """IPA (TSV) -> King-romanisation single-token form."""
    s = s.replace('‍', '').replace('‌', '')   # ZW(N)J
    s = s.replace('ʰ', 'h').replace('ʱ', 'h')           # modifier aspiration
    s = s.replace('tsh', 'ch').replace('ts', 'c')        # affricate -> King c/ch
    return s


def load_open_class(seen):
    """Return list of (lemma, class, underlying) for clean TSV verbs not already
    in `seen` (set of (lemma,class))."""
    out = []
    with open(STEMS_TSV, encoding='utf-8') as f:
        for line in f:
            if line.startswith('#'):
                continue
            p = line.rstrip('\n').split('\t')
            if len(p) < 6 or p[0] != 'V':
                continue
            stem_ipa, cls = p[4], p[5]
            if cls not in ('regular', 'glottal', 'longV'):
                continue
            lemma = conv(stem_ipa)
            if not lemma or ' ' in lemma:
                continue
            if any(ch not in INVENTORY for ch in lemma):
                continue
            key = (lemma, cls)
            if key in seen:
                continue
            seen.add(key)
            if cls == 'glottal':
                under = lemma + '{T}'
            elif cls == 'longV':
                under = lemma + '{K}'
            else:
                under = lemma
            out.append((lemma, cls, under))
    return out


def esc(s):
    """lexd-escape the archiphonemes (braces are literal in lexd)."""
    return s


def fmt_vstem(stems):
    lines = ['LEXICON VStem']
    for lemma, cls, under in stems:
        lines.append('%s<v><%s>:%s' % (lemma, cls, under))
    return '\n'.join(lines)


def fmt_deriv():
    lines = ['LEXICON Deriv']
    for tag, surf in DERIV:
        if surf == '':
            lines.append(':')                       # empty (no derivation)
        else:
            lines.append('%s:>%s' % (tag, surf))    # tag on analysis, >surf
    return '\n'.join(lines)


def fmt_pol():
    # multi-column: col1 = prefix surface (front), col2 = polarity tag (end)
    rows = [
        (':',          ':'),            # aff
        (':ma>',       '<neg>:'),       # NEG  ma-
        (':mha>ma>',   '<abs>:'),       # ABS  mha-ma-
    ]
    lines = ['LEXICON Pol(2)']
    for c1, c2 in rows:
        lines.append('%-12s %s' % (c1, c2))
    return '\n'.join(lines)


def fmt_agr(cells):
    lines = ['LEXICON Agr']
    for (tag, alts) in cells:
        for alt in alts:
            if alt == '':
                lines.append('%s:' % tag)           # bare-stem imperative
            else:
                lines.append('%s:>%s' % (tag, alt))
    return '\n'.join(lines)


# ---------------------------------------------------------------------------
# LEXICAL SCALE-UP (Bantawa biglex recipe) — the SEPARATE big lexicon.
# New open-class material from dhi_biglex.build() lives in its own lexd
# lexicons carrying a visible <big> provenance tag, so the audited productive
# verb core is never touched (overgeneration-control rule):
#   * BigRoot  : uninflected nominal / closed-class roots + class-undecidable
#                verbs (the latter additionally flagged <v><guess>).
#   * BigVStem : productive verbs (one STEM+CLASS line each) routed through the
#                UNCHANGED Pol/Deriv/Agr machine via PATTERN BigVerb.
# ---------------------------------------------------------------------------
def fmt_bigroot_n(noun_roots):
    """Noun roots (<n>) only — these are routed through the SEPARATE nominal
    inflection machine (dhi_noun) so every noun appears inflected (number/case),
    not just bare.  The bare noun is still produced by the first NomInfl line."""
    lines = ['LEXICON BigRootN']
    for surf, tag, _prov in noun_roots:        # tag == 'n'
        lines.append('%s<%s><big>:%s' % (surf, tag, surf))
    return '\n'.join(lines)


def fmt_bigroot_x(other_roots, flagged):
    """Non-noun open/closed-class roots (adj/adv/prn/post/num/...) plus the
    class-undecidable verbs — emitted BARE (uninflected), exactly as before.
    Adjectives do not inflect for case/number (§3.1.2); pronouns are a closed
    class with suppletive oblique stems (§3.3 Diagrams 4-6), so neither is routed
    through the noun machine (overgeneration control)."""
    lines = ['LEXICON BigRootX']
    for surf, tag, _prov in other_roots:       # tag != 'n'
        lines.append('%s<%s><big>:%s' % (surf, tag, surf))
    for _lemma, surf, _prov in flagged:
        lines.append('%s<v><guess><big>:%s' % (surf, surf))
    return '\n'.join(lines)


def fmt_bigvstem(bigverbs):
    """bigverbs:[(lemma,cls,underlying,prov)]."""
    lines = ['LEXICON BigVStem']
    for lemma, cls, under, _prov in bigverbs:
        lines.append('%s<v><%s><big>:%s' % (lemma, cls, under))
    return '\n'.join(lines)


def main():
    seen = set()
    stems = []
    for lemma, (cls, under) in GOLD_STEMS.items():
        stems.append((lemma, cls, under))
        seen.add((lemma, cls))
    open_stems = load_open_class(seen)
    stems.extend(open_stems)

    cells = G.documented_cells()

    # ---- LEXICAL SCALE-UP: load the SEPARATE big lexicon (dhi_biglex) -------
    import dhi_biglex
    big_roots, big_verbs, big_flagged, big_stats = dhi_biglex.build()

    # NOMINAL INFLECTION: partition big roots into NOUNS (inflected: number/case)
    # vs everything else (adj/adv/prn/post/num/... emitted bare, §3.1.2/§3.3).
    big_noun_roots = [r for r in big_roots if r[1] == 'n']
    big_other_roots = [r for r in big_roots if r[1] != 'n']
    have_nouns = bool(big_noun_roots)
    have_nonfin = bool(stems) or bool(big_verbs)

    out = []
    out.append('# Dhimal verb — PRODUCTIVE transducer (auto-generated by '
               'dhi_build.py from the abstract grid in dhi_grid.py).')
    out.append('# Single-argument (S/A) agreement: ONE person/number dimension '
               'x TAM, number-conditioned affix order.')
    out.append('# Adding a verb = ONE stem+class line; it then inflects across '
               'the whole paradigm.')
    out.append('# LEXICAL SCALE-UP: open-class roots (Webonary + King 2009 '
               'glossary) live in SEPARATE lexicons BigRoot/BigVStem with a '
               '<big> provenance tag; the productive verb core is untouched.')
    out.append('')
    out.append('PATTERNS')
    out.append('Verb')
    out.append('VerbNonFin')                       # converbs/nominaliser (gold)
    if big_verbs:
        out.append('BigVerb')
        out.append('BigVerbNonFin')                # converbs/nominaliser (big)
    if have_nouns:
        out.append('NomInflBig')                   # inflected nouns (case/number)
    if big_other_roots or big_flagged:
        out.append('BigNominalX')                  # bare non-noun roots
    out.append('')
    out.append('PATTERN Verb')
    out.append('Pol(1) VStem Deriv Agr Pol(2)')
    out.append('')
    # NON-FINITE / converb / nominaliser forms (SEPARATE pattern; reuses the
    # UNCHANGED Pol / Deriv machine; the verb agreement grid is NOT touched).
    out.append(NOUN.fmt_nonfin_pattern('VerbNonFin', 'VStem'))
    out.append('')
    if big_verbs:
        # big verbs reuse the UNCHANGED Pol / Deriv / Agr machine
        out.append('PATTERN BigVerb')
        out.append('Pol(1) BigVStem Deriv Agr Pol(2)')
        out.append('')
        out.append(NOUN.fmt_nonfin_pattern('BigVerbNonFin', 'BigVStem'))
        out.append('')
    # NOMINAL INFLECTION over the big noun roots (case/number, §3.2/§3.5)
    if have_nouns:
        out.append(NOUN.fmt_nominfl_pattern('NomInflBig', 'BigRootN'))
        out.append('')
    if big_other_roots or big_flagged:
        out.append('PATTERN BigNominalX')
        out.append('BigRootX')
        out.append('')
    out.append(fmt_vstem(stems))
    out.append('')
    out.append(fmt_deriv())
    out.append('')
    out.append(fmt_pol())
    out.append('')
    out.append(fmt_agr(cells))
    out.append('')
    # ---- NON-FINITE / nominaliser suffix lexicons (shared, stem-independent) --
    out.append(NOUN.fmt_nfin())
    out.append('')
    out.append(NOUN.fmt_nmlz())
    out.append('')
    # ---- NOMINAL INFLECTION affix lexicons (number + case, shared) -----------
    out.append(NOUN.fmt_nomnum())
    out.append('')
    out.append(NOUN.fmt_case_lexicons())
    out.append('')
    if big_verbs:
        out.append(fmt_bigvstem(big_verbs))
        out.append('')
    if have_nouns:
        out.append(fmt_bigroot_n(big_noun_roots))
        out.append('')
    if big_other_roots or big_flagged:
        out.append(fmt_bigroot_x(big_other_roots, big_flagged))
        out.append('')

    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out))

    # flagged sidecar (class-undecidable verbs surfaced uninflected as <guess>)
    with open(os.path.join(HERE, 'apertium-dhi.dhi.flagged.txt'),
              'w', encoding='utf-8') as f:
        f.write('# class-undecidable big verbs (uninflected, <v><guess><big>). '
                'lemma\tsurface\tsource\n')
        for lemma, surf, prov in big_flagged:
            f.write('%s\t%s\t%s\n' % (lemma, surf, prov))

    # emit the surface alphabet actually used (for the twol Alphabet section).
    used = set()
    for lemma, cls, under in stems:
        for ch in under.replace('{T}', '').replace('{K}', ''):
            used.add(ch)
    for surf, _tag, _prov in big_roots:
        used.update(surf)
    for _lm, _cls, under, _prov in big_verbs:
        used.update(under.replace('{T}', '').replace('{K}', ''))
    for (tag, alts) in cells:
        for alt in alts:
            for ch in alt.replace('>', ''):
                used.add(ch)
    for tag, surf in DERIV:
        for ch in surf.replace('>', ''):
            used.add(ch)
    for ch in 'manyomhasu':           # polarity / clitic chars
        used.add(ch)
    used.update(NOUN.surface_chars())  # nominal case/number + non-finite affixes
    with open(ALPHA_OUT, 'w', encoding='utf-8') as f:
        f.write(' '.join(sorted(used)) + '\n')

    n_gold = len(GOLD_STEMS)
    n_open = len(open_stems)
    by_cls = {}
    for _, cls, _ in stems:
        by_cls[cls] = by_cls.get(cls, 0) + 1
    big_by_pos = {}
    for _s, tag, _p in big_roots:
        big_by_pos[tag] = big_by_pos.get(tag, 0) + 1
    big_by_cls = {}
    for _lm, cls, _u, _p in big_verbs:
        big_by_cls[cls] = big_by_cls.get(cls, 0) + 1
    total_stems = len(stems) + len(big_verbs) + len(big_roots) + len(big_flagged)
    print('wrote %s' % OUT)
    print('  documented Agr cells : %d' % len(cells))
    print('  Agr lexicon entries  : %d' % sum(len(a) for _, a in cells))
    print('  PRODUCTIVE verbs     : %d  (gold %d + open-class %d) by-class %s'
          % (len(stems), n_gold, n_open, by_cls))
    print('  --- BIG LEXICON (separate, <big>) ---')
    print('  big verbs (productive): %d  by-class %s' % (len(big_verbs), big_by_cls))
    print('  big roots            : %d  by-pos %s' % (len(big_roots), big_by_pos))
    print('  --- NOMINAL INFLECTION (separate machine, §3.2/§3.5) ---')
    print('  INFLECTED nouns      : %d <n><big> roots x (number + 6 cases); '
          '%d NomInfl pattern lines; %d case lexicons; bare noun preserved'
          % (len(big_noun_roots), len(NOUN.NOMINFL_LINES), len(NOUN.NOM_CASE)))
    print('  bare non-noun roots  : %d (adj/adv/prn/post/num/... §3.1.2/§3.3)'
          % len(big_other_roots))
    print('  --- NON-FINITE / nominaliser (separate machine, ch.5/§3.1.1) ---')
    print('  non-finite cells     : %d converb/subordinator (%s) + nmlz -ka '
          '(+LOC,+GEN); Pol-wrapped, grid untouched'
          % (len(NOUN.NFIN), ' '.join(t for t, _ in NOUN.NFIN)))
    print('  big flagged verbs    : %d  (uninflected <v><guess><big>)'
          % len(big_flagged))
    print('  webonary contrib     : %s' % big_stats['web'])
    print('  king2009 contrib     : %s' % big_stats['gloss'])
    print('  TOTAL stems          : %d  (was %d productive-only)'
          % (total_stems, len(stems)))
    print('  surface alphabet     : %s' % ' '.join(sorted(used)))


if __name__ == '__main__':
    main()
