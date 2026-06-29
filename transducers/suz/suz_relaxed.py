#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
suz_relaxed.py — relaxed analysis passes for the Sunwar (suz) analyzer, layered
in PYTHON on top of the unchanged STRICT FST (apertium-suz.suz.morf.ol), exactly
as build/bantawa-prod/bap_relaxed.py wraps the Bantawa FST.

The strict FST is NEVER modified, so suz_audit.py (illicit + garbage) is
unaffected by anything here.  Each relaxed pass is an ORTHOGRAPHIC RESTORATION
that is reported in its OWN column, never folded into STRICT.  The guesser is a
SEPARATE final pass and is likewise reported on its own.

Passes (Sunwar-specific, DERIVED from the grammar + corpus, see deva2ipa.py):

  strict : the deva2ipa Borchers form, looked up as-is.

  vlen   : VOWEL-LENGTH restoration.  Borchers §2.2 — length is phonemic and SIL
           Devanagari marks it (ी ू ा), but the analyzer's citation forms for
           many grammatical morphemes/demonstratives use the SHORT vowel
           (hanā->hana <cnjcoo>, mekomī->meko<prn><ins>, mārei->marei<prn>,
           pāib->pa<v>..<3s>).  Devanagari length is therefore an orthographic
           over-specification relative to the lexicon; we try the all-short
           variant.  This is the Sunwar analogue of Bantawa's /ɨ/ pass (an
           orthographically under/over-specified vowel restored separately).

  orth   : the orthographic TAIL — (a) retroflex->dental collapse (ṭ ḍ ṇ -> t d
           n; SIL keeps the Nepali-loan retroflex letters that some lexicon
           entries lack), and (b) the word-initial व़ -> ʔ reading (Borchers'
           former-implosive transcription; §2.4.3 says व़=ʔ but only
           word-initially — the corpus has no word-initial व़, so this branch is
           ~empty and is reported, not hidden).

  guess  : SEPARATE phonotactic open-class GUESSER (exactly as Bantawa's
           bap_relaxed.py PASS 4).  A token is accepted iff it is a
           phonotactically-valid Sunwar word — every syllable onset / coda /
           nucleus is ATTESTED in the lexicon (derived empirically below from
           the 6013 suz_biglex stems, Borchers §2.5 syllable C1(C2)V1(V2)(C3)
           (C4)), it is 1-4 syllables, and it is not a full reduplication
           (AA/AAA garbage guard).  Recognised Sunwar affixes (negative ma-,
           case/number/non-finite/TAM suffixes) are peeled when present to give
           the guess morphological structure; the highest-affix-support
           segmentation wins.  This is an OPEN-CLASS "looks like a valid Sunwar
           word" fallback (an upper bound), NOT lexical knowledge — it is tagged
           +Guess and reported on its OWN, never added to strict/relaxed.

Public API:
  strict_known(forms)            -> set of forms accepted by the strict FST
  analyze_layers(types)          -> {type: {stage: bool_covered}}  cumulative-free
  guess(form)                    -> [+Guess analysis strings] or []
