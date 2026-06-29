#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bap_build.py — construct the compositional lexd for the Bantawa verb.

Reads ONLY the abstract grid in bap_grid.py.  NEVER reads the concrete gold.
Output apertium-bap.bap.lexd:
  * LEXICON VStemTr / VStemItr : model verbs, each STEM + CLASS tag only
    (adding a verb = ONE line:  lemma<v><class>:underlying-stem).
  * LEXICON AgrTr / AgrItr : the ONE stem-independent agreement machine,
    multi-column (apertium-lif technique).  Col 1 = pre-stem prefix region
    (surface only), Col 2 = analysis tags + post-stem suffix region.  The two
    columns are paradigm-linked so the negation circumfix / 3PL prefix stay
    consistent.  No stem and no full word-form ever appears in an Agr entry.

twol (apertium-bap.bap.twol) does the morphophonology.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bap_grid as G
import bap_lexicon as L

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'apertium-bap.bap.lexd')
FLAGGED_OUT = os.path.join(HERE, 'apertium-bap.bap.flagged.txt')

# ---- model verbs: STEM + CLASS only -------------------------------------
# underlying stem = pre-consonantal stem + an alternation archiphoneme:
#   {T} class 1 (t-conj): kʰat{T} -> kʰat ~ kʰatt
#   {S} class 2 (s-conj)
#   {L} class 3a (n->l): ko{L} -> kon ~ kol
#   (bare V) class 3a vowel: ca, ta  (3.P -u fuses via twol: ca+u->co)
STEMS_TR = [
    ('kʰatma', 'cl_1t', 'kʰat{T}'),   # 'take away'   (Appendix B.9)
    ('cama',   'cl_3v', 'ca'),        # 'eat'         (Appendix B.10)
    ('metma',  'cl_1t', 'met{T}'),    # 'cause/need'
    ('nopma',  'cl_1t', 'nop{T}'),    # 'touch'       (Appendix B.7)
    ('apma',   'cl_1t', 'ap{T}'),     # 'shoot at'    (cl 1-t, dict)
    ('amma',   'cl_2s', 'am{S}'),     # 'shoot'       (cl 2-s, dict)
]
STEMS_ITR = [
    ('konma',  'cl_3l', 'ko{L}'),     # 'walk'        (Appendix B.2)
    ('tama',   'cl_3v', 'ta'),        # 'come'        (Appendix B.4)
    ('metma',  'cl_1t', 'met{T}'),    # 'need' (intr, B.5)
    ('bittma', 'cl_1t', 'bit{T}'),    # 'walk/go' (cl 1-t intr, dict bitma)
]

TENSES = ['npst', 'pst', 'imp']
POLS = ['aff', 'neg']


def gen_rows(grid, kind):
    rows = []
    for scen in grid:
        for tense in TENSES:
            for pol in POLS:
                built = G.build_underlying(scen, kind, tense, pol)
                if built is None:
                    continue
                col1, col2, tags = built
                rows.append((col1, col2, tags))
    return rows


MODEL_LEMMAS = ({lm for lm, _, _ in STEMS_TR} |
                {lm for lm, _, _ in STEMS_ITR})


def merge_stems(model_stems, tsv_entries):
    """Merge the gold-critical hardcoded model verbs with the full TSV-loaded
    verbs.  Model verbs are emitted first with their verified stems; a flagged
    (best-guess) TSV entry is dropped when its lemma is already a model verb so
    the gold paradigm cells keep generating from the correct stem.

    Returns (lexd_lines, flagged_entries) where flagged_entries are
    (lemma, conj_class, class_tag) tuples for the best-guess sidecar."""
    lines, seen, flagged = [], set(), []
    for lemma, cls, under in model_stems:
        seen.add((lemma, cls, under))
        lines.append('%s<v><%s>:%s' % (lemma, cls, under))
    for lemma, tag, under, is_flagged, conj in tsv_entries:
        if is_flagged and lemma in MODEL_LEMMAS:
            continue  # protect gold model verbs from a wrong best-guess class
        key = (lemma, tag, under)
        if key in seen:
            continue
        seen.add(key)
        if is_flagged:
            # <guess> tag = visible best-guess flag, surfaced in every analysis
            lines.append('%s<v><%s><guess>:%s' % (lemma, tag, under))
            flagged.append((lemma, conj, tag))
        else:
            lines.append('%s<v><%s>:%s' % (lemma, tag, under))
    return lines, flagged


