#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
suz_coverage.py — TOKENISATION HYGIENE + analyzer coverage for Sunwar (suz),
mirroring build/bantawa-prod/bap_coverage.py.

The only running Sunwar text available in-repo is the interlinear example
material of the Borchers grammar (the SIL dictionary is the analyzer's own
lexicon source, so measuring coverage on it would be circular).  This harness
therefore builds its corpus from the grammar's GLOSSED Sunwar example lines —
every line that sits directly above an interlinear morpheme-gloss line (a line
carrying >=2 Borchers gloss tags PT/NPT/INF/OBJ/INS/LOC/...) and is itself >=80%
Borchers-charset words.  That pairing reliably separates genuine Sunwar from the
grammar's English prose, footnotes, TOC and abbreviation list.

TOKENISATION HYGIENE (the point of this script): every whitespace token is
CLASSIFIED into exactly one of three classes BEFORE coverage is computed:

  WORD       — has >=1 Borchers (or Devanagari) BASE letter; the only class that
               is transliterated/analysed and counted in the WORD-ONLY denominator.
  ENUM       — an enumerator bullet: a single letter/akshara/digit immediately
               followed by a closing bracket, e.g. "a)" "१)" "क)".  A LIST MARKER,
               never a word.
  PUNCT/NUM  — a token with NO base letter: danda । / ॥, Latin & Devanagari
               digits, Latin punctuation, dashes, and STRAY COMBINING MARKS
               (a bare anusvara ं or tilde ̃ left by the PDF).

ENUM and PUNCT/NUM are NON-WORDS: excluded from the WORD-ONLY coverage
denominator (standard practice) but STILL counted and reported in an ALL-TOKENS
denominator, so coverage is never silently inflated.  A small synthetic non-word
block (danda, digits, bullets, a stray mark, an em-dash) is appended to the
corpus so every non-word branch is demonstrably exercised in the report.

Usage:
  python3 suz_coverage.py                 # coverage summary + hygiene breakdown
  python3 suz_coverage.py --unknowns N    # also dump the top-N unknown WORD types
