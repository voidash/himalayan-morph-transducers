#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dhi_tokenize.py — tokenization hygiene for Dhimal coverage measurement.

The Dhimal analyser (apertium-dhi.dhi.morf.hfst) works in King's romanisation
(Latin + ŋ ʔ ː ã ĩ õ ũ ə ʌ ɖ ʈ), NOT Devanagari.  When coverage is measured over
any running text, the whitespace tokens must first be CLASSIFIED so that
non-words are excluded from the coverage denominator (standard coverage practice)
rather than silently counted as "unknown words" and depressing the score:

    WORD     — a token whose core carries at least one Dhimal word character.
    ENUM     — an enumerator bullet: a short alphanumeric/letter label followed by
               a bracket / period / paren, e.g. "1)" "1." "a)" "(i)" "क)" "ii.".
    NONWORD  — a token with no word character: danda ।/॥, Latin/Devanagari digits,
               Latin punctuation, ellipsis, dashes, quotes, stray combining marks.

Coverage is reported TWO ways so it is never silently inflated or deflated:
    * WORD-ONLY denominator : known / (word tokens)            — the headline.
    * ALL-TOKENS denominator: known / (word + enum + nonword)  — full disclosure.

This module is the tokenizer only (no corpus ships with the build); a coverage
harness imports classify_tokens / coverage_report.  Run directly for a self-test
demonstrating that bullets / danda / digits are reclassified out of the word set.
"""

import re
import sys
import unicodedata

# Dhimal romanisation word characters: ASCII letters + the extra IPA/diacritic
# graphemes King uses, plus the apostrophe-like glottal variants.  A WORD token
# must contain at least one of these.
WORD_CHARS = set('abcdefghijklmnopqrstuvwxyz'
                 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
                 'ŋʔːãĩõũəʌɖʈ'
                 'Ɂ')                       # King's U+0241 glottal variant
# Devanagari letters also count as a word core (corpus may be mixed script);
# danda U+0964/5 and the digit block U+0966-096F are explicitly NOT letters.
DEVA_LETTER_RE = re.compile('[ऄ-हक़-ॡॲ-ॿ]')

# An enumerator bullet: an optional opening bracket, 1-3 letters/digits, then a
# closing bracket / dot / paren and nothing else.  e.g. "1)" "1." "a)" "(i)" "iii."
ENUM_RE = re.compile(r'^[(\[]?[0-9a-zA-Zऀ-ॿ]{1,3}[)\].।:]$')


def _has_word_char(tok):
    if any(ch in WORD_CHARS for ch in tok):
        return True
    if DEVA_LETTER_RE.search(tok):
        return True
    return False


def classify_token(tok):
    """Return 'word' | 'enum' | 'nonword' for a single whitespace token."""
    if not tok:
        return 'nonword'
    # strip leading/trailing punctuation to test the core, but keep the original
    # for the enum-bullet shape test (which is about the whole token).
    if ENUM_RE.match(tok):
        return 'enum'
    core = tok.strip('.,;:!?()[]{}"\'`’‘“”—–-…।॥*•·')
    if core and _has_word_char(core):
        return 'word'
    return 'nonword'


def classify_tokens(text):
    """Classify the whitespace tokens of `text`.

    Returns (words, enums, nonwords): three lists of the original token strings.
    """
    words, enums, nonwords = [], [], []
    for tok in text.split():
        cls = classify_token(tok)
        if cls == 'word':
            words.append(tok)
        elif cls == 'enum':
            enums.append(tok)
        else:
            nonwords.append(tok)
    return words, enums, nonwords


def coverage_report(text, known_fn):
    """Build a coverage report dict.  `known_fn(token) -> bool` decides whether a
    WORD token is recognised by the analyser (caller supplies it, e.g. via
    hfst-lookup).  Non-words / enumerator bullets are EXCLUDED from the word-only
    denominator but still counted in the all-tokens figure (full disclosure)."""
    words, enums, nonwords = classify_tokens(text)
    core = [w.strip('.,;:!?()[]{}"\'`’‘“”—–-…।॥*•·') for w in words]
    known = sum(1 for w in core if known_fn(w))
    n_word = len(words)
    n_all = len(words) + len(enums) + len(nonwords)
    return {
        'n_word': n_word,
        'n_enum': len(enums),
        'n_nonword': len(nonwords),
        'n_all': n_all,
        'known': known,
        'cov_word_only': (known / n_word) if n_word else 0.0,
        'cov_all_tokens': (known / n_all) if n_all else 0.0,
    }


def _selftest():
    sample = (
        '1) wa beja-lai khaʔpateŋ cumpuhi । '
        '2. dama-ko siŋ-ta nhoʔkhe ॥ '
        'क) ५ ६ 42 , … -- "doʔkhe" ?'
    )
    words, enums, nonwords = classify_tokens(sample)
    print('=== dhi tokenization-hygiene self-test ===')
    print('WORDS   (%d): %s' % (len(words), words))
    print('ENUM    (%d): %s' % (len(enums), enums))
    print('NONWORD (%d): %s' % (len(nonwords), nonwords))
    # demo coverage with a toy "known" oracle (recognise the hand-romanised words)
    known_set = {'wa', 'beja-lai', 'khaʔpateŋ', 'cumpuhi', 'dama-ko',
                 'siŋ-ta', 'nhoʔkhe', 'doʔkhe'}
    rep = coverage_report(sample, lambda w: w in known_set)
    print('word tokens=%d  enum=%d  nonword=%d  all=%d'
          % (rep['n_word'], rep['n_enum'], rep['n_nonword'], rep['n_all']))
    print('coverage WORD-ONLY  = %d/%d = %.1f%%'
          % (rep['known'], rep['n_word'], 100 * rep['cov_word_only']))
    print('coverage ALL-TOKENS = %d/%d = %.1f%%   (bullets/danda/digits disclosed)'
          % (rep['known'], rep['n_all'], 100 * rep['cov_all_tokens']))
    # assertions: the 5 enumerator/danda/digit shapes are NOT words
    assert '।' not in words and '॥' not in words
    assert '1)' in enums and '2.' in enums and 'क)' in enums
    assert '५' in nonwords and '42' in nonwords and ',' in nonwords
    print('OK: danda / digits / bullets excluded from the word denominator.')
    return 0


if __name__ == '__main__':
    sys.exit(_selftest())
