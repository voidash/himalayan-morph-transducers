#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dhi_relaxed.py — RELAXED orthographic-restoration passes + a phonotactic GUESSER
layered on top of the STRICT Dhimal analyzer (apertium-dhi.dhi.morf.hfst),
mirroring build/bantawa-prod/bap_relaxed.py.

NONE of this touches the strict FST: every relaxation is a Python pass that WRAPS
the strict analyzer (or, for the guesser, is pure-Python).  The strict analyzer
therefore stays clean and the garbage/illicit audit (dhi_audit.py) is unaffected.
Each pass is SEPARATE and TAGS its own readings:

  PASS 1  ROMANISATION RESTORATION   +Orth/Roman
          The analyzer indexes two romanisation conventions (the deterministic
          bridge targets the SIL/Webonary one: glide य->j, affricate ज->dz):
            * SIL/Webonary : य->j   ज->dz   झ->dzh
            * King (2009)   : य->y   ज->j    झ->jh
          For a token with no strict analysis, try the King-side variants
          (j->y for the glide, dz->j / dzh->jh for the affricate), bounded, and
          keep any strict readings re-tagged +Orth/Roman.

  PASS 2  SCHWA / INHERENT-VOWEL RESTORATION   +Orth/Schwa
          The bridge writes the inherent vowel /ʌ/ and applies Nepali VC_CV schwa
          deletion.  Two collapses remain orthographically invisible:
            * an over-deleted schwa (insert ʌ at a C_C juncture), and
            * inherent /ʌ/ that the King transcription writes 'a' (native words):
              substitute ʌ->a.
          Bounded (<=2 edits), re-run strict, keep readings as +Orth/Schwa.

  PASS 3  GUESSER   +Guess   (SEPARATE analyser variant)
          Weighted open-class fallback: a token is accepted iff it is a
          phonotactically-valid Dhimal word (onsets/codas/nuclei attested in the
          7,632 analyzer stem surfaces; no full reduplication).  Recognised
          affixes are peeled when present so the guess carries structure.