"""

import os
import re
import subprocess
import collections

HERE = os.path.dirname(os.path.abspath(__file__))
OL = os.path.join(HERE, "apertium-suz.suz.morf.ol")
HFST = os.path.join(HERE, "apertium-suz.suz.morf.hfst")
BIGLEX = os.path.join(HERE, "suz_biglex.tsv")

STAGES = ["strict", "vlen", "orth", "guess"]
STAGE_LABEL = {
    "strict": "STRICT (deva2ipa, FST as-is)",
    "vlen":   "STRICT + vowel-length",
    "orth":   "STRICT + vlen + orth tail",
    "guess":  "with GUESSER (separate)",
}

LONG = {"ā": "a", "ē": "e", "ī": "i", "ō": "o", "ū": "u"}
RETRO = {"ṭ": "t", "ḍ": "d", "ṇ": "n"}

# genuine Sunwar bound morphemes (RULEBOOK §4-5 / Borchers): case, number,
# non-finite/temporal/TAM suffixes, and the negative prefix.  Longest-first.
GUESS_SUFFIXES = sorted(
    ["pukīmī", "pukimi", "pukī", "puki", "kalī", "kali", "tīke", "tike",
     "tīk", "tik", "nīm", "nim", "mākt", "māk", "mā", "ʃā", "ʃo", "ʃa",
     "mī", "mi", "ke", "re", "lā", "nu", "ge", "ṅā", "we", "ten", "ce",
     "ci", "nā", "b", "t", "o"], key=len, reverse=True)
GUESS_PREFIXES = ["ma", "mə"]

# ---- empirically-derived Sunwar phonotactics (from the 6013 biglex stems) ----
CONS_SYMS = sorted(
    ["ph", "th", "kh", "ch", "jh", "bh", "dh", "gh", "ṭh", "ḍh",
     "p", "t", "k", "b", "d", "g", "c", "j", "m", "n", "ṅ", "ñ", "ṇ",
     "s", "ʃ", "h", "w", "y", "r", "l", "ḷ", "ʔ", "ṭ", "ḍ"], key=len, reverse=True)
VOW = set("aeiouāēīōū")
TILDE = "̃"
_MIN_ATTEST = 2          # drop hapax onsets/codas (noise / OCR) below this count


def _units(s):
    out = []
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if ch in VOW:
            i += 1
            while i < n and s[i] == TILDE:
                i += 1
            out.append(("V", ch))
            continue
        m = next((c for c in CONS_SYMS if s.startswith(c, i)), None)
        if m:
            out.append(("C", m))
            i += len(m)
            continue
        out.append(("X", s[i]))
        i += 1
    return out


def _derive_phonotactics():
    onsets, codas, nuclei = collections.Counter(), collections.Counter(), set()
    if not os.path.exists(BIGLEX):
        return ({()}, {()}, set("aeiouāēīōū"))
    stems = set()
    with open(BIGLEX, encoding="utf-8") as f:
        for ln in f:
            p = ln.rstrip("\n").split("\t")
            if len(p) < 5 or p[0] == "surface":
                continue
            for fld in (p[0], p[1], p[4]):
                if fld and fld.strip():
                    stems.add(fld.strip())
    for s in stems:
        us = _units(s)
        if any(k == "X" for k, _ in us):
            continue
        vpos = [i for i, (k, _) in enumerate(us) if k == "V"]
        if not vpos:
            continue
        onsets[tuple(b for k, b in us[:vpos[0]])] += 1
        codas[tuple(b for k, b in us[vpos[-1] + 1:])] += 1
        for i in vpos:
            nuclei.add(us[i][1])
        # medial clusters: every coda|onset split seeds both inventories
        for a, b in zip(vpos, vpos[1:]):
            run = tuple(bb for k, bb in us[a + 1:b])
            for cut in range(len(run) + 1):
                codas[run[:cut]] += 1
                onsets[run[cut:]] += 1
    O = {k for k, c in onsets.items() if c >= _MIN_ATTEST} | {()}
    C = {k for k, c in codas.items() if c >= _MIN_ATTEST} | {()}
    return O, C, (nuclei or set("aeiouāēīōū"))


ATTESTED_ONSETS, ATTESTED_CODAS, NUCLEI = _derive_phonotactics()

_cache = {}


def _proc(forms):
    """hfst-proc -w on the .ol analyzer.  Returns {form: True} for KNOWN forms
    (analysis not *-marked).  Cached across calls."""
    todo = [f for f in set(forms) if f and f not in _cache]
    for i in range(0, len(todo), 5000):
        chunk = todo[i:i + 5000]
        r = subprocess.run(["hfst-proc", "-w", OL],
                           input="\n".join(chunk) + "\n",
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("hfst-proc failed: %s" % r.stderr)
        got = set()
        for m in re.finditer(r"\^(.*?)/(.*?)\$", r.stdout, flags=re.S):
            got.add(m.group(1))
            if not m.group(2).startswith("*"):
                _cache[m.group(1)] = True
        for f in chunk:
            if f not in _cache:
                _cache[f] = False
    return {f: _cache.get(f, False) for f in forms}


def strict_known(forms):
    res = _proc(forms)
    return {f for f in forms if res.get(f)}


def _short(s):
    for k, v in LONG.items():
        s = s.replace(k, v)
    return s


def _dental(s):
    for k, v in RETRO.items():
        s = s.replace(k, v)
    return s


def vlen_candidates(ip):
    c = {_short(ip)}
    c.discard(ip)
    return c


def orth_candidates(ip):
    c = set()
    c.add(_dental(ip))
    c.add(_dental(_short(ip)))
    if ip[:1] == "w":                 # word-initial व़ -> ʔ reading
        c.add("ʔ" + ip[1:])
        c.add("ʔ" + _short(ip)[1:])
    c.discard(ip)
    return c


def _is_full_reduplication(s):
    """True if s is exactly part*2/3/4 — a strong garbage signal."""
    n = len(s)
    for rep in (2, 3, 4):
        if n % rep == 0:
            part = s[: n // rep]
            if part and part * rep == s:
                return True
    return False


def _split_valid(cons):
    """A consonant run between two nuclei = coda(prev)+onset(next); accept iff
    some split has both attested."""
    for cut in range(len(cons) + 1):
        if tuple(cons[:cut]) in ATTESTED_CODAS and tuple(cons[cut:]) in ATTESTED_ONSETS:
            return True
    return False


def valid_stem(s):
    """Phonotactically-valid Sunwar word: maximal-onset syllabification, every
    onset/coda/nucleus attested, 1-4 syllables, no non-segmental char, not a
    full reduplication."""
    if not s or _is_full_reduplication(s):
        return False
    us = _units(s)
    if any(k == "X" for k, _ in us):
        return False
    vpos = [i for i, (k, _) in enumerate(us) if k == "V"]
    if not vpos or len(vpos) > 4:
        return False
    if any(us[i][1] not in NUCLEI for i in vpos):
        return False
    if tuple(b for k, b in us[:vpos[0]]) not in ATTESTED_ONSETS:
        return False
    for a, b in zip(vpos, vpos[1:]):
        if not _split_valid([bb for k, bb in us[a + 1:b]]):
            return False
    if tuple(b for k, b in us[vpos[-1] + 1:]) not in ATTESTED_CODAS:
        return False
    return True


def guess(ip):
    """Phonotactic open-class guess.  Returns [+Guess analysis strings] (best
    affix-support segmentation(s)) or [] if not a phonotactically-valid word."""
    if _is_full_reduplication(ip):
        return []
    best, best_support = [], -1
    for pre in [""] + GUESS_PREFIXES:
        if pre and not ip.startswith(pre):
            continue
        rest = ip[len(pre):]
        for suf in [""] + GUESS_SUFFIXES:
            if suf and not rest.endswith(suf):
                continue
            stem = rest[: len(rest) - len(suf)] if suf else rest
            if not valid_stem(stem):
                continue
            support = len(pre) + len(suf)
            tags = (("+Pfx/%s" % pre) if pre else "") + "<unk>" + \
                   (("+Sfx/%s" % suf) if suf else "")
            ana = "*%s%s+Guess" % (stem, tags)
            if support > best_support:
                best, best_support = [ana], support
            elif support == best_support:
                best.append(ana)
    seen, out = set(), []
    for a in best:
        if a not in seen:
            seen.add(a)
            out.append(a)
    return out


def analyze_layers(types):
    """Return {type: {stage: covered_bool}}.  Each stage is INDEPENDENT (not
    cumulative); the coverage script computes cumulative/marginal from these."""
    types = list(types)
    layers = {ip: {st: False for st in STAGES} for ip in types}

    # strict
    sk = strict_known(types)
    for ip in types:
        layers[ip]["strict"] = ip in sk

    unknown = [ip for ip in types if not layers[ip]["strict"]]

    # vlen
    vmap = {ip: vlen_candidates(ip) for ip in unknown}
    vk = strict_known(set().union(*vmap.values()) if vmap else set())
    for ip in unknown:
        layers[ip]["vlen"] = any(c in vk for c in vmap[ip])

    # orth tail
    omap = {ip: orth_candidates(ip) for ip in unknown}
    ok = strict_known(set().union(*omap.values()) if omap else set())
    for ip in unknown:
        layers[ip]["orth"] = any(c in ok for c in omap[ip])

    # guesser (separate, phonotactic open-class)
    for ip in unknown:
        layers[ip]["guess"] = bool(guess(ip))

    return layers
