#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Devanagari -> analyzer-transcription bridge for Sunwar (ISO 639-3: suz).

Primary direction (the one the coverage pipeline needs):  DEVANAGARI -> the
Borchers (2008) romanisation that the morphological analyzer apertium-suz is
built on.  We keep the function name `deva2ipa` for parity with the Bantawa
bridge (build/bantawa-prod/translit/deva2ipa.py); for Sunwar the analyzer's
"IPA" is Borchers' Latin transcription (a e i o u, long ā ē ī ō ū, nasal ã ẽ ...,
plus ṅ ʃ ʔ ḷ ñ and the retroflex ṭ ḍ ṇ).

WHY a bridge at all:  the 768 100-token running corpus
(rai-speech-toolkit/.../sunwar/parallel/nepali-sunwar.bible.jsonl, the SUZWBT
translation) is in SIL Devanagari, but the analyzer's lexicon was assembled by
transliterating the SIL Nepali-Sunwar dictionary with THIS SAME map (see
suz_lexicon.parse_sil -> suz_translit).  So the bridge is what makes the corpus
and the lexicon land in one alphabet; it must be byte-for-byte consistent with
the map used to build the lexicon (verified by validate.py, which checks that
deva2ipa reproduces suz_translit on every SIL headword + every corpus type).

The Devanagari<->Borchers correspondence is DERIVED, not assumed, from:

  * Borchers (2008) "A Grammar of Sunwar", chapter 2 (Phonology) and chapter 3
    (The writing system), read out of
    nllb-better/.../Sunuwar__A_Grammar_of_Sunwar_...pdf:
      - §2.2  "Sunwar has eleven vowel phonemes": short a e i o u, the long
        series ā ē ī ō ū, and nasalised vowels.  Borchers writes length and
        nasalisation explicitly; there is NO barred-i / high-central vowel
        symbol in his inventory (contrast Bantawa /ɨ/), so Sunwar has no
        orthographically-invisible central vowel to restore in the strict pass.
        SIL Devanagari marks length with ी ू ा etc.; the lexicon does not always
        agree, so vowel length is the dominant ORTHOGRAPHIC ambiguity and is
        handled in the SEPARATE relaxed pass (suz_relaxed.py), never in strict.
      - §2.4.3  the former bilabial implosive is transcribed ʔ by Borchers and,
        he notes, "in written Sunwar the implosive /ʔ/ appears as व़" (va+nukta),
        e.g. व़ाक्से = ʔākʃe 'fish'.  BUT he also states the implosive occurs
        ONLY word-initially, and the running corpus has NO word-initial व़ at all
        (census: 481 व़-types, all coda/medial).  Empirically (build log) reading
        coda व़ as ʔ covers 0 tokens while reading it as w covers 9015; the SIL
        lexicon itself spells these stems with w (136 entries vs 7 Borchers ʔ-
        stems).  STRICT therefore maps व़ -> w (lexicon-consistent); the
        word-initial ʔ reading is offered only in the relaxed pass.
      - §2.4.2 / §2.1  short /a/ is realised [ə]/[ʌ]; Devanagari cannot separate
        them, so the inherent vowel is written 'a'.  Word-final inherent /a/ is
        deleted (Nepali-style schwa deletion: दुम -> dum, not duma).
      - the glottal stop [ʔ] also occurs as a coda; SIL writes it with क् (e.g.
        ni?si '2' = निक्‍सि), i.e. it is not separable from coda /k/ in the
        orthography and is read as k.
  * Empirical census of the corpus bytes (build/suz-prod, codepoint census):
      - U+200D ZWJ occurs 195 795x: SIL writes every half-consonant of a
        conjunct as virama + ZWJ (बाक्‍माक्‍त "was", दुम्‍माक्‍त "became").  ZWJ is a
        pure rendering hint and is STRIPPED first; the virama it follows still
        marks the consonant as a coda (no inherent vowel).  Stripping ZWJ before
        span extraction is essential — otherwise conjunct words shatter into
        fragments (944 500 spurious spans vs 750 132 real word spans).
      - no candrabindu ँ in the corpus; nasalisation is written ONLY with
        anusvara ं (66 988x) -> tilde on the preceding vowel, else ṅ.
      - retroflex ट ठ ड ढ ण appear in Nepali loans; Borchers keeps the contrast
        (ṭ ṭh ḍ ḍh ṇ).  nukta on ढ/ड (ढ़ ड़, 3242x, e.g. चढ़े- 'offer sacrifice')
        is the Nepali flap; the nukta is dropped and the base letter kept.
      - the paired ‘ ’ (1925x each) are quotation marks here (equal counts), not
        the word-initial SIL tone diacritic of the dictionary file; dropped as
        punctuation either way.