Phonotactics are DERIVED EMPIRICALLY (derive_phonotactics) from the analyzer's
own stem surface forms.  Nothing is assumed.
"""

import os
import re
import subprocess
import sys
import itertools
import functools

HERE = os.path.dirname(os.path.abspath(__file__))
MORF = os.path.join(HERE, 'apertium-dhi.dhi.morf.hfst')
LEXD = os.path.join(HERE, 'apertium-dhi.dhi.lexd')

# ===========================================================================
# King-romanisation unit tokenizer (consonant digraphs first)
# ===========================================================================
CONS_TOKENS = ['dzh', 'dz', 'kh', 'gh', 'ch', 'th', 'dh', 'ph', 'bh',
               'ʈh', 'ɖh',
               'p', 'b', 't', 'd', 'k', 'g', 'c', 'm', 'n', 'ŋ', 's', 'h',
               'l', 'r', 'w', 'y', 'j', 'z', 'ʈ', 'ɖ', 'ʔ']
VCHARS = set('aeiouʌəãĩõũ')
LENGTH = 'ː'
TILDE = '̃'
INVENTORY = set('aeiouʌəãĩõũ') | set('ː') | set(''.join(CONS_TOKENS))


def units(s):
    """Split a King-romanisation string into ('C',base)/('V',base)/('X',ch)."""
    out = []
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if ch in VCHARS:
            i += 1
            while i < n and s[i] in (LENGTH, TILDE):
                i += 1
            out.append(('V', ch))
            continue
        matched = None
        for t in CONS_TOKENS:
            if s.startswith(t, i):
                matched = t
                break
        if matched:
            out.append(('C', matched))
            i += len(matched)
        else:
            out.append(('X', ch))
            i += 1
    return out


# ===========================================================================
# phonotactics derived from the analyzer's own stem surfaces
# ===========================================================================
def _load_stem_surfaces():
    """Surface (King-romanisation) RHS forms from the lexd: stems + roots."""
    surfaces = set()
    rx = re.compile(r':([^ \t]+)\s*$')
    with open(LEXD, encoding='utf-8') as f:
        for line in f:
            line = line.rstrip('\n')
            if not line or line.startswith('#') or line.startswith('LEXICON') \
                    or line.startswith('PATTERN') or line.startswith(' '):
                continue
            m = rx.search(line)
            if not m:
                continue
            surf = m.group(1).replace('{T}', '').replace('{K}', '') \
                             .replace('>', '')
            if not surf:
                continue
            if any(c not in INVENTORY for c in surf):
                continue
            surfaces.add(surf)
    return surfaces


def _syllable_split(us):
    """Return (onset0, inter_runs, coda_last) given a unit list, or None if no
    vowel.  inter_runs = list of consonant-runs between successive nuclei."""
    vpos = [i for i, (k, _) in enumerate(us) if k == 'V']
    if not vpos:
        return None
    onset0 = tuple(b for k, b in us[:vpos[0]])
    inter = []
    for a, b in zip(vpos, vpos[1:]):
        inter.append(tuple(bb for k, bb in us[a + 1:b]))
    coda_last = tuple(b for k, b in us[vpos[-1] + 1:])
    return onset0, inter, coda_last, vpos


def derive_phonotactics():
    """Attested onsets / codas / nuclei from the analyzer stem surfaces.
    Each inter-vowel consonant run is split at EVERY cut; the (coda,onset) pairs
    seen across the lexicon are the attested sets (maximal-onset agnostic, like
    bap scratch_phono)."""
    onsets, codas, nuclei = set(), set(), set()
    for surf in _load_stem_surfaces():
        us = units(surf)
        if any(k == 'X' for k, _ in us):
            continue
        sp = _syllable_split(us)
        if sp is None:
            continue
        onset0, inter, coda_last, vpos = sp
        onsets.add(onset0)
        codas.add(coda_last)
        for (k, b) in us:
            if k == 'V':
                nuclei.add(b)
        # every inter-vowel run contributes coda(prev)+onset(next) splits
        for run in inter:
            for cut in range(len(run) + 1):
                codas.add(tuple(run[:cut]))
                onsets.add(tuple(run[cut:]))
    return onsets, codas, nuclei


ATTESTED_ONSETS, ATTESTED_CODAS, NUCLEI = derive_phonotactics()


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
# PASS 1 — romanisation variants (King side: j->y glide, dz->j affricate)
# ===========================================================================
MAX_K = 2
MAX_CANDS = 16


@functools.lru_cache(maxsize=None)
def roman_candidates(ipa):
    """King-convention romanisation variants of a Webonary-convention token:
    each 'dzh'->'jh', 'dz'->'j' (affricate), and up to MAX_K of the 'j' glides
    -> 'y'.  Bounded, capped at MAX_CANDS."""
    cands, seen = [], set()

    def add(c):
        if c != ipa and c not in seen:
            seen.add(c)
            cands.append(c)

    # affricate convention swap (apply to all occurrences at once)
    aff = ipa.replace('dzh', 'jh').replace('dz', 'j')
    add(aff)
    # glide convention: positions of 'j' that are NOT part of an affricate
    # (after the affricate swap, remaining 'j' from original 'j' glides become
    # ambiguous, so work from the ORIGINAL token's glide-j positions).
    # A 'j' is a glide here iff it is not preceded by 'd'/'z' (dz already gone).
    for base in (ipa, aff):
        pos = [i for i, ch in enumerate(base)
               if ch == 'j' and not (i > 0 and base[i - 1] in 'dz')]
        if not pos:
            continue
        for k in range(1, MAX_K + 1):
            for combo in itertools.combinations(pos, k):
                chars = list(base)
                for j in combo:
                    chars[j] = 'y'
                add(''.join(chars))
                if len(cands) >= MAX_CANDS:
                    return tuple(cands)
    return tuple(cands)


# ===========================================================================
# PASS 2 — schwa / inherent-vowel restoration
# ===========================================================================
ORTH_MAX_K = 2
ORTH_CAP = 16


@functools.lru_cache(maxsize=None)
def schwa_candidates(ipa):
    """(a) restore an over-deleted schwa: insert ʌ at a C_C juncture; and
    (b) inherent /ʌ/ written 'a' in King native words: substitute ʌ->a.
    Bounded (<=ORTH_MAX_K edits), capped at ORTH_CAP."""
    cands, seen = [], set()

    def add(c):
        if c != ipa and c not in seen:
            seen.add(c)
            cands.append(c)
            return len(cands) >= ORTH_CAP
        return False

    # (a) insert ʌ between two consonant units (one insertion at a time)
    us = units(ipa)
    if not any(k == 'X' for k, _ in us):
        # rebuild char offsets of each unit boundary
        offs = []
        pos = 0
        for k, b in us:
            offs.append((pos, k, b))
            pos += len(b)
        for idx in range(len(us) - 1):
            (p0, k0, b0) = offs[idx]
            (p1, k1, b1) = offs[idx + 1]
            if k0 == 'C' and k1 == 'C':
                ins = ipa[:p1] + 'ʌ' + ipa[p1:]
                if add(ins):
                    return tuple(cands)

    # (b) ʌ -> a substitution (bounded)
    posa = [i for i, ch in enumerate(ipa) if ch == 'ʌ']
    for k in range(1, ORTH_MAX_K + 1):
        for combo in itertools.combinations(posa, k):
            chars = list(ipa)
            for j in combo:
                chars[j] = 'a'
            if add(''.join(chars)):
                return tuple(cands)
    return tuple(cands)


# ===========================================================================
# PASS 3 — phonotactic GUESSER
# ===========================================================================
def _is_full_reduplication(s):
    n = len(s)
    for rep in (2, 3, 4):
        if n % rep == 0:
            part = s[: n // rep]
            if part and part * rep == s:
                return True
    return False


def _split_valid(cons):
    n = len(cons)
    for cut in range(0, n + 1):
        coda = tuple(cons[:cut])
        onset = tuple(cons[cut:])
        if coda in ATTESTED_CODAS and onset in ATTESTED_ONSETS:
            return True
    return False


def valid_stem(s):
    """Phonotactically valid Dhimal word: maximal-onset syllabifiable with every
    onset/coda/nucleus attested; 1..4 syllables; not a full reduplication."""
    if not s:
        return False
    if _is_full_reduplication(s):
        return False
    us = units(s)
    if any(k == 'X' for k, _ in us):
        return False
    sp = _syllable_split(us)
    if sp is None:
        return False
    onset0, inter, coda_last, vpos = sp
    if not (1 <= len(vpos) <= 4):
        return False
    if onset0 not in ATTESTED_ONSETS:
        return False
    for run in inter:
        if not _split_valid(list(run)):
            return False
    if coda_last not in ATTESTED_CODAS:
        return False
    return True


# Recognised affixes (Dhimal): polarity / nonfinite prefixes; agreement / case /
# clitic suffixes.  Longest-first; used to give a guess morphological structure.
GUESS_PREFIXES = ['mhama', 'ma', 'mha']
GUESS_SUFFIXES = ['heŋ', 'lai', 'ko', 'ta', 'so', 'ka', 'li', 'hi', 'nu',
                  'na', 'gel', 'ge', 'doŋ', 'siŋ', 'a', 'i', 'u']


def guess(ipa):
    """Phonotactic open-class guess. Returns list of +Guess analysis strings
    (highest affix-support segmentation(s)); [] if not phonotactically valid."""
    if _is_full_reduplication(ipa):
        return []
    best, best_support = [], -1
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
                best_support, best = support, [ana]
            elif support == best_support:
                best.append(ana)
    seen, out = set(), []
    for a in best:
        if a not in seen:
            seen.add(a)
            out.append(a)
    return out


# ===========================================================================
# combined layered analysis for a SET of types
# ===========================================================================
STAGES = ['strict', 'roman', 'schwa', 'guess']


def analyze_layers(types, morf=MORF):
    """Run all passes over a list of distinct types. Returns dict:
       ipa -> {'strict':[...], 'roman':[...], 'schwa':[...], 'guess':[...]}
    where each list holds the analyses CONTRIBUTED BY THAT PASS (a pass only
    fires when all earlier passes left the token unknown)."""
    res = {ip: {s: [] for s in STAGES} for ip in types}

    strict = strict_lookup(types, morf)
    unknown = []
    for ip in types:
        a = strict.get(ip, [])
        if a:
            res[ip]['strict'] = a
        else:
            unknown.append(ip)

    # PASS 1 — romanisation variants
    cmap = {ip: roman_candidates(ip) for ip in unknown}
    allc = sorted({c for cs in cmap.values() for c in cs})
    cres = strict_lookup(allc, morf)
    still = []
    for ip in unknown:
        rd = []
        for c in cmap[ip]:
            for a in cres.get(c, []):
                rd.append('%s+Orth/Roman' % a)
        if rd:
            res[ip]['roman'] = rd
        else:
            still.append(ip)

    # PASS 2 — schwa / inherent-vowel restoration
    cmap = {ip: schwa_candidates(ip) for ip in still}
    allc = sorted({c for cs in cmap.values() for c in cs})
    cres = strict_lookup(allc, morf)
    still2 = []
    for ip in still:
        rd = []
        for c in cmap[ip]:
            for a in cres.get(c, []):
                rd.append('%s+Orth/Schwa' % a)
        if rd:
            res[ip]['schwa'] = rd
        else:
            still2.append(ip)

    # PASS 3 — guesser (separate)
    for ip in still2:
        g = guess(ip)
        if g:
            res[ip]['guess'] = g

    return res


if __name__ == '__main__':
    print('phonotactics: %d onsets, %d codas, %d nuclei'
          % (len(ATTESTED_ONSETS), len(ATTESTED_CODAS), len(NUCLEI)))
    demo = ['jesu', 'highahi', 'pʌrmeswʌr', 'dzedoŋ', 'naʔ', 'waseheŋ',
            'prʌbhu', 'radza', 'kalauki', 'jaŋgelai', 'xqzwk']
    r = analyze_layers(demo)
    for ip in demo:
        print(ip)
        for k in STAGES:
            if r[ip][k]:
                print('   [%s] %s' % (k, r[ip][k][:4]))
