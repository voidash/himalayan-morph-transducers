#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Devanagari <-> Doornenbal-IPA transliterator for Bantawa (ISO 639-3: bap).

Primary direction (the one the pipeline needs):  DEVANAGARI -> IPA
so that the IPA-built morphological analyzer (apertium-bap, dict
bantawa-english.dict.jsonl) can be run over the Devanagari CDC textbook /
UDHR corpora.

The Devanagari<->IPA correspondence is derived from:
  - Doornenbal (2009) "A Grammar of Bantawa", chapter 2 (Phonology) and
    section 2.4 (Nepali influence / orthography), notably:
      * Table 2.1 consonant inventory (p t k / b d g / pʰ tʰ kʰ / c cʰ j jʰ /
        m n ŋ / s h / w y r l), affricates written c / cʰ / j / jʰ.
      * §2.4.1: native coronal /t/ is written with the DENTAL letter; the
        retroflex letters are used only for (rare) Nepali loans. Eastern
        writers (the CDC textbook) nevertheless use the RETROFLEX letters
        ट/ठ/ड/ढ for native /t tʰ d dʰ/. Confirmed empirically: टोक्मा,
        टेन -> dict has 'tokma', 'ten' (dental), NOT 'ʈokma'/'ʈen'.
        => collapse retroflex -> dental for corpus coverage.
      * §2.4.2: inherent short /a/ is realised [ə]; Doornenbal writes 'a' in
        native words (2247x) and 'ə' only in some loans (50x). Devanagari
        cannot distinguish them, so inherent vowel -> 'a'.
      * §2.4.2 + (69): the high central vowel /ɨ/ has NO settled Devanagari
        symbol (proposed a-with-low-dot or u-with-low-dot, U+0323/nukta).
        The corpora contain NO such marks, so /ɨ/ is orthographically
        invisible and is NOT recoverable (rendered as a/u/i as written).
      * §2.1.3: the glottal stop ʔ is a syllable-boundary filler / coda
        allophone of p t k; it is NOT written in Devanagari and cannot be
        inserted from orthography.
  - Empirical inspection of corpus bytes:
      * dialects/central/bantawa/mono/bantawa.cdc-textbook.jsonl
      * data/raw/udhr/bap.ocr.txt
    Codepoint census: no ZWJ/ZWNJ in the textbook (2 ZWNJ in the UDHR ocr,
    stripped); anusvara ं is dominantly written immediately before NGA
    ("ंङ", 526x) as a redundant spelling of coda /ŋ/ (यंङ -> dict 'yaŋ').

The IPA inventory targeted is exactly the one used by the dict / analyzer:
  consonants p t k b d g  pʰ tʰ kʰ  c cʰ j jʰ  m n ŋ  s h  w y r l
  (+ rare loan retroflex ʈ ɖ ɳ kept only on the reverse side)
  vowels a e i o u ɨ (ə in loans)  with nasalization V+U+0303 (ã, ĩ ...)
  glottal stop ʔ (never produced from Devanagari).
