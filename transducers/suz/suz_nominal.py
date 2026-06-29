#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
suz_nominal.py — ABSTRACT, STEM-INDEPENDENT nominal inflection + non-finite verb
morphology for Sunwar (suz).  Companion to suz_grid.py (the verb-AGREEMENT source
of truth).  This module owns ONLY material that is independent of any particular
noun or verb stem, so that suz_build.py can route EVERY noun/pronoun root and
EVERY verb stem through it without touching the audited subject-agreement grid.

Sources (Borchers, A Grammar of Sunwar, Brill 2008; book pages):
  * NOMINAL number   — §4.1, Table 20 (p.51)
  * NOMINAL case     — §4.2, Table 21 (p.53); pronoun case §4.4.2
  * NON-FINITE verbs — Chapter 6: INF §6.1, TEMP §6.3, VN §6.4, NOM2 §6.5,
                       IMPL §6.6, PF §6.8.2; post-finite SOC §6.8.1, NAR §5.16.16

DESIGN / OVERGENERATION CONTROL
  * Noun template is STEM-[NUMBER]-[CASE] (case follows number; §4.2.1).  Sunwar
    has NO possessive prefix/suffix paradigm — possession is one of the CASE
    suffixes (POSS -ke / GEN -ṅa) on the possessor noun (§4.2.7).  So the only
    inflectional nominal axes are NUMBER and CASE.
  * Case does NOT STACK in Sunwar (Borchers attests no case-on-case stacking,
    unlike Bantawa).  The pattern therefore licenses AT MOST ONE case morpheme;
    number, when present, always precedes that single case.  This is a strictly
    tighter bound than the Bantawa machine and is enforced by the audit.
  * The single-vowel locational suffixes IN -a (§4.2.9) and TO -e (§4.2.8) are
    DELIBERATELY EXCLUDED from the productive machine: a bare -a/-e on every noun
    is the largest spurious-acceptance surface and core locational arguments are
    frequently unmarked anyway (§4.2.2).  The distinctive INS/LOC, ABL, GEN, OBJ,
    POSS markers carry the spatial/relational load.  (Toggle ENABLE_VOWEL_LOC to
    re-include them if recall is preferred over precision.)
  * Non-finite suffixes attach to the UNALTERED bare stem (Borchers §6.4: "to
    unaltered verb stems").  They are emitted with the dedicated {N} boundary so
    that the stop-final voicing rule does NOT fire (gold: yap.o -> yapo, NOT
    *yabo).  {N} is the ONLY morphophonology symbol this module adds to the twol;
    it never occurs in a finite verb form, so the agreement machine is untouched.
"""

# Re-enable the bare single-vowel locational cases IN -a / TO -e if recall is
# preferred over precision (raises overgeneration; see module docstring).
ENABLE_VOWEL_LOC = False

# ---------------------------------------------------------------------------
# NUMBER — Borchers §4.1, Table 20 (p.51).  Singular is the unmarked zero; only
# DUAL and PLURAL are overt.  Plural has three DIALECTAL allomorphs (all listed
# in the abbreviation list as the standard PL morpheme -puki ~ -paki ~ -piki).
# ---------------------------------------------------------------------------
NOM_NUM = [
    ('<du>', '>niʃi'),   # DUAL  (formally identical to the numeral 'two')
    ('<pl>', '>puki'),   # PLURAL (Kũbhu/Bhujī/Pirtī)
    ('<pl>', '>paki'),   # PLURAL (Saipu)
    ('<pl>', '>piki'),   # PLURAL (Khiji Caṇḍeśvarī)
]

# ---------------------------------------------------------------------------
# CASE — Borchers §4.2, Table 21 (p.53).  All suffixal; single case only (no
# stacking).  Tags chosen to keep the six cases mutually distinct.
# ---------------------------------------------------------------------------
NOM_CASE = [
    ('<ins>',  '>mi'),    # INS/LOC agentive/instrumental/locative  §4.2.3-4.2.5
    ('<ins>',  '>ami'),   #   allomorph
    ('<ins>',  '>m'),     #   short allomorph (abbrev. list: INS/LOC -m ~ -mi)
    ('<obj>',  '>kali'),  # OBJ  patient marker                      §4.2.6
    ('<obj>',  '>kal'),   #   short allomorph
    ('<poss>', '>ke'),    # POSS possessive (animate possessor)      §4.2.7
    ('<gen>',  '>ṅa'),    # GEN  genitive (inanimate possessor)      §4.2.7
    ('<abl>',  '>la'),    # FROM/ABL ablative                        §4.2 (-la~-le~-re)
    ('<abl>',  '>le'),    #   allomorph
    ('<abl>',  '>re'),    #   allomorph
    ('<voc>',  '>au'),    # VOC  vocative                            §4.2.10
]
if ENABLE_VOWEL_LOC:
    NOM_CASE += [
        ('<all>', '>e'),  # TO  locational/allative (single vowel)   §4.2.8
        ('<ine>', '>a'),  # IN  locational (single vowel)            §4.2.9
    ]

# ---------------------------------------------------------------------------
# NON-FINITE verb suffixes — Borchers Chapter 6.  All attach to the unaltered
# stem via the {N} boundary (deletes, blocks stop-final voicing).  Each tuple is
# (analysis-tag, surface-after-stem).  Negation is the ma- prefix (§6.1, §6.4),
# emitted from column 1 of the 2-column NonFin lexicon.
# ---------------------------------------------------------------------------
NONFIN = [
    ('<inf>',  '{N}ca'),    # §6.1 infinitive / supine  (running text: mar pa.ca)
    ('<inf>',  '{N}cā'),    # §6.1 infinitive long-vowel citation form (pacā 'to do')
    ('<vn>',   '{N}o'),     # §6.4 verbal noun  (yap.o 'bought', most adjectives)
    ('<vn>',   '{N}ʃo'),    # §6.4 verbal noun  (paradigm-table sibilant rendering)
    ('<pf>',   '{N}a'),     # §6.8.2 perfect gerund  (kur.a 'having carried')
    ('<pf>',   '{N}ʃā'),    # §6.8.2 perfect gerund  (paradigm-table rendering)
    ('<temp>', '{N}ci'),    # §6.3 temporal participle  (a.ci 'time to go')
    ('<nmlz>', '{N}m'),     # §6.5 nominaliser2  (be.m 'death')
    ('<impl>', '{N}tik'),   # §6.6 implement marker  (be.tik 'pen')
    ('<impl>', '{N}tike'),  #   allomorph -tike
    ('<impl>', '{N}tek'),   #   allomorph -tek (written texts)
]
# Negative non-finite — only INF and VN are attested with the ma- prefix (§6.4).
NONFIN_NEG = [
    ('<neg><inf>', '{N}ca'),
    ('<neg><inf>', '{N}cā'),
    ('<neg><vn>',  '{N}o'),
    ('<neg><vn>',  '{N}ʃo'),
]

# ---------------------------------------------------------------------------
# POST-FINITE clitics — appended AFTER the whole agreement complex (the existing
# DerivPost slot in suz_build.py).  Kept distinctive to bound overgeneration: the
# short NAR allomorphs -ta/-t are intentionally omitted.
# ---------------------------------------------------------------------------
DERIV_POST_EXTRA = [
    ('<soc>', '>nu'),     # §6.8.1 present/synchronic gerund & sociative  -nu
    ('<nar>', '>bāta'),   # §5.16.16 narrative  -bāta (short -ta/-t omitted)
]


# ---------------------------------------------------------------------------
# lexd emitters
# ---------------------------------------------------------------------------
def fmt_nom_num():
    out = ['LEXICON NomNum']
    for tag, surf in NOM_NUM:
        out.append('%s:%s' % (tag, surf))
    return '\n'.join(out)


def fmt_nom_case():
    out = ['LEXICON NomCase']
    for tag, surf in NOM_CASE:
        out.append('%s:%s' % (tag, surf))
    return '\n'.join(out)


def fmt_nonfin():
    """2-column NonFin lexicon: col1 = ma- prefix region (surface only), col2 =
    analysis tag + {N}-bounded suffix.  Columns line-linked so the ma- prefix and
    the <neg> analysis tag always stay consistent (the apertium-lif technique)."""
    out = ['LEXICON NonFin(2)']
    for tag, surf in NONFIN:
        out.append('%-8s %s:%s' % (':', tag, surf))
    for tag, surf in NONFIN_NEG:
        out.append('%-8s %s:%s' % (':ma>', tag, surf))
    return '\n'.join(out)


def nominfl_pattern_lines(rootlex):
    """The explicit, non-stacking nominal-inflection pattern lines for one root
    lexicon.  Single case only; number (when present) precedes the single case.
    Line 1 keeps the BARE root, so nothing is lost."""
    return [
        '%s' % rootlex,                 # bare stem
        '%s NomNum' % rootlex,          # number only
        '%s NomNum? NomCase' % rootlex,  # (number?) + single case  (NO stacking)
    ]
