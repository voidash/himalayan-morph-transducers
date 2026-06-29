#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Devanagari -> King-romanisation transliterator for Dhimal (ISO 639-3: dhi).

Primary direction (the one the pipeline needs):  DEVANAGARI -> analyzer surface
so that the romanisation-built morphological analyzer (apertium-dhi) can be run
over the Dhimal New Testament (FCBH) Devanagari corpus.

The analyzer works in King (2009) romanisation as NORMALISED by dhi_build.conv()
(SIL/Webonary IPA -> analyzer surface):  modifier aspiration ʰ -> h, the dental
affricate /ts/ -> c, /tsʰ/ -> ch ; everything else passes through.  This module
therefore emits the ANALYZER-SURFACE romanisation directly (the conv() step is
baked into the maps below), so deva2ipa(word) is directly look-up-able.

The Devanagari<->romanisation correspondence is DERIVED and VALIDATED against the
7,057 aligned (Devanagari, King-IPA) pairs in the SIL Webonary dictionary
(dhimal-toolkit/.../dict_webonary_nep_dhi.jsonl, fields `dhimal` + `ipa`) and the
phonology of King (2009) "A Grammar of Dhimal".  The Dhimal-specific points that
fall out of that alignment (NOT shared with the Bantawa bridge) are:

  * INHERENT VOWEL = /ʌ/, not /a/.  Dhimal orthography (Webonary + the FCBH NT)
    systematically writes the FULL low vowel /a/ with the ा matra / आ, and leaves
    the reduced central vowel /ʌ/ unwritten (the inherent vowel):
        कस -> kʌs, खरम -> kʰʌrʌm (->khʌrʌm), अकरन -> ʌkʌrʌn.
    Word-final inherent /ʌ/ is DELETED (schwa deletion, as in the Bantawa
    bridge): कस -> kʌs (final स bare), गन -> gʌn.

  * GLOTTAL STOP /ʔ/ is WRITTEN — as independent अ + virama (् ), optionally
    followed by ZWNJ:  दोअ्हि -> doʔhi, भाअ्सिङ -> bʰaʔsiŋ (->bhaʔsiŋ),
    अ्लि -> ʔli.  This is the Dhimal-specific orthographic device; the Bantawa
    bridge could never recover /ʔ/ from orthography, Dhimal can.

  * VOWEL LENGTH /ː/ is written with VISARGA (ः ):  आःलि -> aːli, उःलि -> uːli,
    किंःकिपा -> kĩːkipa.

  * NASAL VOWELS ã ĩ õ ũ are written with CHANDRABINDU (ँ ) or ANUSVARA (ं );
    both nasalise the preceding vowel:  काँस -> kãs, सोंस -> sõs, उँःलि -> ũːli.
    (Only a/i/o/u nasalise — the analyzer inventory has ã ĩ õ ũ, no ẽ.)

  * AFFRICATES / GLIDE follow the SIL transcription baked through conv():
        च -> c   छ -> ch   ज -> dz   झ -> dzh   (analyzer surface)
        य (palatal glide /j/) -> j     व -> w
    The King (2009) glossary entries in the analyzer instead romanise the glide
    य as 'y' and the affricate ज as 'j'; that y~j / dz~j divergence is a known
    cross-source ambiguity handled OUTSIDE this deterministic core (the relaxed
    orthographic pass), never folded into the strict bridge.

  * RETROFLEXES are KEPT (ट ठ ड ढ -> ʈ ʈh ɖ ɖh), unlike the Bantawa bridge which
    collapsed them to dentals: Dhimal/SIL writes and contrasts them (अकट -> ʌkʌʈ).