"""

import os
import re
import sys
import subprocess
import collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import suz_lexicon as L                  # for decode_pua + the Borchers charset
import suz_translit  # noqa: F401  (ensures the translit module imports cleanly)

MORF = os.path.join(HERE, 'apertium-suz.suz.morf.hfst')
LAYOUT = os.path.join(HERE, 'suz_borchers_layout.txt')

BORCH = L.BORCHERS_CHARS
VOW = L.VOWELS
COMBINING = {'̃', '̄', '́'}   # tilde, macron, acute (Borchers marks)
# Devanagari base-letter range (so the classifier also works on a Deva corpus).
DEVA = re.compile(r'[ऄ-हक़-ॡ]')
DEVA_DIGIT = re.compile(r'[०-९]')
DANDA = {'।', '॥'}                  # । ॥
# stray combining marks that may appear bare (anusvara, candrabindu, nukta, ...)
STRAY_MARK = re.compile(r'^[̀-ͯऀ-ः़॑-॔'
                        r'ॢॣ۠]+$')

GLOSS_TAG = re.compile(
    r'\b(?:NEG|NPT|PT|INF2|INF|OBJ|INS/LOC|INS|LOC|GEN|POSS|ABL|FROM|VN|PF|'
    r'TEMP|REC|RM|UNEX|IMM|SOC|NAR|COL|MAN|NOM1|NOM2|PROG|IMPL|QUE|REIN|SNG|'
    r'RHE|CONT|svi|23d|3p|2p|1p|3d|2d|1d|3s|2s|1s)\b')

# Synthetic non-word block — guarantees every NON-WORD branch is exercised and
# reported even though Borchers' Latin transcription has few of them.
SYNTH_NONWORDS = ['।', '॥', '5', '90', '978', '५', '१२', 'a)', '१)', 'क)',
                  '̃', 'ं', '—', '-', '(295)', '...']


def is_gloss_line(s):
    toks = s.split()
    return len(toks) >= 2 and sum(1 for t in toks if GLOSS_TAG.search(t)) >= 2


def base_letters(tok):
    """Borchers/Devanagari base letters in a token (combining marks excluded)."""
    return [c for c in tok if (c in BORCH and c not in COMBINING) or DEVA.match(c)]


def classify(tok):
    """-> ('WORD'|'ENUM'|'PUNCT', normalised_word_or_None)."""
    t = tok.strip()
    if not t:
        return ('PUNCT', None)
    # ENUM: single letter/akshara/digit + closing bracket  (a)  १)  क)  1)
    if re.match(r'^[\(\[]?[0-9०-९A-Za-zऄ-ह]\)$', t):
        return ('ENUM', None)
    # strip surrounding brackets / quotes / sentence punctuation for the word test
    core = t.strip('()[]{}.,;:?!"“”‘’–—-')
    if not core:
        return ('PUNCT', None)
    # pure danda / digits / stray combining marks -> NON-WORD
    if core in DANDA or STRAY_MARK.match(core):
        return ('PUNCT', None)
    if re.match(r'^[0-9]+$', core) or DEVA_DIGIT.match(core) and not base_letters(core):
        return ('PUNCT', None)
    if not base_letters(core):
        return ('PUNCT', None)
    # WORD — drop morpheme-boundary dots and any non-Borchers junk, then analyse
    word = ''.join(c for c in core.replace('.', '') if c in BORCH)
    if not word or not any(c in VOW for c in word):
        # a "word" with no vowel after cleaning is a stray-mark artefact
        return ('PUNCT', None)
    return ('WORD', word)


def build_corpus():
    """Return (tokens, n_lines): the raw whitespace tokens of the grammar's
    glossed Sunwar example lines, plus the synthetic non-word block."""
    raw = open(LAYOUT, encoding='utf-8').read().splitlines()
    lines = [L.decode_pua(l) for l in raw]
    toks, n_lines = [], 0
    for i in range(1, len(lines)):
        if not is_gloss_line(lines[i]):
            continue
        prev = re.sub(r'^\s*\(?\d{1,3}\)?\s+', '', lines[i - 1].strip())
        if not prev or GLOSS_TAG.search(prev):
            continue
        cl = [classify(w) for w in prev.split()]
        good = sum(1 for k, _ in cl if k == 'WORD')
        if len(cl) >= 2 and good / len(cl) >= 0.8:
            n_lines += 1
            toks.extend(prev.split())
    toks.extend(SYNTH_NONWORDS)
    return toks, n_lines


def analyse(words):
    res = subprocess.run(['hfst-lookup', '-q', MORF],
                         input='\n'.join(words) + '\n',
                         capture_output=True, text=True)
    cov = {}
    for line in res.stdout.splitlines():
        if not line.strip():
            continue
        p = line.split('\t')
        if len(p) < 2:
            continue
        inp, val = p[0], p[1]
        if val.endswith('+?'):
            cov.setdefault(inp, [])
        else:
            cov.setdefault(inp, []).append(val)
    return cov


NOMINAL_TAG = re.compile(r'<(?:du|pl|ins|obj|poss|gen|abl|voc|all|ine)>')
NONFIN_TAG = re.compile(r'<(?:inf|vn|pf|temp|nmlz|impl)>')


def main():
    n_unk = 0
    if '--unknowns' in sys.argv:
        i = sys.argv.index('--unknowns')
        n_unk = int(sys.argv[i + 1]) if i + 1 < len(sys.argv) else 25

    toks, n_lines = build_corpus()
    cls = collections.Counter()
    word_tokens = []
    word_types = collections.Counter()
    for t in toks:
        kind, w = classify(t)
        cls[kind] += 1
        if kind == 'WORD':
            word_tokens.append(w)
            word_types[w] += 1

    cov = analyse(list(word_types))
    covered_types = {w for w in word_types if cov.get(w)}
    nom_types = {w for w in covered_types
                 if any(NOMINAL_TAG.search(a) for a in cov.get(w, []))}
    nfin_types = {w for w in covered_types
                  if any(NONFIN_TAG.search(a) for a in cov.get(w, []))}

    word_tok_total = len(word_tokens)
    word_tok_cov = sum(word_types[w] for w in covered_types)
    nom_tok = sum(word_types[w] for w in nom_types)
    nfin_tok = sum(word_types[w] for w in nfin_types)
    all_tok_total = sum(cls.values())

    print('=== Sunwar coverage — corpus: grammar glossed examples (%d lines) ==='
          % n_lines)
    print()
    print('TOKENISATION HYGIENE (all %d whitespace tokens):' % all_tok_total)
    print('  WORD       %5d  (%.1f%%)  -> transliterated + analysed'
          % (cls['WORD'], 100.0 * cls['WORD'] / all_tok_total))
    print('  ENUM       %5d  (%.1f%%)  -> enumerator bullets (NON-WORD)'
          % (cls['ENUM'], 100.0 * cls['ENUM'] / all_tok_total))
    print('  PUNCT/NUM  %5d  (%.1f%%)  -> danda/digits/marks/punct (NON-WORD)'
          % (cls['PUNCT'], 100.0 * cls['PUNCT'] / all_tok_total))
    print()
    print('COVERAGE (token):')
    print('  WORD-ONLY  : %d / %d = %.1f%%   (non-words excluded from denom.)'
          % (word_tok_cov, word_tok_total,
             100.0 * word_tok_cov / max(word_tok_total, 1)))
    print('  ALL-TOKENS : %d / %d = %.1f%%   (non-words IN denom.; never inflated)'
          % (word_tok_cov, all_tok_total,
             100.0 * word_tok_cov / max(all_tok_total, 1)))
    print('COVERAGE (type):')
    print('  WORD-ONLY  : %d / %d = %.1f%%'
          % (len(covered_types), len(word_types),
             100.0 * len(covered_types) / max(len(word_types), 1)))
    print()
    print('LEVER ATTRIBUTION (covered tokens reached via the NEW machine):')
    print('  via NOMINAL inflection (case/number tag) : %d tok / %d types'
          % (nom_tok, len(nom_types)))
    print('  via NON-FINITE forms   (inf/vn/pf/...)   : %d tok / %d types'
          % (nfin_tok, len(nfin_types)))

    if n_unk:
        unk = [(w, word_types[w]) for w in word_types if not cov.get(w)]
        unk.sort(key=lambda x: -x[1])
        print()
        print('top %d UNKNOWN WORD types (for stem mining):' % n_unk)
        for w, c in unk[:n_unk]:
            print('  %4d  %s' % (c, w))
    return 0


if __name__ == '__main__':
    sys.exit(main())
