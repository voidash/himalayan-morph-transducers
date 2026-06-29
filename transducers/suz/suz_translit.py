#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
suz_translit.py — deterministic Devanagari -> Borchers-romanisation transliterator
for the Sunwar (suz) lexical scale-up.

The productive analyzer (apertium-suz) is built on Borchers (2008) romanisation.
The big external lexicon (SIL-APK Nepali-Sunwar dictionary, build/suz/suz_stems.tsv)
is in SIL Devanagari.  To NORMALISE that lexicon to the analyzer's transcription we
map Devanagari -> the Borchers Latin character inventory.

Evidence-based decisions (verified against the corpus, never assumed):
  * U+2018 '‘'  occurs 2445x, ALWAYS word-initial, ALWAYS before a CONSONANT
                (never a vowel).  It is therefore NOT a glottal onset but a SIL
                tone/register diacritic.  Borchers' segmental romanisation does
                not encode tone, so we DROP it (-> toneless stem, matching the
                analyzer's transcription).
  * retroflex ट ठ ड ढ ण  occur in Nepali loans; Sunwar has no native retroflex
                contrast but we keep the distinction with ṭ ṭh ḍ ḍh ṇ (added to
                the twol Alphabet) rather than collapsing onto the dental row.
  * anusvāra ं / candrabindu ँ -> a combining tilde U+0303 on the preceding vowel
                (Borchers writes nasalised vowels ã/ĩ/ũ/ā̃ with the tilde); if no
                vowel precedes, fall back to the velar nasal ṅ.

This module is import-only logic + a tiny CLI (for spot checking).  It NEVER
guesses dialect-level phonology: it is a faithful glyph->glyph normalisation that
keeps the SIL lexicon inside the analyzer's character set, in its OWN lexd
lexicon (the overgeneration-control rule).
"""

import sys
import unicodedata

TILDE = '̃'   # combining tilde (== the twol %̃ symbol)

# independent vowels
INDEP = {
    'अ': 'a',  'आ': 'ā', 'इ': 'i', 'ई': 'ī', 'उ': 'u', 'ऊ': 'ū',
    'ऋ': 'ri', 'ए': 'e', 'ऐ': 'ai', 'ओ': 'o', 'औ': 'au',
}

# dependent vowel signs (mātrās)
MATRA = {
    'ा': 'ā', 'ि': 'i', 'ी': 'ī', 'ु': 'u', 'ू': 'ū',
    'ृ': 'ri', 'े': 'e', 'ै': 'ai', 'ो': 'o', 'ौ': 'au',
}

# consonants (inherent /a/ unless cancelled by virāma or a following mātrā)
CONS = {
    'क': 'k',  'ख': 'kh', 'ग': 'g',  'घ': 'gh', 'ङ': 'ṅ',
    'च': 'c',  'छ': 'ch', 'ज': 'j',  'झ': 'jh', 'ञ': 'ñ',
    'ट': 'ṭ',  'ठ': 'ṭh', 'ड': 'ḍ',  'ढ': 'ḍh', 'ण': 'ṇ',
    'त': 't',  'थ': 'th', 'द': 'd',  'ध': 'dh', 'न': 'n',
    'प': 'p',  'फ': 'ph', 'ब': 'b',  'भ': 'bh', 'म': 'm',
    'य': 'y',  'र': 'r',  'ल': 'l',  'व': 'w',
    'श': 'ʃ',  'ष': 'ʃ',  'स': 's',  'ह': 'h',
}

VIRAMA = '्'        # ्
ANUSVARA = 'ं'      # ं
CANDRABINDU = 'ँ'   # ँ

# characters that carry no segmental content for the romanisation -> dropped
DROP = {
    '‘', '’',   # ‘ ’  SIL tone/register diacritic (verified word-initial)
    '‍', '‌',   # ZWJ / ZWNJ
    '़',             # ़ nukta
    '​', '﻿',   # zero-width space / BOM
    '۠',             # ۠ OCR artefact seen in Borchers text
    '॑', '॒',   # Devanagari stress/accent marks
}

_OUT_VOWELS = set('aāeēiīoōuūãĩũ')


def _is_vowel_tail(ch):
    return ch and ch[-1] in _OUT_VOWELS


def translit(s, final_schwa=False):
    """Devanagari (SIL Sunwar) -> Borchers Latin romanisation.

    final_schwa=False (default) deletes a word-final inherent /a/ (Sunwar, like
    Nepali, drops it: दुम -> dum, not duma), but only when a vowel still remains.
    Characters with no mapping are dropped; use translit_strict() to detect them."""
    out, _ = translit_strict(s, final_schwa=final_schwa)
    return out


def translit_strict(s, final_schwa=False):
    """Like translit() but also returns the list of unmapped (dropped) glyphs
    (excluding the intentional DROP set), so callers can reject dirty entries."""
    s = unicodedata.normalize('NFC', s)
    out = []
    inherent_idx = []          # indices into out that are inherent-/a/ vowels
    dropped = []
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if ch in DROP:
            i += 1
            continue
        if ch in CONS:
            out.append(CONS[ch])
            j = i + 1
            if j < n and s[j] == VIRAMA:
                i = j + 1                      # cluster / final: no inherent vowel
                continue
            if j < n and s[j] in MATRA:
                out.append(MATRA[s[j]])
                i = j + 1
                continue
            inherent_idx.append(len(out))      # remember this is an inherent /a/
            out.append('a')
            i += 1
            continue
        if ch in INDEP:
            out.append(INDEP[ch])
            i += 1
            continue
        if ch in (ANUSVARA, CANDRABINDU):
            if out and _is_vowel_tail(out[-1]):
                out.append(TILDE)
            else:
                out.append('ṅ')               # syllabic / pre-stop nasal
            i += 1
            continue
        if ch.isspace():
            out.append(' ')
            i += 1
            continue
        # anything else (Latin already, punctuation, unknown): record + drop
        if ord(ch) < 0x80 and (ch.isalpha() or ch.isdigit()):
            out.append(ch)
        else:
            dropped.append(ch)
        i += 1

    # word-final inherent-schwa deletion (only if a vowel survives in the word)
    if not final_schwa and inherent_idx and inherent_idx[-1] == len(out) - 1:
        survivors = ''.join(out[:-1])
        if any(c in _OUT_VOWELS or c == TILDE for c in survivors):
            out.pop()
    return ''.join(out), dropped


def main():
    if len(sys.argv) > 1:
        print(translit(' '.join(sys.argv[1:])))
        return
    for line in sys.stdin:
        print(translit(line.rstrip('\n')))


if __name__ == '__main__':
    main()
