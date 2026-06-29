#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dhi_coverage.py — STRICT NAIVE corpus coverage for the Dhimal (dhi) analyzer,
measured exactly as the Bantawa harness (build/bantawa-prod/bap_coverage.py).

Pipeline:
  1. read the Dhimal New Testament Devanagari corpus (FCBH; the `dhimal` field of
     bible_nep_dhi.jsonl — 7,830 verses, 175,931 whitespace tokens).
  2. CLASSIFY every whitespace token (3-way, identical to bap_coverage):
        WORD       — a Devanagari word span (transliterated + analysed)
        ENUM       — an enumerator bullet: a single akshara immediately followed
                     by a closing bracket, e.g. "क)" "अ)" — a list marker.
        PUNCT/NUM  — a whitespace token with no Devanagari base letter: danda
                     ।/॥, Devanagari/Latin digits, Latin punctuation, stray marks.
     ENUM and PUNCT/NUM are NON-WORDS, excluded from the WORD-ONLY denominator
     (standard coverage practice) but counted in the ALL-TOKENS denominator —
     coverage is never silently inflated.
  3. transliterate WORD spans Deva -> King-romanisation with translit/deva2ipa.py
  4. run the analyzer apertium-dhi.dhi.morf.hfst via hfst-lookup.
  5. STRICT NAIVE coverage:
        WORD-ONLY  = (# WORD occ. with >=1 analysis) / (# WORD occ.)
        ALL-TOKENS = same numerator / (# WORD + ENUM + PUNCT occ.)
     plus TYPE coverage; dumps the top unknown WORD types by corpus frequency.

Usage:
  python3 dhi_coverage.py                 # print coverage summary
  python3 dhi_coverage.py --unknowns N    # also dump top-N unknown WORD types
"""

import json
import os
import re
import subprocess
import sys
import collections

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                'translit'))
import deva2ipa as T

HERE = os.path.dirname(os.path.abspath(__file__))
MORF = os.path.join(HERE, 'apertium-dhi.dhi.morf.hfst')
CORPUS = ('/Users/cdjk/github/llm/dhimal-toolkit/data/corpus/'
          'bible_nep_dhi.jsonl')

# Maximal runs of Devanagari letters/marks, EXCLUDING danda (U+0964/5) and the
# digit block (U+0966-096F): those are punctuation / numerals, not word tokens.
# ZWJ/ZWNJ (U+200C/D) are INCLUDED so a word like द्‍याङ (d-virama-ZWJ-y-...) is
# kept as a single span; deva2ipa strips them.  (Without this they split the run
# into द्->'d' + याङ->'jaŋ', a phantom that polluted the unknown list.)
DEVA_RE = re.compile('[ऀ-ॣॱ-ॿ‌‍]+')
# a real word token carries at least one BASE letter (indep vowel or consonant).
BASE_RE = re.compile('[ऄ-हक़-ॡॲ-ॿ]')

BASES = set(T.CONS) | set(T.INDEP_V)
VIRAMA = "्"
ENUM_CLOSERS = set(")]}")


def _is_single_akshara(span):
    bases = [c for c in span if c in BASES]
    if len(bases) != 1:
        return False
    if VIRAMA in span:
        return False
    return span[0] in BASES


def classify_tokens(text):
    """Classify whitespace tokens -> (word_spans, enum_spans, n_punct)."""
    words, enums = [], []
    n_punct = 0
    for ws in text.split():
        if not BASE_RE.search(ws):
            n_punct += 1
            continue
        for m in DEVA_RE.finditer(ws):
            span = m.group(0)
            if not BASE_RE.search(span):
                continue
            nxt = ws[m.end()] if m.end() < len(ws) else ''
            if nxt in ENUM_CLOSERS and _is_single_akshara(span):
                enums.append(span)
            else:
                words.append(span)
    return words, enums, n_punct


def iter_texts():
    with open(CORPUS, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            t = json.loads(line).get('dhimal', '')
            if t and t.strip():
                yield t


def corpus_classified():
    words, enums = [], []
    n_punct = 0
    for text in iter_texts():
        w, e, p = classify_tokens(text)
        words.extend(w)
        enums.extend(e)
        n_punct += p
    return words, enums, n_punct


def analyze(ipa_types, morf=MORF):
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

    all_types = sorted(set(word_freq) | set(enum_freq))
    res = analyze(all_types, morf)

    def known(freq):
        return sum(c for ip, c in freq.items() if res.get(ip))

    before_known = known(word_freq) + known(enum_freq)
    before_total = sum(word_freq.values()) + sum(enum_freq.values())

    after_known = known(word_freq)
    after_total = sum(word_freq.values())
    after_typ_known = sum(1 for ip in word_freq if res.get(ip))

    enum_tok = sum(enum_freq.values()) + enum_empty
    all_tok = after_total + word_empty + enum_tok + n_punct

    pct = lambda a, b: (100.0 * a / b) if b else 0.0

    print('=== Dhimal NT corpus coverage (STRICT naive) ===')
    print('corpus: bible_nep_dhi.jsonl (FCBH NT, dhimal field)')
    print()
    print('--- token inventory (3-way classifier) ---')
    print('WORD tokens                : %d  (+%d translit-fail, empty IPA)'
          % (after_total, word_empty))
    print('ENUM bullet tokens         : %d  (single akshara + ")" — list markers)'
          % enum_tok)
    print('PUNCT / numeral / stray    : %d  (danda, digits, Latin, bare marks ...)'
          % n_punct)
    print('ALL tokens                 : %d' % all_tok)
    print()
    print('--- WORD-ONLY coverage (denominator = WORD tokens) ---')
    print('STRICT : %d / %d = %.1f%%'
          % (after_known, after_total, pct(after_known, after_total)))
    print()
    print('--- ALL-TOKENS coverage (transparent; denom incl. enum+punct) ---')
    print('STRICT : %d / %d = %.1f%%'
          % (after_known, all_tok, pct(after_known, all_tok)))
    print()
    print('--- TYPE coverage (distinct IPA WORD forms) ---')
    print('STRICT : %d / %d = %.1f%%'
          % (after_typ_known, len(word_freq),
             pct(after_typ_known, len(word_freq))))
    print()

    if dump_unknowns:
        unknown = [(ip, c) for ip, c in word_freq.items() if not res.get(ip)]
        unknown.sort(key=lambda x: (-x[1], x[0]))
        path = os.path.join(HERE, 'dhi_unknowns.tsv')
        with open(path, 'w', encoding='utf-8') as f:
            f.write('ipa\tfreq\n')
            for ip, c in unknown:
                f.write('%s\t%d\n' % (ip, c))
        print('wrote %d unknown WORD types -> %s' % (len(unknown), path))
        print('--- top %d unknown WORD types ---' % dump_unknowns)
        for ip, c in unknown[:dump_unknowns]:
            print('%6d  %s' % (c, ip))

    return {
        'word_total': after_total, 'word_empty': word_empty,
        'enum_total': enum_tok, 'punct_total': n_punct, 'all_total': all_tok,
        'after_known': after_known, 'after_total': after_total,
        'type_known': after_typ_known, 'type_total': len(word_freq),
    }


if __name__ == '__main__':
    n = 0
    if '--unknowns' in sys.argv:
        i = sys.argv.index('--unknowns')
        n = int(sys.argv[i + 1]) if i + 1 < len(sys.argv) else 60
    run(dump_unknowns=n)
