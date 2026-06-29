#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bap_coverage.py — corpus coverage measurement + unknown-token mining for the
Bantawa (bap) analyzer.

Pipeline (per task spec):
  1. read the Devanagari corpora (CDC textbook mono jsonl + UDHR ocr txt)
  2. CLASSIFY every whitespace token into one of three classes:
        WORD       — a Devanagari word span (transliterated + analysed)
        ENUM       — an enumerator bullet: a single akshara immediately
                     followed by a closing bracket, e.g. "क)" "ख)" "ग)" "अ)".
                     These are LIST MARKERS ("(a)(b)(c)(d)"), not words.
        PUNCT/NUM  — a whitespace token with no Devanagari base letter:
                     danda ।, Devanagari/Latin digits, Latin punctuation, and
                     STRAY COMBINING MARKS such as the bare anusvara "ं".
     ENUM and PUNCT/NUM are NON-WORDS and are excluded from the WORD-ONLY
     coverage denominator (standard coverage practice). They are still counted
     and reported in an ALL-TOKENS denominator — coverage is never silently
     inflated.
  3. transliterate the WORD spans Deva -> IPA with translit/deva2ipa.py
  4. run the analyzer apertium-bap.bap.morf.hfst
  5. STRICT NAIVE coverage:
        WORD-ONLY  = (# WORD occurrences with >=1 analysis) / (# WORD occ.)
        ALL-TOKENS = same numerator / (# WORD + ENUM + PUNCT occ.)
     reported BEFORE (enumerator bullets miscounted as words) and AFTER
     (enumerator bullets reclassified). Also TYPE coverage.
  6. dump the UNKNOWN WORD types ranked by corpus frequency (for stem mining).
     Enumerator bullets no longer pollute this list.

Why this matters: before the fix the top "unknowns" were k(122) kʰ(121) g(107)
gʰ(82) ŋ(51) — NOT words but the bullets क) ख) ग) घ) ङ). They inflated the
denominator and buried the real unknown stems. Two of the bullet shapes (the
independent-vowel bullets अ)/आ) -> 'a'<cm> and इ) -> 'i'<part>) were even
spuriously COUNTED AS COVERED; reclassifying removes that false coverage too.

Usage:
  python3 bap_coverage.py                 # print coverage summary
  python3 bap_coverage.py --unknowns N    # also dump top-N unknown WORD types