def fmt_stem(name, lines):
    return '\n'.join(['LEXICON %s' % name] + lines)


def fmt_nominal(name, entries):
    out = ['LEXICON %s' % name]
    bad = ':<>{}# \t'
    for hw, tag in entries:
        if any(ch in hw for ch in bad):
            continue  # skip headwords with lexd-special characters
        out.append('%s<%s>:%s' % (hw, tag, hw))
    return '\n'.join(out)


def fmt_big_nominal(name, entries):
    """BigLex nominal roots: open-class roots from the large Winter dictionary.
    Every entry carries a visible <big> provenance tag so it stays distinct from
    the gold/mined nominals in every analysis it produces."""
    out = ['LEXICON %s' % name]
    bad = ':<>{}# \t'
    skipped = 0
    for hw, tag in entries:
        if any(ch in hw for ch in bad) or not hw:
            skipped += 1
            continue
        out.append('%s<%s><big>:%s' % (hw, tag, hw))
    return '\n'.join(out), skipped


# ---------------------------------------------------------------------------
# NOMINAL INFLECTION  (Doornenbal 2009 §3.2-§3.4) — stem-independent
# continuation classes that inflect every NOUN root (gold + biglex).  The verb
# agreement grid (bap_grid.py) and the verb twol are NOT touched; the only twol
# addition is the {Q} empty-onset symbol used by ERG/GEN/comitative, which never
# occurs in a verb form.
#
# Word template:   [poss-prefix]  ROOT  [-ci PL]  [case ( + stacked case )]
#
# Case STACKING is restricted to exactly the combinations Doornenbal attests, to
# bound overgeneration:
#   * ablative -ŋka / allative -tni subcategorise for a locative and never attach
#     to a bare root (§3.3.3-3.3.4): only LOC+ABL, LOC+ALL.
#   * GEN<->LOC stack both ways: LOC+GEN (ten-da-ʔo §3.2.4) and GEN+LOC
#     (ɨ-dʰuwa-ʔo-da §3.3.3).
#   * ERG / DAT / VIA / COM never stack.  Maximum two case morphemes.
#   * -ci (PL) precedes case (mecʰacʰa-ci-ʔo §3.2.1).
# Possessive prefixes wrap the whole word and co-occur with case (ɨ-maya-ʔa
# §3.2.3, ɨ-do-da-tni §3.2.3, ɨ-dʰuwa-ʔo-da §3.3.3).

# Doornenbal Table 3.2 / §3.4.2.  Two-column lexicon: column 1 = surface prefix,
# column 2 = possessive tag (lands right after the lemma).  The empty first row
# makes the possessor optional in every pattern line.
POSS_PREF = [
    ('',     ''),          # (no possessor)
    ('ɨŋ',   '<px1sg>'),   # 1s
    ('ancu', '<px1nse>'),  # 1d/1p exclusive
    ('an',   '<px1nsi>'),  # 1d/1p inclusive
    ('am',   '<px2sg>'),   # 2s
    ('amcu', '<px2du>'),   # 2d
    ('amnu', '<px2pl>'),   # 2p
    ('ɨ',    '<px3sg>'),   # 3s
    ('ɨcu',  '<px3ns>'),   # 3ns
]

# case lexicons:  name -> [(analysis_tag, surface), ...].  {Q} = empty onset
# (twol: ʔ after a vowel, deletes after a consonant): ERG -ʔa~-a, GEN -ʔo~-o,
# comitatives -ʔenan/-ʔeda~-enan/-eda.
NOM_CASE = {
    'CaseErg':    [('<erg>', '>{Q}a')],                       # §3.2.2 ERG/INSTR
    'CaseGen':    [('<gen>', '>{Q}o')],                       # §3.2.4 GEN
    'CaseDat':    [('<dat>', '>lai')],                        # §3.2.3 DAT (Nep.)
    'CaseVia':    [('<via>', '>lama')],                       # §3.3.3 VIA
    'CaseCom':    [('<com>',      '>nin'),                    # §3.3.5 comitatives
                   ('<com><ass>', '>{Q}enan'),
                   ('<com><loc>', '>{Q}eda')],
    'CaseLoc':    [('<loc>',      '>da'),                     # §3.3.1 altitudinal
                   ('<loc><hi>',  '>du'),
                   ('<loc><lo>',  '>yu'),
                   ('<loc><lev>', '>ya')],
    'CaseAblAll': [('<abl>', '>ŋka'),                         # §3.3.3 ABL (loc+)
                   ('<all>', '>tni')],                        # §3.3.4 ALL (loc+)
}