"""

import sys
import argparse
import unicodedata

# ---------------------------------------------------------------------------
# Codepoints
# ---------------------------------------------------------------------------
VIRAMA      = "्"   # U+094D halanta: deletes the inherent vowel (coda)
ANUSVARA    = "ं"   # U+0902
CHANDRABINDU= "ँ"   # U+0901  vowel nasalisation
VISARGA     = "ः"   # U+0903  -> vowel length /ː/ in Dhimal
NUKTA       = "़"   # U+093C
ZWJ         = "‍"
ZWNJ        = "‌"
TILDE       = "̃"   # combining tilde -> nasalised vowel
LENGTH      = "ː"        # U+02D0

# Consonant letter -> analyzer-surface onset (inherent /ʌ/ added separately).
# Aspiration written 'h' (conv: ʰ->h); affricates च->c छ->ch ज->dz झ->dzh.
CONS = {
    "क": "k",  "ख": "kh", "ग": "g",  "घ": "gh", "ङ": "ŋ",
    "च": "c",  "छ": "ch", "ज": "dz", "झ": "dzh", "ञ": "n",
    "ट": "ʈ",  "ठ": "ʈh", "ड": "ɖ",  "ढ": "ɖh", "ण": "n",
    "त": "t",  "थ": "th", "द": "d",  "ध": "dh", "न": "n",
    "प": "p",  "फ": "ph", "ब": "b",  "भ": "bh", "म": "m",
    "य": "j",  "र": "r",  "ल": "l",  "ळ": "l",  "व": "w",
    "श": "s",  "ष": "s",  "स": "s",  "ह": "h",
    # nukta loan letters (rare; mapped for safety)
    "क़": "k", "ख़": "kh", "ग़": "g", "ज़": "dz", "ड़": "ɖ",
    "ढ़": "ɖh", "फ़": "ph", "य़": "j",
}

# Independent vowels.  (अ + virama is special-cased to /ʔ/ in the loop.)
INDEP_V = {
    "अ": "ʌ",  "आ": "a",  "इ": "i",  "ई": "i",  "उ": "u",
    "ऊ": "u",  "ऋ": "ri", "ए": "e",  "ऐ": "ai", "ओ": "o",
    "औ": "au", "ऌ": "li", "ॲ": "ʌ", "ऍ": "e", "ऑ": "o",
}

# Dependent vowel signs (matras) -> vowel (replaces the inherent /ʌ/).
MATRA = {
    "ा": "a",  "ि": "i",  "ी": "i",  "ु": "u",  "ू": "u",
    "ृ": "ri", "े": "e",  "ै": "ai", "ो": "o",  "ौ": "au",
    "ॅ": "e",  "ॉ": "o",  "ॆ": "e",  "ॊ": "o",
}

DIGITS = {chr(0x0966 + i): str(i) for i in range(10)}  # ० .. ९

INHERENT = "ʌ"


def _read_signs(s, i):
    """Consume any candrabindu/anusvara (nasal) + visarga (length) at index i.
    Returns (suffix, new_index) where suffix is the combining tilde and/or ː to
    append to the realised vowel just emitted."""
    n = len(s)
    nasal = length = False
    while i < n and s[i] in (CHANDRABINDU, ANUSVARA, VISARGA):
        if s[i] == VISARGA:
            length = True
        else:
            nasal = True
        i += 1
    suf = (TILDE if nasal else "") + (LENGTH if length else "")
    return suf, i


def _units(text):
    """Parse a Devanagari token into a flat unit list for schwa resolution.
    Each unit is (kind, txt):
        'C'  consonant onset/coda (incl. glottal ʔ)         — txt = romanisation
        'V'  realised vowel (matra/independent/nasalised)   — txt = vowel(+marks)
        'IV' inherent schwa (deletable)                     — txt = '' (resolved later)
        'X'  literal pass-through (space/punct/latin/digit) — txt = char
    """
    s = text.replace(ZWJ, "").replace(ZWNJ, "")
    units = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in CONS:
            units.append(["C", CONS[c]])
            i += 1
            if i < n and s[i] == NUKTA:
                i += 1
            if i < n and s[i] == VIRAMA:
                i += 1                               # coda: no vowel slot
                continue
            if i < n and s[i] in MATRA:
                v = MATRA[s[i]]
                i += 1
                suf, i = _read_signs(s, i)
                units.append(["V", v + suf])
            else:
                suf, j = _read_signs(s, i)
                if suf:                              # nasal/length on inherent ʌ
                    units.append(["V", INHERENT + suf])
                    i = j
                else:
                    units.append(["IV", ""])         # deletable inherent schwa
        elif c in INDEP_V:
            if c == "अ":                             # अ (+nukta) + virama = ʔ
                j = i + 1
                if j < n and s[j] == NUKTA:
                    j += 1
                if j < n and s[j] == VIRAMA:
                    units.append(["C", "ʔ"])
                    i = j + 1
                    continue
            v = INDEP_V[c]
            i += 1
            suf, i = _read_signs(s, i)
            units.append(["V", v + suf])
        elif c in MATRA:
            v = MATRA[c]                             # orphan matra: bare vowel
            i += 1
            suf, i = _read_signs(s, i)
            units.append(["V", v + suf])
        elif c in (CHANDRABINDU, ANUSVARA):
            # nasal mark with no base vowel in this token: nasalise last vowel
            if units and units[-1][0] == "V" and units[-1][1] and \
                    units[-1][1][-1] in "aiou":
                units[-1][1] += TILDE
            i += 1
        elif c == VISARGA:
            if units and units[-1][0] == "V" and units[-1][1] and \
                    units[-1][1][-1] in "aeiou":
                units[-1][1] += LENGTH
            else:
                units.append(["C", "h"])             # stray visarga -> h
            i += 1
        elif c in (VIRAMA, NUKTA):
            i += 1
        elif c in DIGITS:
            units.append(["X", DIGITS[c]])
            i += 1
        else:
            units.append(["X", c])                   # space/punct/latin/danda
            i += 1
    return units


def _resolve_schwas(units):
    """Apply Dhimal/Nepali schwa deletion to the inherent (IV) units, IN PLACE.
    Rule (right-to-left):
        * a word-final inherent schwa (after a consonant) is DELETED;
        * an inherent schwa deletes in the context  V C _ C V  — i.e. the
          consonant carrying it is immediately preceded by a realised vowel AND a
          realised vowel is reachable to its right (across the following
          consonant cluster).  Otherwise the schwa surfaces as /ʌ/.
    An 'X' literal boundary resets the word (its left/right contexts don't cross
    it), so multi-word strings are handled per word."""
    n = len(units)
    for k in range(n - 1, -1, -1):
        if units[k][0] != "IV":
            continue
        # right context, up to the next 'X' boundary (units to the right are
        # already resolved to 'V'/'D' since we scan right-to-left)
        right_vowel = right_cons = False
        for j in range(k + 1, n):
            kind = units[j][0]
            if kind == "X":
                break
            if kind == "V":
                right_vowel = True
                break
            if kind == "C":
                right_cons = True
            # 'D' (deleted schwa) contributes no segment -> skip
        # left context: the consonant carrying this schwa (unit[k-1]) is
        # immediately preceded by a realised/underlying vowel.
        left_vowel = (k - 2 >= 0 and units[k - 1][0] == "C"
                      and units[k - 2][0] in ("V", "IV"))
        if not right_vowel and not right_cons:
            units[k] = ["D", ""]                     # word-final schwa: delete
        elif right_vowel and left_vowel:
            units[k] = ["D", ""]                     # V C _ C V : delete
        else:
            units[k] = ["V", INHERENT]               # surface as /ʌ/


def deva2ipa(text):
    """Transliterate a Devanagari string to Dhimal analyzer-surface romanisation
    (deterministic, with Nepali/Hindi schwa deletion).  Output is NFC-normalised
    so nasal vowels are precomposed (a+U+0303 -> ã)."""
    units = _units(text)
    _resolve_schwas(units)
    out = "".join(txt for kind, txt in units if kind != "D")
    return unicodedata.normalize("NFC", out)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="Dhimal Devanagari -> King-romanisation transliterator")
    ap.add_argument("text", nargs="*",
                    help="text to transliterate (else read stdin)")
    args = ap.parse_args()
    if args.text:
        print(deva2ipa(" ".join(args.text)))
    else:
        for line in sys.stdin:
            sys.stdout.write(deva2ipa(line.rstrip("\n")) + "\n")


if __name__ == "__main__":
    main()
