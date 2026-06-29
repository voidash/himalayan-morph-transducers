#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bap_relaxed.py — RELAXED-analysis passes + a phonotactic GUESSER layered on top
of the STRICT Bantawa analyzer (apertium-bap.bap.morf.hfst).

NONE of this touches the strict FST: every relaxation is a Python pass that
*wraps* the strict analyzer (or, for the guesser, is pure-Python). The strict
analyzer therefore stays clean and the 16-illicit / 28-garbage audit is
unaffected. Each pass is SEPARATE and each tags its own readings:

  PASS 1  /ɨ RESTORATION   +Orth/RestoredI
          /ɨ is orthographically invisible in Devanagari (Doornenbal §2.4.2),
          surfacing as a/u/i. For a token with no strict analysis, replace up
          to k<=2 of its a/u/i NUCLEI with ɨ (bounded, cache, cap 16 cands),
          re-run strict, keep readings as +Orth/RestoredI.

  PASS 2  DIALECT ALTERNANT +Dial/Hom
          The CDC textbook is partly Homtāṅ dialect: 2nd-person agent prefix
          is ɨ- where central Sindrāṅ uses tɨ-. For an ɨ-initial token with no
          strict (or /ɨ) analysis, substitute the leading ɨ- -> tɨ-, re-run
          strict(+/ɨ), and keep ONLY the 2nd-person readings (<A_2*>/<S_2*>),
          re-tagged +Dial/Hom. Central analyzer is never polluted.

  PASS 3  GUESSER           +Guess   (SEPARATE analyser variant)
          Weighted open-class fallback. A token is accepted iff it is a
          phonotactically-valid Bantawa word (onsets/codas/nuclei attested in
          the lexicon; no exact full reduplication). Recognized affixes
          (agreement prefixes, nominalizers) are peeled when present so the
          guess carries morphological structure; the highest-affix-support
          segmentation wins. Bare phonotactic stems are accepted as open class.