# productive compound HEADS: curated free, >=3-char nouns that recur as the head
# (last) element in the biglex compound_parts column and are themselves
# standalone noun lemmas.  N+HEAD recognition is bounded by this tiny head set
# (overgeneration control); full attested compounds are already whole-word
# entries, so this only adds NOVEL compound recognition + inflection.
COMPOUND_HEADS = ['kʰim', 'luŋ', 'buŋ', 'lam', 'maŋ']

# the eleven explicit NomInfl pattern lines (one per licensed affix combination).
# Explicit lines, not a nested ( | )? group: lexd distributes a trailing optional
# across ALL alternatives in a group, which would over-license stacking.
NOMINFL_LINES = [
    'PossPref(1) %s PossPref(2)',
    'PossPref(1) %s PossPref(2) NomNum',
    'PossPref(1) %s PossPref(2) NomNum? CaseErg',
    'PossPref(1) %s PossPref(2) NomNum? CaseGen',
    'PossPref(1) %s PossPref(2) NomNum? CaseDat',
    'PossPref(1) %s PossPref(2) NomNum? CaseVia',
    'PossPref(1) %s PossPref(2) NomNum? CaseCom',
    'PossPref(1) %s PossPref(2) NomNum? CaseLoc',
    'PossPref(1) %s PossPref(2) NomNum? CaseLoc CaseAblAll',
    'PossPref(1) %s PossPref(2) NomNum? CaseLoc CaseGen',
    'PossPref(1) %s PossPref(2) NomNum? CaseGen CaseLoc',
]

COMPOUND_LINES = [
    '%s CompHead',
    '%s CompHead NomNum',
    '%s CompHead NomNum? CaseErg',
    '%s CompHead NomNum? CaseGen',
    '%s CompHead NomNum? CaseDat',
    '%s CompHead NomNum? CaseLoc',
]


def fmt_poss_pref():
    out = ['LEXICON PossPref(2)']
    for surf, tag in POSS_PREF:
        c1 = ':%s>' % surf if surf else ':'
        c2 = '%s:' % tag if tag else ':'
        out.append('%-11s %s' % (c1, c2))
    return '\n'.join(out)


def fmt_case_lexicons():
    out = ['LEXICON NomNum\n<pl>:>ci']
    for name in ('CaseErg', 'CaseGen', 'CaseDat', 'CaseVia', 'CaseCom',
                 'CaseLoc', 'CaseAblAll'):
        lines = ['LEXICON %s' % name]
        for tag, surf in NOM_CASE[name]:
            lines.append('%s:%s' % (tag, surf))
        out.append('\n'.join(lines))
    return '\n\n'.join(out)


def fmt_nominfl_pattern(name, rootlex):
    return '\n'.join(['PATTERN %s' % name] +
                     [ln % rootlex for ln in NOMINFL_LINES])


def fmt_compound_pattern(rootlex):
    return '\n'.join(['PATTERN NomCompound'] +
                     [ln % rootlex for ln in COMPOUND_LINES])


def fmt_comphead(nounset):
    heads = [h for h in COMPOUND_HEADS if h in nounset]
    out = ['LEXICON CompHead'] + ['+%s<n>:%s' % (h, h) for h in heads]
    return '\n'.join(out), heads


