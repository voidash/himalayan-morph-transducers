#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dhi_noun.py — STEM-INDEPENDENT nominal inflection + missing non-finite verb
morphology for the Dhimal transducer (the Bantawa biglex/nominal-inflection
recipe, adapted to Dhimal from King 2009 ch.3 + ch.5).

This module ONLY supplies extra lexd LEXICON/PATTERN text blocks; it NEVER
touches the verb agreement grid (dhi_grid.py) or the verb twol.  dhi_build.py
imports it and appends the blocks, routing the big <n> noun roots through the
new case/number machine and the verb stems through the new non-finite machine.

----------------------------------------------------------------------------
1. NOMINAL INFLECTION  (King 2009 ch.3) — the decisive coverage lever
----------------------------------------------------------------------------
Dhimal nouns are otherwise emitted BARE; here every <n> root additionally
inflects across number and the bound case clitics, so a noun appears inflected
rather than only as a citation stem.  Two dimensions only:

  * NUMBER (§3.2.1): nouns are number-UNMARKED by default (bare = sg or pl), so
    the bare noun is still produced.  Plural is the suffix
        <-gelai> ~ <-galai>   general / productive plural
        <-lai>                 allomorph for human/animate referents & pronouns
        <-lai-gelai>           double plural (human totality; order fixed lai>gelai)
  * CASE / postposition clitics (§3.5).  ONLY the genuinely SUFFIXAL/clitic
    markers are modelled; COM (dopha~dosa §3.5.7), ALL (thekapa §3.5.8) and IND
    (cahĩ §3.5.9) are independent words, NOT bound suffixes, so they are excluded.
        GEN  -ko    §3.5.1     LOC  -ta    §3.5.2
        INST -hoi   §3.5.3     EL   -so    §3.5.4
        CIRC -bhari §3.5.5     DAT  -heŋ   §3.5.6   (-seŋ is restricted to
                                                     singular pronominals, which
                                                     are NOT in the noun lexicon)

  * NO possessive prefix.  UNLIKE Bantawa, Dhimal does NOT prefix possessors on
    the noun; possession is periphrastic — a possessive pronoun (oblique pronoun
    + GEN -ko, §3.3.2) precedes the noun as a separate word.  So there is no
    PossPref lexicon here (copying Bantawa's would manufacture non-existent forms).

CASE STACKING is restricted to exactly what King attests, to bound overgeneration
(§3.5.1, "the genitive suffix may co-occur with other case markers in headless
noun phrases"):
        GEN + LOC   wa-ko-ta      (ex.87), indira didi-ko-ta (ex.88)
        GEN + INST  betai-ko-hoi  (ex.89)
No other stack is licensed (max two case morphemes, GEN always first); number
always precedes case (jamal-lai-heŋ ex.147, jauhara-gelai-heŋ ex.165).  These are
emitted as EXPLICIT pattern lines, never a trailing-optional group, because lexd
distributes a trailing optional across ALL alternatives, which would over-license.

----------------------------------------------------------------------------
2. NON-FINITE / converb / nominaliser verb morphology (King 2009 ch.5 + §3.1.1)
----------------------------------------------------------------------------
High-frequency non-finite forms that the agreement grid does not cover.  Each is
a single STEM-INDEPENDENT suffix on the (optionally derived, optionally negated)
verb stem — implemented as a SEPARATE lexicon + pattern reusing the UNCHANGED
Pol / VStem / Deriv machine; the agreement grid is untouched.
        <seq>   -teŋ    sequential converb 'having X-ed'      §5.1.1
        <tem>   -lau    co-temporal converb 'when/while X-ing' §5.1.2
        <cond>  -nu     conditional 'if X'                    §5.1.4
        <impl>  -na     implicational 'because/that X'        §5.1.7
        <nmlz>  -ka     deverbal nominaliser 'the X-ing/one who Xs' §3.1.1
The nominaliser additionally takes the most frequent case markers (NOM+LOC
doɁ-ka-ta ex.102; NOM+GEN headless), reusing the same CaseLoc/CaseGen lexicons.
PURP -siŋ (§5.1.6) and NEG.COND -sa (§5.1.5) are deliberately NOT added: they are
segmentally identical to grid forms already present (ADH.DL -siŋ; APP -sa) and
adding them would only duplicate analyses (overgeneration control).
"""

# ---------------------------------------------------------------------------
# 1. NOMINAL INFLECTION data
# ---------------------------------------------------------------------------
# number: (analysis_tag, surface).  bare (sg) is produced by the pattern, not here.
NOM_NUM = [
    ('<pl>',       '>gelai'),      # §3.2.1 general / productive plural
    ('<pl>',       '>lai'),        # §3.2.1 human/animate/pronominal allomorph
    ('<pl><pl>',   '>lai>gelai'),  # §3.2.1 double plural (human totality)
]

# case lexicons: name -> [(analysis_tag, surface)].  All plain (no archiphoneme),
# so the existing twol (only %>:0 deletion) suffices — no new twol rule needed.
NOM_CASE = {
    'CaseGen':  [('<gen>',  '>ko')],       # §3.5.1 genitive
    'CaseLoc':  [('<loc>',  '>ta')],       # §3.5.2 locative
    'CaseInst': [('<ins>',  '>hoi')],      # §3.5.3 instrumental
    'CaseEl':   [('<ela>',  '>so')],       # §3.5.4 elative
    'CaseCirc': [('<circ>', '>bhari')],    # §3.5.5 circumlocative
    'CaseDat':  [('<dat>',  '>heŋ')],      # §3.5.6 dative
}
CASE_ORDER = ['CaseGen', 'CaseLoc', 'CaseInst', 'CaseEl', 'CaseCirc', 'CaseDat']

# explicit NomInfl pattern lines (one per licensed affix combination).  '%s' is
# the noun ROOT lexicon name.  Stacking bounded to GEN+LOC and GEN+INST only.
NOMINFL_LINES = [
    '%s',                              # bare noun (number-unmarked: sg or pl)
    '%s NomNum',                       # plural
    '%s NomNum? CaseGen',              # (PL?) GEN
    '%s NomNum? CaseLoc',              # (PL?) LOC
    '%s NomNum? CaseInst',             # (PL?) INST
    '%s NomNum? CaseEl',               # (PL?) EL
    '%s NomNum? CaseCirc',             # (PL?) CIRC
    '%s NomNum? CaseDat',              # (PL?) DAT
    '%s NomNum? CaseGen CaseLoc',      # §3.5.1 GEN+LOC  (wa-ko-ta)
    '%s NomNum? CaseGen CaseInst',     # §3.5.1 GEN+INST (betai-ko-hoi)
]

# ---------------------------------------------------------------------------
# 2. NON-FINITE / nominaliser data
# ---------------------------------------------------------------------------
NFIN = [
    ('<seq>',   '>teŋ'),    # §5.1.1 sequential converb
    ('<tem>',   '>lau'),    # §5.1.2 co-temporal converb
    ('<cond>',  '>nu'),     # §5.1.4 conditional
    ('<impl>',  '>na'),     # §5.1.7 implicational
]
NMLZ = [('<nmlz>', '>ka')]  # §3.1.1 deverbal nominaliser

# non-finite pattern lines.  '%s' = verb stem lexicon (VStem / BigVStem).  The
# nominaliser additionally feeds the two most frequent cases (LOC, GEN).
NONFIN_LINES = [
    'Pol(1) %s Deriv NFin Pol(2)',          # converbs / subordinators (Pol-wrapped)
    'Pol(1) %s Deriv Nmlz Pol(2)',          # bare deverbal nominal
    'Pol(1) %s Deriv Nmlz CaseLoc Pol(2)',  # §3.1.1 + §3.5.2  NOM+LOC (doɁ-ka-ta)
    'Pol(1) %s Deriv Nmlz CaseGen Pol(2)',  # §3.1.1 + §3.5.1  NOM+GEN (headless)
]


# ---------------------------------------------------------------------------
# lexd emitters
# ---------------------------------------------------------------------------
def fmt_nomnum():
    out = ['LEXICON NomNum']
    for tag, surf in NOM_NUM:
        out.append('%s:%s' % (tag, surf))
    return '\n'.join(out)


def fmt_case_lexicons():
    blocks = []
    for name in CASE_ORDER:
        lines = ['LEXICON %s' % name]
        for tag, surf in NOM_CASE[name]:
            lines.append('%s:%s' % (tag, surf))
        blocks.append('\n'.join(lines))
    return '\n\n'.join(blocks)


def fmt_nfin():
    out = ['LEXICON NFin']
    for tag, surf in NFIN:
        out.append('%s:%s' % (tag, surf))
    return '\n'.join(out)


def fmt_nmlz():
    out = ['LEXICON Nmlz']
    for tag, surf in NMLZ:
        out.append('%s:%s' % (tag, surf))
    return '\n'.join(out)


def fmt_nominfl_pattern(name, rootlex):
    return '\n'.join(['PATTERN %s' % name] +
                     [ln % rootlex for ln in NOMINFL_LINES])


def fmt_nonfin_pattern(name, stemlex):
    return '\n'.join(['PATTERN %s' % name] +
                     [ln % stemlex for ln in NONFIN_LINES])


def surface_chars():
    """Every surface character used by the new affixes (for the alphabet set)."""
    used = set()
    for _tag, surf in (NOM_NUM + NFIN + NMLZ +
                       [c for v in NOM_CASE.values() for c in v]):
        for ch in surf.replace('>', ''):
            used.add(ch)
    return used