"""

import sys
import argparse

# ---------------------------------------------------------------------------
# Codepoints
# ---------------------------------------------------------------------------
VIRAMA      = "्"   # ्   halanta: deletes the inherent vowel (coda)
ANUSVARA    = "ं"   # ं   homorganic nasal
CHANDRABINDU= "ँ"   # ँ   vowel nasalization
VISARGA     = "ः"   # ः
NUKTA       = "़"   # ़
ZWJ         = "‍"
ZWNJ        = "‌"
TILDE       = "̃"   # combining tilde  -> nasalized vowel
ASP         = "ʰ"   # ʰ  modifier letter small h

# Consonant letter -> IPA onset (inherent /a/ is added separately).
# Retroflex series is COLLAPSED to dental (see module docstring).
CONS = {
    "क": "k",  "ख": "k"+ASP, "ग": "g",  "घ": "g"+ASP, "ङ": "ŋ",  # क ख ग घ ङ
    "च": "c",  "छ": "c"+ASP, "ज": "j",  "झ": "j"+ASP, "ञ": "n",  # च छ ज झ ञ
    "ट": "t",  "ठ": "t"+ASP, "ड": "d",  "ढ": "d"+ASP, "ण": "n",  # ट ठ ड ढ ण (retroflex->dental)
    "त": "t",  "थ": "t"+ASP, "द": "d",  "ध": "d"+ASP, "न": "n",  # त थ द ध न
    "प": "p",  "फ": "p"+ASP, "ब": "b",  "भ": "b"+ASP, "म": "m",  # प फ ब भ म
    "य": "y",  "र": "r",  "ल": "l",  "ळ": "l",  "व": "w",          # य र ल ळ व
    "श": "s",  "ष": "s",  "स": "s",  "ह": "h",                          # श ष स ह
    # nukta loan letters (not in corpus, mapped for safety)
    "क़": "k", "ख़": "k"+ASP, "ग़": "g", "ज़": "j", "ड़": "d",
    "ढ़": "d"+ASP, "फ़": "p"+ASP, "य़": "y",
}

# Independent vowels.
INDEP_V = {
    "अ": "a",  "आ": "a",  "इ": "i",  "ई": "i",  "उ": "u",  # अ आ इ ई उ
    "ऊ": "u",  "ऋ": "ri", "ए": "e",  "ऐ": "ai", "ओ": "o",  # ऊ ऋ ए ऐ ओ
    "औ": "o",  "ऌ": "li", "ॲ": "a",                                   # औ ऌ ऎ-ish
}

# Dependent vowel signs (matras) -> IPA vowel (replaces the inherent /a/).
MATRA = {
    "ा": "a",  "ि": "i",  "ी": "i",  "ु": "u",  "ू": "u",  # ा ि ी ु ू
    "ृ": "ri", "े": "e",  "ै": "ai", "ो": "o",  "ौ": "o",  # ृ े ै ो ौ
    "ॅ": "e",  "ॉ": "o",                                                   # ॅ ॉ
}

DIGITS = {chr(0x0966 + i): str(i) for i in range(10)}  # ० .. ९

VELAR_CONS  = set("कखगघङक़ख़ग़")          # क ख ग घ ङ (+nukta)
LABIAL_CONS = set("पफबभमफ़")                      # प फ ब भ म
NASAL_CONS  = set("ङञणनम")                            # ङ ञ ण न म


def _next_consonant(s, i):
    """Return the first base consonant letter at/after index i, or None."""
    n = len(s)
    while i < n:
        c = s[i]
        if c in CONS:
            return c
        if c in (ANUSVARA, CHANDRABINDU, NUKTA, VIRAMA):
            i += 1
            continue
        return None
    return None


_DEVA_ATTACHING = None  # set after MATRA defined


def _word_final_consonant(s, i):
    """True if the consonant whose vowel slot starts at index i is word-final,
    i.e. there is no following character that would attach to this akshara
    (matra / virama / anusvara / candrabindu / nukta) and no following
    Devanagari letter continuing the word.  Space, punctuation, danda, digits
    and end-of-string all count as a word boundary."""
    if i >= len(s):
        return True
    c = s[i]
    if c in MATRA or c in (VIRAMA, ANUSVARA, CHANDRABINDU, NUKTA):
        return False
    if c in CONS or c in INDEP_V:
        return False
    return True


def _anusvara_nasal(s, i):
    """IPA for an anusvara at index i (i points AT the anusvara).

    Homorganic with the following base consonant.  If that consonant is
    itself a nasal (esp. the very common ंङ spelling of coda /ŋ/) the
    anusvara is redundant and is dropped (the nasal letter carries it).
    Word-final / pre-vowel anusvara -> ŋ (Bantawa default coda nasal; this
    is an orthographic ambiguity, see report).
    """
    nxt = _next_consonant(s, i + 1)
    if nxt is None:
        return "ŋ"            # final / before vowel: default, ambiguous
    if nxt in NASAL_CONS:
        return ""             # redundant (ंङ -> ŋ, ंम -> m, ंन -> n ...)
    if nxt in VELAR_CONS:
        return "ŋ"
    if nxt in LABIAL_CONS:
        return "m"
    return "n"                # dental / retroflex / palatal / glide / etc.


def deva2ipa(text):
    """Transliterate a Devanagari string to Doornenbal-IPA (deterministic)."""
    s = text.replace(ZWJ, "").replace(ZWNJ, "")
    out = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]

        if c in CONS:
            out.append(CONS[c])
            i += 1
            # optional nukta right after the consonant: ignore (already mapped)
            if i < n and s[i] == NUKTA:
                i += 1
            if i < n and s[i] == VIRAMA:
                # coda consonant: no vowel; consume virama, continue cluster
                i += 1
                continue
            # vowel of this akshara: matra, else inherent /a/
            if i < n and s[i] in MATRA:
                vowel = MATRA[s[i]]
                i += 1
                out.append(vowel)
                i = _emit_post_vowel_signs(s, i, out)
            elif _word_final_consonant(s, i):
                # Word-final inherent vowel is deleted (Nepali/Hindi-style schwa
                # deletion; the textbook omits the final virama). The bare final
                # consonant is a coda: टेन->ten, दुङ->duŋ, यंङ->yaŋ.  An explicit
                # final /a/ is always written with the ा matra (चामा->cama).
                pass
            else:
                out.append("a")
                i = _emit_post_vowel_signs(s, i, out)

        elif c in INDEP_V:
            out.append(INDEP_V[c])
            i += 1
            i = _emit_post_vowel_signs(s, i, out)

        elif c in MATRA:
            # orphan matra (OCR-garbled cluster, e.g. भ्ारा): no consonant to
            # attach to. Emit the bare vowel rather than leak Devanagari.
            out.append(MATRA[c])
            i += 1
            i = _emit_post_vowel_signs(s, i, out)

        elif c == CHANDRABINDU:
            # nasalization with no preceding base in this token: attach tilde
            out.append(TILDE)
            i += 1

        elif c == ANUSVARA:
            # anusvara with no preceding base (OCR/segmentation noise) -> drop,
            # unless it can still be homorganic to a following consonant.
            nas = _anusvara_nasal(s, i)
            out.append(nas)
            i += 1

        elif c == VIRAMA:
            i += 1                       # stray virama
        elif c == NUKTA:
            i += 1
        elif c == VISARGA:
            out.append("h")              # rare; visarga -> h
            i += 1
        elif c in DIGITS:
            out.append(DIGITS[c])
            i += 1
        else:
            out.append(c)                # space, punctuation, latin, danda ...
            i += 1
    return "".join(out)


def _emit_post_vowel_signs(s, i, out):
    """After a vowel has been emitted at out[-1], consume any candrabindu /
    anusvara that modify it.  Returns the new index."""
    n = len(s)
    # candrabindu -> nasalize the vowel just emitted (combining tilde)
    while i < n and s[i] == CHANDRABINDU:
        out.append(TILDE)
        i += 1
    if i < n and s[i] == ANUSVARA:
        nas = _anusvara_nasal(s, i)
        if nas:
            out.append(nas)
        i += 1
    # candrabindu may also trail an anusvara in noisy text
    while i < n and s[i] == CHANDRABINDU:
        out.append(TILDE)
        i += 1
    return i


# ---------------------------------------------------------------------------
# Reverse direction  IPA -> Devanagari  (best-effort, used for round-trip
# validation and for generating expected orthography).  Retroflex / ɨ / ə / ʔ
# are intentionally lossy on the forward side, so they will not round-trip;
# every other symbol round-trips exactly.
# ---------------------------------------------------------------------------
IPA_VOWELS = {"a", "e", "i", "o", "u", "ɨ", "ə", "ī", "ū"}
_VOWEL_NORM = {"ī": "i", "ū": "u", "ə": "a", "ɨ": "a"}  # lossy collapses

C2D = {
    "k": "क", "k"+ASP: "ख", "g": "ग", "g"+ASP: "घ", "ŋ": "ङ",
    "c": "च", "c"+ASP: "छ", "j": "ज", "j"+ASP: "झ",
    "t": "त", "t"+ASP: "थ", "d": "द", "d"+ASP: "ध", "n": "न",
    "p": "प", "p"+ASP: "फ", "b": "ब", "b"+ASP: "भ", "m": "म",
    "y": "य", "r": "र", "l": "ल", "w": "व", "s": "स", "h": "ह",
    # loan retroflex (reverse keeps them; forward re-reads them as dentals)
    "ʈ": "ट", "ʈ"+ASP: "ठ", "ɖ": "ड", "ɖ"+ASP: "ढ", "ɳ": "ण",
}
INDEPV_D = {"a": "अ", "i": "इ", "u": "उ", "e": "ए", "o": "ओ"}
MATRA_D  = {"a": "ा", "i": "ि", "u": "ु", "e": "े", "o": "ो"}  # medial 'a' = inherent


def _tokenize_ipa(s):
    """Split IPA into (kind, base, nasal) units. kind in {'C','V','LIT'}."""
    units = []
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if ch == "ʔ":
            i += 1                       # glottal stop: not writable -> drop
            continue
        if ch in IPA_VOWELS:
            base = _VOWEL_NORM.get(ch, ch)
            i += 1
            nasal = False
            if i < n and s[i] == TILDE:
                nasal = True
                i += 1
            units.append(("V", base, nasal))
        elif ch in ("k", "g", "c", "j", "t", "d", "p", "b", "ŋ", "n", "m",
                    "y", "r", "l", "w", "s", "h", "ʈ", "ɖ", "ɳ"):
            base = ch
            if i + 1 < n and s[i + 1] == ASP:
                base += ASP
                i += 1
            i += 1
            units.append(("C", base, False))
        else:
            units.append(("LIT", ch, False))
            i += 1
    return units


def ipa2deva(text):
    """Best-effort IPA -> Devanagari (akshara reconstruction)."""
    units = _tokenize_ipa(text)
    out = []
    i, n = 0, len(units)
    while i < n:
        kind, base, nasal = units[i]
        if kind == "C":
            letter = C2D.get(base, "")
            if i + 1 < n and units[i + 1][0] == "V":
                _, v, vnasal = units[i + 1]
                out.append(letter)
                # Word-final /a/ must be written with the ा matra so the
                # schwa-deleting forward map keeps it (चामा -> cama); medial /a/
                # stays inherent (bare consonant).
                v_is_final = (i + 2 >= n) or (units[i + 2][0] == "LIT")
                if v != "a" or v_is_final:
                    out.append(MATRA_D.get(v, ""))
                if vnasal:
                    out.append(CHANDRABINDU)
                i += 2
            else:
                out.append(letter + VIRAMA)   # coda / cluster
                i += 1
        elif kind == "V":
            out.append(INDEPV_D.get(base, ""))
            if nasal:
                out.append(CHANDRABINDU)
            i += 1
        else:
            out.append(base)
            i += 1
    return "".join(out)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Bantawa Devanagari<->IPA transliterator")
    ap.add_argument("-r", "--reverse", action="store_true",
                    help="IPA -> Devanagari instead of Devanagari -> IPA")
    ap.add_argument("text", nargs="*", help="text to transliterate (else read stdin)")
    args = ap.parse_args()
    fn = ipa2deva if args.reverse else deva2ipa
    if args.text:
        print(fn(" ".join(args.text)))
    else:
        for line in sys.stdin:
            sys.stdout.write(fn(line.rstrip("\n")) + "\n")


if __name__ == "__main__":
    main()