def fmt_big_vstem(name, entries):
    """BigLex verb stems: one STEM+CLASS line each, with a visible <big>
    provenance tag (and <guess> for best-guess/flagged conj classes).  They feed
    the unchanged Agr* agreement machine + non-finite morphology exactly like the
    gold model verbs, so no morphotactics change is needed."""
    out = ['LEXICON %s' % name]
    bad = ':<>{}# \t'
    skipped = 0
    for lemma, tag, under, flagged, _conj in entries:
        if any(ch in under for ch in bad if ch != ':') or not under:
            # underlying stems legitimately contain {archiphonemes}; only guard
            # against whitespace / stray '<' '>' that would break lexd.
            pass
        if (any(ch in lemma for ch in '<>:# \t') or
                any(ch in under for ch in '<>: \t#')):
            skipped += 1
            continue
        guess = '<guess>' if flagged else ''
        out.append('%s<v><%s><big>%s:%s' % (lemma, tag, guess, under))
    return '\n'.join(out), skipped


# ---- NON-FINITE verb morphology (infinitive + deverbal nominalizers) -------
# Doornenbal §5.1.1-5.1.4.  All build on the PRE-CONSONANTAL stem (the same
# archiphoneme stem the agreement machine uses); the {T}/{S}/{L}/... archi-
# phonemes correctly delete/realise via the existing twol because the suffixes
# start with a consonant (m/k/d) -> no new twol rules needed.
#   <inf>          Σ-ma          infinitive / citation form ('to X')   §5.1.4
#   <inf><pl>      Σ-ma-ci       plural (transitive) infinitive        §5.1.4
#   <pnom>         Σ-kʰa         purposive nominaliser ('place/means') §5.1.3
#   <pp>           Σ-ma-yɨŋ      passive participle ('thing X-ed')     §5.1.2
#   <ap>(+m/f/pl)  ka-Σ(-pa/ma/ci)  active participle ('one who Xs')   §5.1.1
#   <neg><inf>     man-Σ-da-ma   negative infinitive ('not to X')      §5.1.4
# ASPECT / CONVERB stem-attached forms (Doornenbal §5.1.6, §7.5, §8.4.2).  All
# four suffixes are consonant/glide-initial (y/s/k/n), so the {T}/{S}/{L}/...
# stem augments delete before them exactly as they do before the infinitive -ma —
# no new twol rule is needed and the agreement grid (bap_grid.py) is untouched.
#   <prog>        Σ-yaŋ      progressive aspect  (-yaŋ ~ -ŋ, §7691)        PROG
#   <cvb><sim>    Σ-sa       simultaneous converb 'while X-ing' (§5.1.6)   SIM
#   <cvb><seq>    Σ-ki       sequential converb 'after X-ing' (§8.4.2)     SEQ
#   <cvb><cond>   Σ-nalo     conditional/causal converb 'when/if/because'  COND
ASPECT_CVB = [
    ('<prog>',       '>yaŋ'),
    ('<cvb><sim>',   '>sa'),
    ('<cvb><seq>',   '>ki'),
    ('<cvb><cond>',  '>nalo'),
]
NFIN_TR = [
    ('<inf>',        '>ma'),
    ('<inf><pl>',    '>ma>ci'),
    ('<pnom>',       '>kʰa'),
    ('<pp>',         '>ma>yɨŋ'),
] + ASPECT_CVB
NFIN_ITR = [
    ('<inf>',        '>ma'),
    ('<pnom>',       '>kʰa'),
    ('<pp>',         '>ma>yɨŋ'),
] + ASPECT_CVB
AP_SUF = [
    ('<ap>',       ''),
    ('<ap><m>',    '>pa'),
    ('<ap><f>',    '>ma'),
    ('<ap><pl>',   '>ci'),
]


def fmt_suffix(name, rows):
    out = ['LEXICON %s' % name]
    for tags, surf in rows:
        out.append('%s:%s' % (tags, surf))
    return '\n'.join(out)


def fmt_agr(name, rows):
    out = ['LEXICON %s(2)' % name]
    for col1, col2, tags in rows:
        # column 1: pre-stem prefix region (analysis empty, surface only)
        c1 = (':%s' % col1) if col1 else ':'
        # column 2: analysis = tags, surface = suffix region
        c2 = '%s:%s' % (tags, col2)
        out.append('%-12s %s' % (c1, c2))
    return '\n'.join(out)