Phonotactics are DERIVED EMPIRICALLY (scratch_phono.py) from 3565 lexicon IPA
forms (dict headwords + verb stems): attested initial onsets, final codas,
nuclei. Nothing is assumed.
"""

import os
import re
import subprocess
import sys
import itertools
import functools

HERE = os.path.dirname(os.path.abspath(__file__))
MORF = os.path.join(HERE, 'apertium-bap.bap.morf.hfst')

# ===========================================================================
# strict analyzer interface (batched)
# ===========================================================================
def strict_lookup(ipa_list, morf=MORF):
    """Batch hfst-lookup. Return dict ipa -> list[analysis] ([] = +? unknown)."""
    if not ipa_list:
        return {}
    query = '\n'.join(ipa_list) + '\n'
    res = subprocess.run(['hfst-lookup', '-q', morf], input=query,
                         capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError('hfst-lookup failed: %s' % res.stderr)
    out = {}
    for line in res.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split('\t')
        if len(parts) < 2:
            continue
        inp, ana = parts[0], parts[1]
        if ana.endswith('+?'):
            out.setdefault(inp, [])
        else:
            out.setdefault(inp, []).append(ana)
    return out


# ===========================================================================
# PASS 1 — /ɨ restoration candidate generation
# ===========================================================================
RESTORE_FROM = ('a', 'u', 'i')   # written vowels that may mask an underlying /ɨ
MAX_K = 2
MAX_CANDS = 16


@functools.lru_cache(maxsize=None)
def i_restore_candidates(ipa):
    """Bounded set of /ɨ-restoration candidates for one IPA token.
    Replace up to MAX_K of the a/u/i NUCLEUS characters with ɨ. k=1 before k=2,
    left-to-right; capped at MAX_CANDS. Returns a tuple (cached)."""
    pos = [i for i, ch in enumerate(ipa) if ch in RESTORE_FROM]
    if not pos:
        return ()
    cands = []
    seen = set()
    for k in range(1, MAX_K + 1):
        for combo in itertools.combinations(pos, k):
            chars = list(ipa)
            for j in combo:
                chars[j] = 'ɨ'
            c = ''.join(chars)
            if c != ipa and c not in seen:
                seen.add(c)
                cands.append(c)
                if len(cands) >= MAX_CANDS:
                    return tuple(cands)
    return tuple(cands)


# ===========================================================================
# PASS 2 — dialect alternant (Homtāṅ ɨ- = central tɨ-, 2nd person)
# ===========================================================================
# /ɨ is orthographically invisible (Doornenbal §2.4.2): the Homtāṅ 2nd-person
# prefix ɨ- is WRITTEN with a/i/u (proposed a-/u-with-low-dot), so it reaches the
# pipeline as an a/i/u-initial token, never as a literal ɨ. The central-Sindrāṅ
# equivalent replaces that leading written vowel (the masked ɨ-) with tɨ-.
DIAL_LEADING = ('a', 'i', 'u', 'ɨ')


def dialect_central_form(ipa):
    """Central-Sindrāṅ candidate for a Homtāṅ 2nd-person form: drop the leading
    written reflex of ɨ- (a/i/u/ɨ) and prepend tɨ-. None if not so-initial."""
    if len(ipa) > 1 and ipa[0] in DIAL_LEADING:
        return 'tɨ' + ipa[1:]
    return None


def is_second_person(analysis):
    return ('<A_2' in analysis) or ('<S_2' in analysis)


# ===========================================================================
# PASS 3 — ORTHOGRAPHIC TAIL  (schwa /ə/, glottal /ʔ/, retroflex loans)
# ===========================================================================
# PASS 1 restores the high-central /ɨ/. THREE further Deva->IPA lossy collapses
# remain (deva2ipa docstring §2.4), each invisible in the orthography:
#   * §2.4.2 inherent short /a/ is realised [ə] (Doornenbal writes 'ə' in ~50
#     loans). Devanagari cannot mark it -> candidate: replace written 'a' -> ə.
#   * §2.1.3 the glottal stop /ʔ/ is a coda / syllable-boundary allophone and is
#     NEVER written -> candidate: insert ʔ after a vowel (the only legal slot).
#   * §2.4.1 retroflex /ʈ ɖ ɳ/ occur only in Nepali loans but are written with
#     the SAME letters the eastern textbook uses for native dentals, so the
#     forward map collapses them to t/d/n -> candidate: dental t/d/n -> ʈ/ɖ/ɳ
#     (optionally composed with the schwa map: loans such as bəɖa need both).
# Every candidate is BOUNDED (<= ORTH_MAX_K edits, <= ORTH_CAP per shape) and is
# re-run through the STRICT FST; surviving readings are kept as TAGGED relaxed
# readings (+Orth/Schwa / +Orth/Glottal / +Orth/Retro). The strict FST is never
# touched, so the strict audit is unaffected — exactly like PASS 1/2.
ORTH_MAX_K = 2
ORTH_CAP = 16
RETROFLEXION = {'t': 'ʈ', 'd': 'ɖ', 'n': 'ɳ'}


def _bounded_substitutions(ipa, positions, repl_of):
    """Replace up to ORTH_MAX_K of `positions` in `ipa` using repl_of(char).
    k=1 before k=2, left-to-right, capped at ORTH_CAP. Returns a tuple."""
    if not positions:
        return ()
    out, seen = [], set()
    for k in range(1, ORTH_MAX_K + 1):
        for combo in itertools.combinations(positions, k):
            chars = list(ipa)
            for j in combo:
                chars[j] = repl_of(ipa[j])
            c = ''.join(chars)
            if c != ipa and c not in seen:
                seen.add(c)
                out.append(c)
                if len(out) >= ORTH_CAP:
                    return tuple(out)
    return tuple(out)


@functools.lru_cache(maxsize=None)
def schwa_candidates(ipa):
    """Written 'a' may mask /ə/ (loan schwa). Replace up to k 'a' -> ə."""
    pos = [i for i, ch in enumerate(ipa) if ch == 'a']
    return _bounded_substitutions(ipa, pos, lambda _ch: 'ə')


@functools.lru_cache(maxsize=None)
def glottal_candidates(ipa):
    """/ʔ/ is unwritten and only legal as a coda after a vowel. Insert a single
    ʔ after each vowel (one at a time), capped at ORTH_CAP."""
    out, seen = [], set()
    for i, ch in enumerate(ipa):
        if ch in VCHARS:
            c = ipa[:i + 1] + 'ʔ' + ipa[i + 1:]
            if c not in seen:
                seen.add(c)
                out.append(c)
                if len(out) >= ORTH_CAP:
                    break
    return tuple(out)


@functools.lru_cache(maxsize=None)
def retroflex_candidates(ipa):
    """Dental t/d/n may mask loan retroflex ʈ/ɖ/ɳ. Replace up to k dentals;
    also compose each with the schwa map (loans like bəɖa need both)."""
    pos = [i for i, ch in enumerate(ipa) if ch in RETROFLEXION]
    base = list(_bounded_substitutions(ipa, pos, lambda ch: RETROFLEXION[ch]))
    out, seen = [], set(base)
    out.extend(base)
    # retroflex + schwa composition (bounded): apply schwa over each retroflex
    for r in base:
        for c in schwa_candidates(r):
            if c not in seen:
                seen.add(c)
                out.append(c)
                if len(out) >= ORTH_CAP:
                    return tuple(out)
    return tuple(out)


ORTH_PASSES = (
    ('+Orth/Schwa', schwa_candidates),
    ('+Orth/Glottal', glottal_candidates),
    ('+Orth/Retro', retroflex_candidates),
)


# ===========================================================================
# PASS 4 — phonotactic GUESSER
# ===========================================================================
ASP = 'ʰ'
TILDE = '̃'
CCHARS = set('ptkbdgcjmnŋshwyrlʔʈɖɳ')
VCHARS = set('aeiouɨə')

# Attested phonotactics (scratch_phono.py over 3565 lexicon forms).
ATTESTED_ONSETS = {
    (), ('s',), ('cʰ',), ('h',), ('l',), ('kʰ',), ('k',), ('p',), ('c',),
    ('m',), ('t',), ('d',), ('b',), ('y',), ('n',), ('tʰ',), ('r',), ('pʰ',),
    ('dʰ',), ('bʰ',), ('w',), ('ŋ',), ('g',), ('jʰ',), ('j',), ('ʈʰ',),
    ('ʈ',), ('ɖ',),
    # attested C+glide onset clusters
    ('h', 'y'), ('c', 'y'), ('cʰ', 'y'), ('h', 'w'), ('b', 'w'), ('d', 'y'),
    ('m', 'w'), ('s', 'y'),
}
ATTESTED_CODAS = {
    (), ('ŋ',), ('k',), ('n',), ('m',), ('t',), ('p',), ('l',),
}
NUCLEI = VCHARS


def ipa_units(s):
    """Split into ('C',base)/('V',base)/('X',ch) units. ʔ counts as C."""
    out = []
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if ch in VCHARS:
            i += 1
            while i < n and s[i] == TILDE:
                i += 1
            out.append(('V', ch))
        elif ch in CCHARS:
            base = ch
            if i + 1 < n and s[i + 1] == ASP:
                base += ASP
                i += 1
            i += 1
            out.append(('C', base))
        else:
            out.append(('X', ch))
            i += 1
    return out


def _is_full_reduplication(s):
    """True if s is exactly part*2 or part*3 (AA / AAA): a strong garbage
    signal for an unknown monomorphemic stem."""
    n = len(s)
    for rep in (2, 3, 4):
        if n % rep == 0:
            part = s[: n // rep]
            if part and part * rep == s:
                return True
    return False


def valid_stem(s):
    """Phonotactically valid Bantawa word: syllabified with maximal onset, every
    onset/coda/nucleus attested; >=1 syllable; <=4 syllables; not a full
    reduplication; no non-IPA chars."""
    if not s:
        return False
    if _is_full_reduplication(s):
        return False
    us = ipa_units(s)
    if any(k == 'X' for k, _ in us):
        return False
    # vowel (nucleus) positions
    vpos = [idx for idx, (k, _) in enumerate(us) if k == 'V']
    if not vpos or len(vpos) > 4:
        return False
    # leading consonants = onset of first syllable
    first_v = vpos[0]
    onset0 = tuple(b for k, b in us[:first_v])
    if onset0 not in ATTESTED_ONSETS:
        return False
    # split each inter-vowel consonant run with maximal (longest) valid onset
    for a, b in zip(vpos, vpos[1:]):
        cons = [bb for k, bb in us[a + 1:b]]
        if not _split_valid(cons):
            return False
    # trailing consonants = coda of last syllable
    coda_last = tuple(b for k, b in us[vpos[-1] + 1:])
    if coda_last not in ATTESTED_CODAS:
        return False
    return True


def _split_valid(cons):
    """A run of consonants between two nuclei = coda(prev)+onset(next). Try every
    split; accept iff some split has coda in ATTESTED_CODAS and onset in
    ATTESTED_ONSETS (prefer maximal onset)."""
    n = len(cons)
    for cut in range(0, n + 1):          # cut = #consonants in the coda
        coda = tuple(cons[:cut])
        onset = tuple(cons[cut:])
        if coda in ATTESTED_CODAS and onset in ATTESTED_ONSETS:
            return True
    return False


# Recognized affixes (provenance: bap_grid surface prefixes apfx/npfx +
# man-/ka- nonfinite prefixes; nominalizer / number / common agreement
# suffixes). Used to give a guess morphological structure; longest-first.
GUESS_PREFIXES = ['man', 'mɨ', 'nɨ', 'tɨ', 'ka', 'ɨ']
GUESS_SUFFIXES = ['mayɨŋ', 'minin', 'maci', 'cɨŋ', 'kʰa', 'nin', 'ci', 'ma',
                  'na', 'um', 'in', 'ka', 'ŋa', 'u', 'm', 'n']


def guess(ipa):
    """Phonotactic open-class guess. Returns list of +Guess analysis strings
    (highest affix-support segmentation(s)); [] if not phonotactically valid."""
    # token-level garbage guard: an exact full reduplication (AA/AAA/AAAA) is a
    # strong non-word signal. Check the WHOLE token first so affix-stripping
    # cannot evade it (e.g. womwomwom -[-m]-> womwomwo).
    if _is_full_reduplication(ipa):
        return []
    best = []
    best_support = -1
    for pre in [''] + GUESS_PREFIXES:
        if pre and not ipa.startswith(pre):
            continue
        rest = ipa[len(pre):]
        for suf in [''] + GUESS_SUFFIXES:
            if suf and not rest.endswith(suf):
                continue
            stem = rest[: len(rest) - len(suf)] if suf else rest
            if not valid_stem(stem):
                continue
            support = len(pre) + len(suf)
            tags = []
            if pre:
                tags.append('+Pfx/%s' % pre)
            tags.append('<unk>')
            if suf:
                tags.append('+Sfx/%s' % suf)
            ana = '*%s%s+Guess' % (stem, ''.join(tags))
            if support > best_support:
                best_support = support
                best = [ana]
            elif support == best_support:
                best.append(ana)
    # dedupe preserving order
    seen, out = set(), []
    for a in best:
        if a not in seen:
            seen.add(a)
            out.append(a)
    return out


# ===========================================================================
# combined layered analysis for a SET of types (token-frequency agnostic)
# ===========================================================================
def analyze_layers(types, morf=MORF):
    """Run all passes over a list of distinct IPA types. Returns dict:
       ipa -> {'strict':[...], 'i':[...], 'dial':[...], 'orth':[...], 'guess':[...]}
    where each list holds the analyses CONTRIBUTED BY THAT PASS (a pass only
    fires when all earlier passes left the token unknown)."""
    res = {ip: {'strict': [], 'i': [], 'dial': [], 'orth': [], 'guess': []}
           for ip in types}

    # ---- PASS 0: strict ----
    strict = strict_lookup(types, morf)
    unknown = []
    for ip in types:
        a = strict.get(ip, [])
        if a:
            res[ip]['strict'] = a
        else:
            unknown.append(ip)

    # ---- PASS 1: /ɨ restoration (batch all candidates) ----
    cand_map = {ip: i_restore_candidates(ip) for ip in unknown}
    all_cands = sorted({c for cs in cand_map.values() for c in cs})
    cand_res = strict_lookup(all_cands, morf)
    still_unknown = []
    for ip in unknown:
        readings = []
        for c in cand_map[ip]:
            for a in cand_res.get(c, []):
                readings.append('%s+Orth/RestoredI' % a)
        if readings:
            res[ip]['i'] = readings
        else:
            still_unknown.append(ip)

    # ---- PASS 2: dialect alternant (Homtāṅ ɨ- = central tɨ-) ----
    # central form + its /ɨ candidates, all batched
    dial_src = {}        # ip -> list of central candidate strings to look up
    for ip in still_unknown:
        cf = dialect_central_form(ip)
        if cf is None:
            continue
        cands = [cf] + list(i_restore_candidates(cf))
        dial_src[ip] = cands
    dial_all = sorted({c for cs in dial_src.values() for c in cs})
    dial_res = strict_lookup(dial_all, morf)
    still2 = []
    for ip in still_unknown:
        readings = []
        cands = dial_src.get(ip, [])
        for c in cands:
            for a in dial_res.get(c, []):
                # exclude best-guess (flagged) verbs: those readings are
                # themselves uncertain, so layering dialect on top would
                # compound two heuristics. Keep only confirmed-lexicon 2nd-person
                # forms.
                if is_second_person(a) and '<guess>' not in a:
                    tag = '+Dial/Hom'
                    if c != cands[0]:
                        tag += '+Orth/RestoredI'
                    readings.append('%s%s' % (a, tag))
        if readings:
            res[ip]['dial'] = readings
        else:
            still2.append(ip)

    # ---- PASS 3: orthographic tail (schwa / glottal / retroflex), batched ----
    # Build one flat candidate list across all three shapes, look it up once,
    # then attribute every surviving reading to its shape tag.
    orth_src = {}        # ip -> list of (candidate, tag)
    for ip in still2:
        cands = []
        for tag, gen in ORTH_PASSES:
            for c in gen(ip):
                cands.append((c, tag))
        if cands:
            orth_src[ip] = cands
    orth_all = sorted({c for cs in orth_src.values() for c, _ in cs})
    orth_res = strict_lookup(orth_all, morf)
    still3 = []
    for ip in still2:
        readings, seen = [], set()
        for c, tag in orth_src.get(ip, []):
            for a in orth_res.get(c, []):
                r = '%s%s' % (a, tag)
                if r not in seen:
                    seen.add(r)
                    readings.append(r)
        if readings:
            res[ip]['orth'] = readings
        else:
            still3.append(ip)

    # ---- PASS 4: guesser ----
    for ip in still3:
        g = guess(ip)
        if g:
            res[ip]['guess'] = g

    return res


if __name__ == '__main__':
    # quick self-test on a handful of forms
    demo = ['kʰatna', 'ɨkʰattu', 'tɨkʰattu', 'ŋapʰuŋ', 'mraŋ', 'pprat',
            'nɨnɨnɨ', 'kʰatkʰatkʰat', 'nalo', 'tayakʰim', 'cʰaptanum',
            'kʰosaa', 'mosaa', 'andolan']
    r = analyze_layers(demo)
    for ip in demo:
        print(ip)
        for k in ('strict', 'i', 'dial', 'orth', 'guess'):
            if r[ip][k]:
                print('   [%s] %s' % (k, r[ip][k]))