"""

import sys
import argparse
import unicodedata

# ---------------------------------------------------------------------------
# Codepoints
# ---------------------------------------------------------------------------
VIRAMA      = "्"   # U+094D halanta: deletes the inherent vowel (coda/cluster)
ANUSVARA    = "ं"   # U+0902
CANDRABINDU = "ँ"   # U+0901
NUKTA       = "़"   # U+093C
ZWJ         = "‍"
ZWNJ        = "‌"
TILDE       = "̃"   # U+0303 combining tilde -> nasalised vowel (Borchers ã ẽ ...)

# Independent vowels -> Borchers romanisation (length kept; see relaxed pass).
INDEP_V = {
    "अ": "a",  "आ": "ā",  "इ": "i",  "ई": "ī",  "उ": "u",  "ऊ": "ū",
    "ऋ": "ri", "ए": "e",  "ऐ": "ai", "ओ": "o",  "औ": "au",
}

# Dependent vowel signs (mātrās) -> Borchers vowel (replaces the inherent /a/).
MATRA = {
    "ा": "ā",  "ि": "i",  "ी": "ī",  "ु": "u",  "ू": "ū",
    "ृ": "ri", "े": "e",  "ै": "ai", "ो": "o",  "ौ": "au",
}

# Consonant letter -> Borchers onset (inherent /a/ is added separately).
# Retroflex series is KEPT distinct (Nepali loans); श/ष -> ʃ; व -> w.
CONS = {
    "क": "k",  "ख": "kh", "ग": "g",  "घ": "gh", "ङ": "ṅ",
    "च": "c",  "छ": "ch", "ज": "j",  "झ": "jh", "ञ": "ñ",
    "ट": "ṭ",  "ठ": "ṭh", "ड": "ḍ",  "ढ": "ḍh", "ण": "ṇ",
    "त": "t",  "थ": "th", "द": "d",  "ध": "dh", "न": "n",
    "प": "p",  "फ": "ph", "ब": "b",  "भ": "bh", "म": "m",
    "य": "y",  "र": "r",  "ल": "l",  "व": "w",  "ळ": "l",
    "श": "ʃ",  "ष": "ʃ",  "स": "s",  "ह": "h",
}

DIGITS = {chr(0x0966 + i): str(i) for i in range(10)}  # ० .. ९

# characters that carry no segmental content -> dropped.  The nukta is dropped
# here (the base letter is kept: व़ -> w, ढ़ -> ḍh, ड़ -> ḍ), matching the map the
# analyzer lexicon was built with.
DROP = {
    ZWJ, ZWNJ, NUKTA,
    "‘", "’",   # ‘ ’  quotation marks / SIL tone diacritic
    "​", "﻿",   # zero-width space / BOM
    "॑", "॒",   # Devanagari stress/accent marks
}

_OUT_VOWELS = set("aāeēiīoōuūãẽĩõũ")


def _is_vowel_tail(piece):
    return bool(piece) and piece[-1] in _OUT_VOWELS


def deva2ipa(text, final_schwa=False):
    """Devanagari (SIL Sunwar) -> Borchers romanisation (deterministic).

    final_schwa=False (default) deletes a word-final inherent /a/ — but only if a
    vowel still survives in the word (Sunwar/Nepali schwa deletion: दुम -> dum)."""
    out, _ = deva2ipa_strict(text, final_schwa=final_schwa)
    return out


def deva2ipa_strict(text, final_schwa=False):
    """Like deva2ipa() but also returns the list of UNMAPPED glyphs (excluding
    the intentional DROP set) so callers can reject dirty entries."""
    s = unicodedata.normalize("NFC", text).replace(ZWJ, "").replace(ZWNJ, "")
    out = []
    inherent_idx = []          # indices into `out` that hold an inherent /a/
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
            # optional nukta directly after the consonant: already handled by
            # DROP, but skip it here so the vowel slot is read correctly.
            if j < n and s[j] == NUKTA:
                j += 1
            if j < n and s[j] == VIRAMA:
                i = j + 1                      # coda / cluster: no inherent vowel
                continue
            if j < n and s[j] in MATRA:
                out.append(MATRA[s[j]])
                i = j + 1
                i = _emit_post_vowel_signs(s, i, out)
                continue
            inherent_idx.append(len(out))      # remember this inherent /a/
            out.append("a")
            i = j
            i = _emit_post_vowel_signs(s, i, out)
            continue
        if ch in INDEP_V:
            out.append(INDEP_V[ch])
            i += 1
            i = _emit_post_vowel_signs(s, i, out)
            continue
        if ch in MATRA:
            # orphan matra (segmentation noise): emit the bare vowel.
            out.append(MATRA[ch])
            i += 1
            i = _emit_post_vowel_signs(s, i, out)
            continue
        if ch in (ANUSVARA, CANDRABINDU):
            if _is_vowel_tail(out[-1] if out else ""):
                out.append(TILDE)              # nasalised vowel
            else:
                out.append("ṅ")               # syllabic / pre-stop nasal
            i += 1
            continue
        if ch in DIGITS:
            out.append(DIGITS[ch])
            i += 1
            continue
        if ch.isspace():
            out.append(" ")
            i += 1
            continue
        # latin already / punctuation / unknown
        if ord(ch) < 0x80 and (ch.isalpha() or ch.isdigit()):
            out.append(ch)
        elif 0x0900 <= ord(ch) <= 0x097F:
            dropped.append(ch)                 # unmapped Devanagari -> record
        else:
            dropped.append(ch)
        i += 1

    # word-final inherent-schwa deletion (only if a vowel survives in the word)
    if not final_schwa and inherent_idx and inherent_idx[-1] == len(out) - 1:
        survivors = "".join(out[:-1])
        if any(c in _OUT_VOWELS or c == TILDE for c in survivors):
            out.pop()
    return "".join(out), dropped


def _emit_post_vowel_signs(s, i, out):
    """Consume candrabindu / anusvara that modify the vowel just emitted."""
    n = len(s)
    while i < n and s[i] == CANDRABINDU:
        out.append(TILDE)
        i += 1
    if i < n and s[i] == ANUSVARA:
        if _is_vowel_tail(out[-1] if out else ""):
            out.append(TILDE)
        else:
            out.append("ṅ")
        i += 1
    while i < n and s[i] == CANDRABINDU:
        out.append(TILDE)
        i += 1
    return i


def main():
    ap = argparse.ArgumentParser(
        description="Sunwar Devanagari -> Borchers-romanisation transliterator")
    ap.add_argument("text", nargs="*", help="text to transliterate (else stdin)")
    args = ap.parse_args()
    if args.text:
        print(deva2ipa(" ".join(args.text)))
    else:
        for line in sys.stdin:
            sys.stdout.write(deva2ipa(line.rstrip("\n")) + "\n")


if __name__ == "__main__":
    main()