MINED = os.path.join(HERE, 'bap_mined.tsv')


def load_mined():
    """Read the SEPARATE corpus-mined lexicon (bap_mined.tsv) if present.
    Columns: lemma  pos_tag  surface  kind  confidence  gloss
      kind = 'root'  -> uninflected MinedRoot entry (lemma<pos>:surface)
      kind = 'vinf'  -> verb-infinitive MinedVInf entry (lemma<v><inf>:surface)
    Returns (root_lines, vinf_lines, stats).  Empty if the file is absent so the
    first build pass (which GENERATES the unknowns the miner reads) still works.
    """
    roots, vinfs = [], []
    stats = {'root': 0, 'vinf': 0, 'by_pos': {}}
    if not os.path.exists(MINED):
        return roots, vinfs, stats
    bad = ':<>{}# \t'
    with open(MINED, encoding='utf-8') as f:
        header = f.readline()
        for line in f:
            line = line.rstrip('\n')
            if not line or line.startswith('#'):
                continue
            parts = line.split('\t')
            if len(parts) < 4:
                continue
            lemma, pos, surf, kind = parts[0], parts[1], parts[2], parts[3]
            if any(ch in surf for ch in bad) or not surf:
                continue
            if kind == 'vinf':
                vinfs.append('%s<v><%s><inf><mined>:%s' % (lemma, pos, surf))
                stats['vinf'] += 1
            else:
                roots.append('%s<%s><mined>:%s' % (lemma, pos, surf))
                stats['root'] += 1
                stats['by_pos'][pos] = stats['by_pos'].get(pos, 0) + 1
    return roots, vinfs, stats