"""

import json
import os
import re
import subprocess
import sys
import collections

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'translit'))
import deva2ipa as T

HERE = os.path.dirname(os.path.abspath(__file__))
MORF = os.path.join(HERE, 'apertium-bap.bap.morf.hfst')
REPO = '/Users/cdjk/github/llm'
MONO = os.path.join(REPO, 'rai-speech-toolkit/dialects/central/bantawa/mono/'
                    'bantawa.cdc-textbook.jsonl')
UDHR = os.path.join(REPO, 'rai-speech-toolkit/data/raw/udhr/bap.ocr.txt')

# Maximal runs of Devanagari letters/marks, EXCLUDING danda (U+0964/5) and the
# digit block (U+0966-096F): those are punctuation / numerals, not word tokens.
DEVA_RE = re.compile('[ऀ-ॣॱ-ॿ]+')
# a real word token must carry at least one base letter (independent vowel
# U+0904-U+0914 or consonant U+0915-U+0939 or extension letters), not be a bare
# run of matras / signs.
BASE_RE = re.compile('[ऄ-हक़-ॡॲ-ॿ]')

# ---------------------------------------------------------------------------
# TOKEN CLASSIFIER  (WORD / ENUM bullet / PUNCT-NUMERAL)
# ---------------------------------------------------------------------------
# The set of Devanagari BASE letters (independent vowels + consonants), taken
# straight from the transliterator so the two stay in lock-step.
BASES = set(T.CONS) | set(T.INDEP_V)
VIRAMA = "्"                       # U+094D, halanta — marks a consonant cluster
# Closing brackets that terminate an enumerator label: "क)" "(ख)" "[ग]".
ENUM_CLOSERS = set(")]}")


def _is_single_akshara(span):
    """True if `span` is exactly ONE akshara: a single base letter (independent
    vowel, OR consonant + optional nukta + optional single matra) with NO virama
    cluster and NO leading orphan matra.  This is the shape of an enumerator
    label (क, ख, अ, आ); multi-akshara parenthesised words (शब्द) are excluded."""
    bases = [c for c in span if c in BASES]
    if len(bases) != 1:
        return False
    if VIRAMA in span:
        return False
    return span[0] in BASES            # must START with the base letter


def classify_tokens(text):
    """Classify the whitespace tokens of `text`.

    Returns (word_spans, enum_spans, n_punct):
      word_spans  list[str]  — Devanagari word spans (real word tokens)
      enum_spans  list[str]  — enumerator-bullet aksharas (क ख अ ...)
      n_punct     int        — count of pure punctuation / numeral / stray-mark
                               whitespace tokens (danda, digits, Latin, bare ं)
    """
    words, enums = [], []
    n_punct = 0
    for ws in text.split():
        if not BASE_RE.search(ws):
            # no Devanagari base letter: danda, digits, Latin punctuation, or a
            # stray combining mark (the bare anusvara "ं" is the dominant case).
            n_punct += 1
            continue
        for m in DEVA_RE.finditer(ws):
            span = m.group(0)
            if not BASE_RE.search(span):
                continue               # pure matra/sign run inside the token
            nxt = ws[m.end()] if m.end() < len(ws) else ''
            if nxt in ENUM_CLOSERS and _is_single_akshara(span):
                enums.append(span)     # enumerator bullet  "क)" "अ)"
            else:
                words.append(span)
    return words, enums, n_punct


def iter_texts():
    """Yield the raw text of every corpus line (both corpora)."""
    with open(MONO, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line).get('text', '')
    with open(UDHR, encoding='utf-8') as f:
        for line in f:
            line = line.rstrip('\n')
            if line.strip():
                yield line


def corpus_classified():
    """Classify the whole corpus once.  Returns (words, enums, n_punct)."""
    words, enums = [], []
    n_punct = 0
    for text in iter_texts():
        w, e, p = classify_tokens(text)
        words.extend(w)
        enums.extend(e)
        n_punct += p
    return words, enums, n_punct


def analyze(ipa_types, morf=MORF):
    """Run hfst-lookup on a list of distinct IPA strings; return dict
    ipa -> list[analyses] ( [] means unknown / +? )."""
    if not ipa_types:
        return {}
    query = '\n'.join(ipa_types) + '\n'
    res = subprocess.run(['hfst-lookup', '-q', morf], input=query,
                         capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError('hfst-lookup failed (rc=%d): %s'
                           % (res.returncode, res.stderr))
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


def _ipa_freq(spans):
    """Transliterate a list of Devanagari spans -> Counter of non-empty IPA
    forms, plus the count of spans whose IPA was empty (translit-fail)."""
    freq = collections.Counter()
    empty = 0
    for sp in spans:
        ipa = T.deva2ipa(sp).strip()
        if ipa:
            freq[ipa] += 1
        else:
            empty += 1
    return freq, empty


def run(morf=MORF, dump_unknowns=0):
    words, enums, n_punct = corpus_classified()

    word_freq, word_empty = _ipa_freq(words)
    enum_freq, enum_empty = _ipa_freq(enums)

    # one analysis over the union of WORD and ENUM IPA types
    all_types = sorted(set(word_freq) | set(enum_freq))
    res = analyze(all_types, morf)

    def known(freq):
        return sum(c for ip, c in freq.items() if res.get(ip))

    # ----- BEFORE: enumerator bullets miscounted as words -----
    before_known = known(word_freq) + known(enum_freq)
    before_total = sum(word_freq.values()) + sum(enum_freq.values())
    before_typ = sorted(set(word_freq) | set(enum_freq))
    before_typ_known = sum(1 for ip in before_typ if res.get(ip))

    # ----- AFTER: enumerator bullets reclassified as non-words -----
    after_known = known(word_freq)
    after_total = sum(word_freq.values())
    after_typ_known = sum(1 for ip in word_freq if res.get(ip))

    # ----- ALL-TOKENS denominator (transparent, never inflated) -----
    enum_tok = sum(enum_freq.values()) + enum_empty
    all_tok = after_total + word_empty + enum_tok + n_punct

    pct = lambda a, b: (100.0 * a / b) if b else 0.0

    print('=== Bantawa corpus coverage (strict naive) ===')
    print('corpora: CDC textbook mono + UDHR ocr')
    print()
    print('--- token inventory (3-way classifier) ---')
    print('WORD tokens                : %d  (+%d translit-fail, empty IPA)'
          % (after_total, word_empty))
    print('ENUM bullet tokens         : %d  (single akshara + ")" — list markers)'
          % enum_tok)
    print('PUNCT / numeral / stray    : %d  (danda, digits, Latin, bare ं ...)'
          % n_punct)
    print('ALL tokens                 : %d' % all_tok)
    print()

    print('--- WORD-ONLY coverage (denominator = WORD tokens) ---')
    print('BEFORE (enum bullets as words): %d / %d = %.1f%%'
          % (before_known, before_total, pct(before_known, before_total)))
    print('AFTER  (enum bullets removed) : %d / %d = %.1f%%'
          % (after_known, after_total, pct(after_known, after_total)))
    print('  denominator change : %+d tokens (%d -> %d)'
          % (after_total - before_total, before_total, after_total))
    print('  numerator change   : %+d tokens (spurious अ)/आ)->a<cm>, इ)->i<part>'
          ' coverage removed)' % (after_known - before_known))
    print()

    print('--- ALL-TOKENS coverage (transparent; denom incl. enum+punct) ---')
    print('AFTER : %d / %d = %.1f%%'
          % (after_known, all_tok, pct(after_known, all_tok)))
    print()

    print('--- TYPE coverage (distinct IPA WORD forms) ---')
    print('BEFORE : %d / %d = %.1f%%'
          % (before_typ_known, len(before_typ),
             pct(before_typ_known, len(before_typ))))
    print('AFTER  : %d / %d = %.1f%%'
          % (after_typ_known, len(word_freq),
             pct(after_typ_known, len(word_freq))))
    print()

    # ----- enumerator-bullet breakdown (transparency) -----
    enum_by_src = collections.Counter(enums)
    print('--- enumerator-bullet breakdown (reclassified as non-words) ---')
    for src, c in enum_by_src.most_common(15):
        ipa = T.deva2ipa(src).strip()
        cov = 'COVERED(spurious)' if res.get(ipa) else 'unknown'
        print('  %4d  %s)  -> /%s/  [%s]' % (c, src, ipa, cov))
    print()

    if dump_unknowns:
        unknown = [(ip, c) for ip, c in word_freq.items() if not res.get(ip)]
        unknown.sort(key=lambda x: (-x[1], x[0]))
        path = os.path.join(HERE, 'bap_unknowns.tsv')
        with open(path, 'w', encoding='utf-8') as f:
            f.write('ipa\tfreq\n')
            for ip, c in unknown:
                f.write('%s\t%d\n' % (ip, c))
        print('wrote %d unknown WORD types -> %s' % (len(unknown), path))
        print('--- top %d unknown WORD types (bullets excluded) ---'
              % dump_unknowns)
        for ip, c in unknown[:dump_unknowns]:
            print('%5d  %s' % (c, ip))

    return {
        'word_total': after_total,
        'word_empty': word_empty,
        'enum_total': enum_tok,
        'punct_total': n_punct,
        'all_total': all_tok,
        'before_known': before_known, 'before_total': before_total,
        'after_known': after_known, 'after_total': after_total,
    }


if __name__ == '__main__':
    n = 0
    if '--unknowns' in sys.argv:
        i = sys.argv.index('--unknowns')
        n = int(sys.argv[i + 1]) if i + 1 < len(sys.argv) else 60
    run(dump_unknowns=n)
