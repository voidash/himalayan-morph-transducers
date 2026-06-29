#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ybh_grid.py — THE ABSTRACT, STEM-INDEPENDENT SOURCE OF TRUTH.

This module encodes ONLY:
  * the 18-slot template (yakkha_verb_paradigm.md §2)
  * the morpheme inventory (§3)
  * the 63-cell biactantial agreement grid of ABSTRACT person/number affix
    strings (§4)   -- NO stem, NO concrete inflected word ever appears here
  * the TAM allomorph distribution (§3, Tables 8.13/8.14/8.15)
  * the negation circumfix logic (§5)

ybh_build.py turns this into a stem-independent lexd `LEXICON Agr` (multi-column,
apertium-lif technique).  The concrete gold word-forms (§6-§8) are NEVER read
here; they live only in ybh_test.py and are the held-out test set.

The agreement strings below are transcribed verbatim from the §4 grid table
(person/number affixes, TAM stripped).  Each token is a single morpheme slot
filler.  '>' morpheme boundaries and archiphonemes are added by the builder /
resolved by twol.
"""

# ---------------------------------------------------------------------------
# §4 grid.  Each entry: scenario -> (person_tokens, clitic, prefixN)
# person_tokens are the §4 affix string (affirmative), TAM-stripped, as a list
# of morpheme tokens.  Tokens:
#   u   = -u    3.P            (slot 7)
#   i   = -i    1/2PL.S/2P     (slot 5)
#   ci  = -ci   DUAL or 3NSG.P (slot 5 / 9)
#   c   = -ci   reduced before -u  (ci+u -> cu fusion, §1)
#   m   = -m    1/2PL>3        (slot 10)
#   ng  = -ŋ    1SG/EXCL       (slot 11)
#   nga = -ŋa   1SG/EXCL (the -ŋ(a) allomorph the grid writes before =na)
#   ka  = -ka   2              (slot 12)
#   nen = -nen  1>2            (slot 2)
#   cin = -cin  closed DUAL (1>2 region only)
#   in  = -in   closed 1/2PL (1>2 region only)
#   CP  = -N    nasal copy     (slots 4/8); value resolved m>n>ŋ, only kept when
#               a following -ci licenses it and a nasal base exists
# clitic: 'na' (=na NMLZ.SG) or 'ha' (=ha NMLZ.NSG) or '' .
# ---------------------------------------------------------------------------

# Transitive A>P cells (52).  Tokens are the BASE slot-ordered person/number
# morphemes WITHOUT any nasal copy: the copy (§3.5.8) is inserted PRODUCTIVELY
# before every -ci/-c by build_underlying.  Slot order (§2): nen(2) | ci/i(5) |
# u(7) | ci(9) | m(10) | ng/nga(11) | ka(12).
TRANS = {
    '1sg>2sg':       (['nen'],               'na', False),
    '1sg>2du':       (['nen', 'cin'],        'ha', False),
    '1sg>2pl':       (['nen', 'in'],         'ha', False),
    '1sg>3sg':       (['u', 'ng'],           'na', False),
    '1sg>3nsg':      (['u', 'ci', 'ng'],     'ha', False),

    '1du.excl>2sg':  (['nen', 'cin'],        'ha', False),
    '1du.excl>2du':  (['nen', 'cin'],        'ha', False),
    '1du.excl>2pl':  (['nen', 'in'],         'ha', False),
    '1du.excl>3sg':  (['c', 'u', 'ng'],      'na', False),
    '1du.excl>3nsg': (['c', 'u', 'ci', 'ng'], 'ha', False),

    '1pl.excl>2sg':  (['nen', 'in'],         'ha', False),
    '1pl.excl>2du':  (['nen', 'in'],         'ha', False),
    '1pl.excl>2pl':  (['nen', 'in'],         'ha', False),
    '1pl.excl>3sg':  (['u', 'm', 'nga'],     'na', False),
    '1pl.excl>3nsg': (['u', 'ci', 'm', 'ng'], 'ha', False),

    '1du.incl>3sg':  (['c', 'u'],            'na', False),
    '1du.incl>3nsg': (['c', 'u', 'ci'],      'ha', False),
    '1pl.incl>3sg':  (['u', 'm'],            'na', False),
    '1pl.incl>3nsg': (['u', 'ci', 'm'],      'ha', False),

    '2sg>1sg':       (['ng', 'ka'],          'na', False),
    '2sg>1nsg':      (['ka'],                'ha', False),
    '2sg>3sg':       (['u', 'ka'],           'na', False),
    '2sg>3nsg':      (['u', 'ci', 'ka'],     'ha', False),

    '2du>1sg':       (['ka'],                'ha', False),
    '2du>1nsg':      (['ka'],                'ha', False),
    '2du>3sg':       (['c', 'u', 'ka'],      'na', False),
    '2du>3nsg':      (['c', 'u', 'ci', 'ka'], 'ha', False),

    '2pl>1sg':       (['ka'],                'ha', False),
    '2pl>1nsg':      (['ka'],                'ha', False),
    '2pl>3sg':       (['u', 'm', 'ka'],      'na', False),
    '2pl>3nsg':      (['u', 'ci', 'm', 'ka'], 'ha', False),

    '3sg>1sg':       (['ng'],                'na', False),
    '3sg>1nsg':      ([],                    'ha', False),
    '3sg>2sg':       (['ka'],                'na', False),
    '3sg>2du':       (['ci', 'ka'],          'ha', False),
    '3sg>2pl':       (['i', 'ka'],           'ha', False),
    '3sg>3sg':       (['u'],                 'na', False),
    '3sg>3nsg':      (['u', 'ci'],           'ha', False),

    '3du>1sg':       ([],                    'ha', False),
    '3du>1nsg':      ([],                    'ha', False),
    '3du>2sg':       (['ka'],                'na', False),
    '3du>2du':       (['ci', 'ka'],          'ha', False),
    '3du>2pl':       (['i', 'ka'],           'ha', False),
    '3du>3sg':       (['c', 'u'],            'na', False),
    '3du>3nsg':      (['c', 'u', 'ci'],      'ha', False),

    '3pl>1sg':       ([],                    'ha', False),
    '3pl>1nsg':      ([],                    'ha', False),
    '3pl>2sg':       (['ka'],                'na', True),
    '3pl>2du':       (['ci', 'ka'],          'ha', False),
    '3pl>2pl':       (['i', 'ka'],           'ha', False),
    '3pl>3sg':       (['u'],                 'na', True),
    '3pl>3nsg':      (['u', 'ci'],           'ha', True),
}

# Intransitive S cells (11)
INTR = {
    '1sg':       (['ng'],        'na', False),
    '1du.excl':  (['ci', 'ng'],  'ha', False),
    '1pl.excl':  (['i', 'ng'],   'ha', False),
    '1du.incl':  (['ci'],        'ha', False),
    '1pl.incl':  (['i'],         'ha', False),
    '2sg':       (['ka'],        'na', False),
    '2du':       (['ci', 'ka'],  'ha', False),
    '2pl':       (['i', 'ka'],   'ha', False),
    '3sg':       ([],            'na', False),
    '3du':       (['ci'],        'ha', False),
    '3pl':       ([],            'ha', True),
}

# ---------------------------------------------------------------------------
# Agent of a transitive scenario (for -nin negation allomorph + copy heuristics)
# ---------------------------------------------------------------------------
def agent_of(scen):
    if '>' in scen:
        return scen.split('>')[0]
    return scen  # intransitive: the S is the "agent"

# ---------------------------------------------------------------------------
# TAM allomorph selection (§3, Tables 8.13/8.14/8.15).
# Returns list of TAM tokens inserted *after the stem* (slot 1), plus a flag for
# the slot-6 -wa allomorph which sits after a leading -i.
# The choice keys off the leading person token:
#   leading 'u'  -> the -wa / -uks / -uksa series  (3-patient, non-dual-agent)
#   leading 'i'  -> the -wa / -imi / -imisi series  (1/2PL)
#   else         -> the -meʔ / -ama / -amasa series
# ---------------------------------------------------------------------------
def tam_tokens(tense, person_tokens):
    lead = person_tokens[0] if person_tokens else None
    u_series = (lead == 'u')
    i_series = (lead == 'i')
    if tense == 'npst':
        if u_series or i_series:
            return ('wa', None)      # -wa allomorph (slot 6)
        return ('meq', None)         # -meʔ (slot 1)
    if tense == 'pst':
        return ('a', None)           # -a
    if tense == 'prf':
        if u_series:
            return ('uks', None)
        if i_series:
            return ('imi', None)
        return ('ama', None)
    if tense == 'pstprf':
        if u_series:
            return ('uksa', None)
        if i_series:
            return ('imisi', None)
        return ('amasa', None)
    if tense == 'npst.sbjv':
        return (None, None)          # no overt tense suffix
    if tense == 'pst.sbjv':
        return ('a', None)
    if tense == 'opt':
        return (None, None)          # built on npst.sbjv stem, +ni at slot 14
    if tense == 'imp':
        return ('a', None)           # imperative = past morphology
    raise ValueError('unknown tense ' + tense)


# Surface realisations of TAM tokens (morphophonemic, with archiphonemes/ʔ).
TAM_SURF = {
    'meq':  'meʔ',
    'wa':   'wa',
    'a':    'a',
    'uks':  'uks',
    'ama':  'ama',
    'amasa': 'amasa',
    'imi':  'imi',
    'imisi': 'imisi',
    'uksa': 'uksa',
}

# Person token surface (morphophonemic).  {k} = voiceable k of -ka; {N}=copy.
TOK_SURF = {
    'u':   'u',
    'i':   'i',
    'ci':  'ci',
    'c':   'c',      # ci reduced before u
    'm':   'm',
    'ng':  'ŋ',
    'nga': 'ŋa',
    'ka':  '{k}a',
    'nen': 'nen',
    'cin': 'cin',
    'in':  'in',
    'CP':  '{N}',
}

TENSE_TAGS = {
    'npst':      '<npst>',
    'pst':       '<pst>',
    'prf':       '<prf>',
    'pstprf':    '<pstprf>',
    'npst.sbjv': '<sbjv><npst>',
    'pst.sbjv':  '<sbjv><pst>',
    'opt':       '<opt>',
    'imp':       '<imp>',
}

# Agents that take the -nin negation allomorph (§5).
NIN_AGENTS = {'3pl', '1pl.incl'}


def _insert_copies(tok_list, neg, agent):
    """Insert a nasal copy immediately before every -ci/-c (the licenser,
    §3.5.8), with value chosen by the m>n>ŋ hierarchy.  The copy only appears
    when a nasal base exists in the word.  Returns the new token list."""
    has_m = 'm' in tok_list
    has_ng = ('ng' in tok_list) or ('nga' in tok_list)
    if has_m:
        copy = 'm'
    elif neg:
        # 1SG's own -ŋ is not overwritten by the negative -n (§6 tables);
        # otherwise the negative -n is the copy base (n > ŋ).
        copy = 'ng' if agent == '1sg' else 'n'
    elif has_ng:
        copy = 'ng'
    else:
        copy = None
    if copy is None:
        return list(tok_list)
    out = []
    for t in tok_list:
        if t in ('ci', 'c'):
            out.append(copy)
        out.append(t)
    return out


def build_underlying(scen, kind, tense, polarity):
    """Return (prefix_underlying, suffix_underlying, analysis_tags).

    Everything here is STEM-INDEPENDENT.  Output strings are morphophonemic:
    they contain archiphonemes ({a} pst, {k} -ka, {N}/ncopy copy, {q} n/a here)
    and '>' morpheme boundaries.  twol turns these + a stem into the surface.
    """
    grid = INTR if kind == 'intr' else TRANS
    if scen not in grid:
        return None
    person, clitic, prefixN = grid[scen]
    person = list(person)
    agent = agent_of(scen)
    neg = (polarity == 'neg')

    MOOD = ('npst.sbjv', 'pst.sbjv', 'opt', 'imp')
    # mood forms bar the nominaliser clitic (§4.7 note)
    if tense in MOOD:
        clitic = ''
    # ... except the nonpast-subjunctive negative keeps a final -na (§7.1)
    if tense == 'npst.sbjv' and neg:
        clitic = 'na'
    # the imperative has its own (intransitive) person set: 2SG bare, 2DU -ci,
    # 2PL the imperative plural -ni (§7.4: IMP = past morphology + new -ni)
    if tense == 'imp' and kind == 'intr':
        person = {'2sg': [], '2du': ['ci'], '2pl': ['ni']}.get(scen, person)
    # optative is built on the nonpast-subjunctive stem (3rd person, §7.3)
    if tense == 'opt' and kind == 'intr':
        person = {'3sg': [], '3du': ['ci'], '3pl': []}.get(scen, person)

    lead = person[0] if person else None
    useries = (lead == 'u')
    iseries = (lead == 'i')
    is12 = ('nen' in person)        # 1>2 portmanteau region (§5)

    pieces = []   # morphemes after the stem, in order
    if is12:
        # 1>2: NPST keeps -meʔ, PRF takes the -nuŋ allomorph, PST/mood take
        # no overt tense suffix; the -nen portmanteau blocks a suffixal -n.
        if tense == 'npst':
            pieces.append('me{Q}')
        elif tense in ('prf', 'pstprf'):
            pieces.append('nuŋ')
        rest = person
    elif tense == 'npst':
        if useries:
            pieces.append('wa'); rest = person
        elif iseries:
            pieces.append('i'); pieces.append('wa'); rest = person[1:]
        else:
            pieces.append('me{Q}'); rest = person
    elif tense in ('pst', 'pst.sbjv', 'imp'):
        pieces.append('{a}'); rest = person
    elif tense == 'prf':
        if useries:
            pieces.append('uks'); rest = person
        elif iseries:
            pieces.append('imi'); rest = person[1:]
        else:
            pieces.append('ama'); rest = person
    elif tense == 'pstprf':
        if useries:
            pieces.append('uksa'); rest = person
        elif iseries:
            pieces.append('imisi'); rest = person[1:]
        else:
            pieces.append('amasa'); rest = person
    elif tense in ('npst.sbjv', 'opt'):
        rest = person
    else:
        raise ValueError('tense ' + tense)

    # the nonpast-subjunctive does not host the nasal copy (§7.1: kheciŋ, not
    # *kheŋciŋ); every other paradigm does.
    if tense != 'npst.sbjv':
        rest = _insert_copies(rest, neg, agent)

    # map rest tokens to morphophonemic surface
    extra_surf = {'m': 'm', 'ng': 'ŋ', 'n': 'n'}
    for t in rest:
        if t in TOK_SURF:
            pieces.append(TOK_SURF[t])
        elif t in extra_surf:
            pieces.append(extra_surf[t])
        else:
            pieces.append(t)

    core = '>'.join(p for p in pieces if p != '')

    # negation suffix + the -ŋ -> -ŋa epenthesis before -n.
    # 1>2 (-nen) blocks the suffixal -n: prefix N- is the only negation (§5).
    if neg and not is12:
        if tense == 'opt':
            # optative neg: -n after a -ci (3DU), -nin otherwise (§7.3)
            negs = 'n' if 'ci' in person else 'nin'
        else:
            # -nin only for a transitive 3PL.A / 1PL.INCL.A agent (§5);
            # intransitive S (incl. 3PL.S, 1PL.INCL.S) takes plain -n.
            negs = 'nin' if (kind == 'tr' and agent in NIN_AGENTS) else 'n'
        if core.endswith('ŋ'):
            core = core + 'a'           # excl/1SG -ŋ -> -ŋa before -n
        core = core + ('>' if core else '') + negs

    # optative -ni comes at slot 14, AFTER any negation suffix (§7.3)
    if tense == 'opt':
        core = core + ('>' if core else '') + 'ni'

    if clitic:
        core = core + ('>' if core else '') + clitic

    prefix = '{N}' if (neg or prefixN) else ''

    tags = TENSE_TAGS[tense]
    tags += '<neg>' if neg else ''
    # scenario tag
    if kind == 'intr':
        tags += '<S_' + scen.replace('.', '') + '>'
    else:
        a, p = scen.split('>')
        tags += '<A_' + a.replace('.', '') + '><P_' + p.replace('.', '') + '>'
    return (prefix, core, tags)


def analysis_string(lemma, cls, scen, kind, tense, pol):
    """The exact upper-side (analysis) string the FST expects for a cell."""
    built = build_underlying(scen, kind, tense, pol)
    if built is None:
        return None
    _, _, tags = built
    return '%s<v><%s>%s' % (lemma, cls, tags)