def main():
    tr = gen_rows(G.TRANS, 'tr')
    itr = gen_rows(G.INTR, 'intr')

    # ---- LEXICAL SCALE-UP: load the full lexicon from the external sources ---
    tr_tsv, itr_tsv, vstats = L.load_verbs()
    noms, nstats = L.load_nominals()
    closed, cstats = L.load_closed_class()
    mined_roots, mined_vinf, mstats = load_mined()
    vtr_lines, flag_tr = merge_stems(STEMS_TR, tr_tsv)
    vitr_lines, flag_itr = merge_stems(STEMS_ITR, itr_tsv)
    flagged = flag_tr + flag_itr

    # ---- LARGE WINTER-DICTIONARY lexicon -> SEPARATE lexd lexicons ----------
    big_tr, big_itr, big_vstats = L.load_biglex_verbs()
    big_noms, big_nstats = L.load_biglex_nominals()
    big_vtr_lines, big_vtr_skip = fmt_big_vstem('BigLexVerbTr', big_tr)
    big_vitr_lines, big_vitr_skip = fmt_big_vstem('BigLexVerbItr', big_itr)
    big_flag = [(lemma, conj, tag) for lemma, tag, _u, fl, conj in big_tr + big_itr
                if fl]

    # ---- NOMINAL INFLECTION: route NOUN roots (gold <n> + biglex <n>) through
    #      the case/number/possessive machine; adj/adv/pro stay bare in NomRootX.
    #      The bare noun is still produced (NomInfl line 1, all affixes empty), so
    #      nothing is lost and there is no duplicate-path explosion.
    noms_n = [(hw, tag) for hw, tag in noms if tag == 'n']
    noms_x = [(hw, tag) for hw, tag in noms if tag != 'n']
    nomrootn_block = fmt_nominal('NomRootN', noms_n)
    nomrootx_block = fmt_nominal('NomRootX', noms_x)
    bigrootn_block, big_nom_skip = fmt_big_nominal('BigRootN', big_noms)
    nounset = {hw for hw, _ in noms_n} | {hw for hw, _ in big_noms}
    comphead_block, comp_heads = fmt_comphead(nounset)
    poss_block = fmt_poss_pref()
    case_block = fmt_case_lexicons()

    o = []
    o.append('# Bantawa — PRODUCTIVE transducer (auto-generated by bap_build.py).')
    o.append('# Verbs: gold model verbs + full lexicon scaled from '
             'bantawa_stems.tsv (one STEM+CLASS line each; the stem-independent')
    o.append('# agreement machine in LEXICON Agr* inflects them across the whole '
             'paradigm).  Nominals: open-class roots from the bap dict.')
    o.append('# Best-guess (unknown/irregular) verbs carry a <guess> tag; see '
             'apertium-bap.bap.flagged.txt.')
    o.append('')
    o.append('PATTERNS')
    o.append('Verb')
    o.append('VerbNonFin')
    o.append('Nominal')
    if noms_n:
        o.append('NomInflGold')
    o.append('ClosedRoot')
    if big_tr or big_itr:
        o.append('BigLexVerb')
        o.append('BigLexVerbNonFin')
    if big_noms:
        o.append('NomInflBig')
    if comp_heads and noms_n:
        o.append('NomCompound')
    if mined_roots:
        o.append('MinedNom')
    if mined_vinf:
        o.append('MinedVerbInf')
    o.append('')
    o.append('PATTERN Verb')
    o.append('AgrTr(1)  VStemTr  AgrTr(2)')
    o.append('AgrItr(1) VStemItr AgrItr(2)')
    o.append('')
    # non-finite verb forms: infinitive + deverbal nominalizers (§5.1)
    o.append('PATTERN VerbNonFin')
    o.append('VStemTr  NFinTr')
    o.append('VStemItr NFinItr')
    o.append('APref VStemTr  APsuf')
    o.append('APref VStemItr APsuf')
    o.append('NegInfPref VStemTr  NegInfSuf')
    o.append('NegInfPref VStemItr NegInfSuf')
    o.append('')
    # bare non-noun open class (adj/adv/pro); nouns are inflected below
    o.append('PATTERN Nominal')
    o.append('NomRootX')
    o.append('')
    # NOMINAL INFLECTION over gold noun roots (case/number/possessive, §3.2-3.4)
    if noms_n:
        o.append(fmt_nominfl_pattern('NomInflGold', 'NomRootN'))
        o.append('')
    o.append('PATTERN ClosedRoot')
    o.append('ClosedR')
    # ---- big Winter-dictionary verbs: SAME unchanged Agr* machine + non-finite
    #      morphology, but a SEPARATE stem lexicon (BigLexVerb{Tr,Itr}) ----
    if big_tr or big_itr:
        o.append('')
        o.append('PATTERN BigLexVerb')
        o.append('AgrTr(1)  BigLexVerbTr  AgrTr(2)')
        o.append('AgrItr(1) BigLexVerbItr AgrItr(2)')
        o.append('')
        o.append('PATTERN BigLexVerbNonFin')
        o.append('BigLexVerbTr  NFinTr')
        o.append('BigLexVerbItr NFinItr')
        o.append('APref BigLexVerbTr  APsuf')
        o.append('APref BigLexVerbItr APsuf')
        o.append('NegInfPref BigLexVerbTr  NegInfSuf')
        o.append('NegInfPref BigLexVerbItr NegInfSuf')
    # NOMINAL INFLECTION over biglex noun roots (same shared affix machine)
    if big_noms:
        o.append('')
        o.append(fmt_nominfl_pattern('NomInflBig', 'BigRootN'))
    # productive N+HEAD compounds (gold noun modifier + curated free head),
    # inflectable; bounded by the curated head set (overgeneration control)
    if comp_heads and noms_n:
        o.append('')
        o.append(fmt_compound_pattern('NomRootN'))
    if mined_roots:
        o.append('')
        o.append('PATTERN MinedNom')
        o.append('MinedRoot')
    if mined_vinf:
        o.append('')
        o.append('PATTERN MinedVerbInf')
        o.append('MinedVInf')
    o.append('')
    o.append(fmt_stem('VStemTr', vtr_lines))
    o.append('')
    o.append(fmt_stem('VStemItr', vitr_lines))
    o.append('')
    o.append(nomrootx_block)
    o.append('')
    o.append(nomrootn_block)
    o.append('')
    # shared nominal-inflection affix machine (possessive / number / case)
    o.append(poss_block)
    o.append('')
    o.append(case_block)
    o.append('')
    if comp_heads and noms_n:
        o.append(comphead_block)
        o.append('')
    o.append(fmt_nominal('ClosedR', closed))
    o.append('')
    o.append(fmt_agr('AgrTr', tr))
    o.append('')
    o.append(fmt_agr('AgrItr', itr))
    o.append('')
    # ---- non-finite suffix / prefix lexicons (item 1) ----
    o.append(fmt_suffix('NFinTr', NFIN_TR))
    o.append('')
    o.append(fmt_suffix('NFinItr', NFIN_ITR))
    o.append('')
    o.append('LEXICON APref\n:ka>')
    o.append('')
    o.append(fmt_suffix('APsuf', AP_SUF))
    o.append('')
    o.append('LEXICON NegInfPref\n:man>')
    o.append('')
    o.append('LEXICON NegInfSuf\n<neg><inf>:>da>ma')
    o.append('')
    if big_tr or big_itr:
        o.append(big_vtr_lines)
        o.append('')
        o.append(big_vitr_lines)
        o.append('')
    if big_noms:
        o.append(bigrootn_block)
        o.append('')
    if mined_roots:
        o.append('LEXICON MinedRoot\n' + '\n'.join(mined_roots))
        o.append('')
    if mined_vinf:
        o.append('LEXICON MinedVInf\n' + '\n'.join(mined_vinf))
        o.append('')
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(o))

    with open(FLAGGED_OUT, 'w', encoding='utf-8') as f:
        f.write('# Best-guess verbs (unknown/irregular conj_class). '
                'lemma\tconj_class\tassigned_tag\n')
        for lemma, conj, tag in flagged:
            f.write('%s\t%s\t%s\n' % (lemma, conj, tag))
        f.write('# --- BigLex best-guess verbs (<big><guess>) ---\n')
        for lemma, conj, tag in big_flag:
            f.write('%s\t%s\t%s\n' % (lemma, conj or '(empty)', tag))

    print('wrote %s' % OUT)
    print('  Agr rows         : %d Tr + %d Itr' % (len(tr), len(itr)))
    print('  VStem lines       : %d Tr + %d Itr = %d'
          % (len(vtr_lines), len(vitr_lines), len(vtr_lines) + len(vitr_lines)))
    print('  verbs from TSV    : %d (classified=%d unknown=%d irregular=%d '
          'flagged kept=%d dupes=%d)'
          % (vstats['tr'] + vstats['itr'], vstats['classified'],
             vstats['unknown'], vstats['irregular'], len(flagged),
             vstats['dupes']))
    print('  nominal roots     : %d %s' % (nstats['rows'], nstats['by_pos']))
    print('  INFLECTED nouns   : %d gold <n> + %d biglex <n> = %d inflectable '
          '(adj/adv/pro bare=%d); %d pattern lines; px=%d case-lex=7'
          % (len(noms_n), big_nstats['rows'], len(noms_n) + big_nstats['rows'],
             len(noms_x), len(NOMINFL_LINES), len(POSS_PREF)))
    print('  compound heads    : %d %s' % (len(comp_heads), comp_heads))
    print('  closed-class roots: %d %s' % (cstats['rows'], cstats['by_pos']))
    print('  non-finite cells  : %d Tr + %d Itr suffixes + AP(%d) + neg-inf(1)'
          % (len(NFIN_TR), len(NFIN_ITR), len(AP_SUF)))
    print('  mined lexicon     : %d roots %s + %d verb-infinitives'
          % (mstats['root'], mstats['by_pos'], mstats['vinf']))
    print('  BIGLEX verbs      : %d tr + %d itr = %d (classified=%d flagged=%d '
          'irregular=%d dupes=%d skip=%d) %s'
          % (big_vstats['tr'], big_vstats['itr'],
             big_vstats['tr'] + big_vstats['itr'], big_vstats['classified'],
             big_vstats['flagged'], big_vstats['irregular'], big_vstats['dupes'],
             big_vtr_skip + big_vitr_skip, big_vstats['by_tag']))
    print('  BIGLEX nominals   : %d %s (dupes=%d skip=%d)'
          % (big_nstats['rows'], big_nstats['by_pos'], big_nstats['dupes'],
             big_nom_skip))
    print('  flagged sidecar   : %s' % FLAGGED_OUT)


if __name__ == '__main__':
    main()
