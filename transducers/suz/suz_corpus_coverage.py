#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
suz_corpus_coverage.py — STRICT NAIVE coverage of the Sunwar (suz) analyzer on
its REAL running corpus, mirroring build/bantawa-prod/bap_coverage.py.

Corpus: the 768 100-token SUZWBT Sunwar Bible, the `tgt` field of
rai-speech-toolkit/dialects/western/sunwar/parallel/nepali-sunwar.bible.jsonl
(the sunwar-hindi/-english pivot files carry the SAME tgt translation; nepali-
sunwar is the canonical 768 100-token copy).

Pipeline (per task spec):
  1. read the corpus tgt text
  2. STRIP zero-width joiners (U+200D, 195 795x — SIL writes every conjunct
     half-consonant as virama+ZWJ; not stripping shatters बाक्‍माक्‍त into
     बाक्/माक्/त, inflating the token count to 944 500 vs the true 750 132).
  3. CLASSIFY every whitespace token into WORD / ENUM bullet / PUNCT-NUMERAL
     (shared 3-way classifier, same shape as bap_coverage). ENUM and PUNCT are
     NON-WORDS, excluded from the WORD-ONLY denominator but kept in ALL-TOKENS.
  4. transliterate WORD spans Deva -> Borchers with translit/deva2ipa.py
  5. run the analyzer with `hfst-proc -w` on the OPTIMIZED-LOOKUP analyzer
     apertium-suz.suz.morf.ol (task-specified); a token is KNOWN iff its
     analysis is not the *-marked unknown passthrough.
  6. report STRICT word-only + all-tokens + type coverage, ambiguity, and the
     top-N unknown WORD types (for stem mining).

Usage:
  python3 suz_corpus_coverage.py [--unknowns N]
"""

import json
import os
import re
import subprocess
import sys
import collections

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "translit"))
import deva2ipa as T

HERE = os.path.dirname(os.path.abspath(__file__))
MORF_OL = os.path.join(HERE, "apertium-suz.suz.morf.ol")
MORF_HFST = os.path.join(HERE, "apertium-suz.suz.morf.hfst")
CORP = ("/Users/cdjk/github/llm/rai-speech-toolkit/dialects/western/sunwar/"
        "parallel/nepali-sunwar.bible.jsonl")

ZWJ, ZWNJ = "‍", "‌"
DEVA_RE = re.compile("[ऀ-ॣॱ-ॿ]+")
BASE_RE = re.compile("[ऄ-हक़-ॡॲ-ॿ]")
BASES = set(T.CONS) | set(T.INDEP_V)
VIRAMA = "्"
ENUM_CLOSERS = set(")]}")


def _is_single_akshara(span):
    bases = [c for c in span if c in BASES]
    if len(bases) != 1 or VIRAMA in span:
        return False
    return span[0] in BASES


def classify_tokens(text):
    """-> (word_spans, enum_spans, n_punct).  ZWJ/ZWNJ stripped first."""
    text = text.replace(ZWJ, "").replace(ZWNJ, "")
    words, enums, n_punct = [], [], 0
    for ws in text.split():
        if not BASE_RE.search(ws):
            n_punct += 1
            continue
        for m in DEVA_RE.finditer(ws):
            span = m.group(0)
            if not BASE_RE.search(span):
                continue
            nxt = ws[m.end()] if m.end() < len(ws) else ""
            if nxt in ENUM_CLOSERS and _is_single_akshara(span):
                enums.append(span)
            else:
                words.append(span)
    return words, enums, n_punct


def iter_texts():
    with open(CORP, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            t = json.loads(line).get("tgt", "")
            if t:
                yield t


def corpus_classified():
    words, enums, n_punct = [], [], 0
    for text in iter_texts():
        w, e, p = classify_tokens(text)
        words.extend(w)
        enums.extend(e)
        n_punct += p
    return words, enums, n_punct


def hfstproc_known(ipa_types):
    """Run `hfst-proc -w` on the .ol analyzer; return set of KNOWN input forms.
    Falls back to hfst-lookup if the .ol is missing."""
    if not ipa_types:
        return set()
    if os.path.exists(MORF_OL):
        # feed each form on its own line as a one-token stream
        stream = "\n".join(ipa_types) + "\n"
        res = subprocess.run(["hfst-proc", "-w", MORF_OL], input=stream,
                             capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError("hfst-proc failed: %s" % res.stderr)
        known = set()
        # output: ^surface/analysis$  (unknown -> ^surface/*surface$)
        for m in re.finditer(r"\^(.*?)/(.*?)\$", res.stdout, flags=re.S):
            surf, ana = m.group(1), m.group(2)
            if not ana.startswith("*"):
                known.add(surf)
        return known
    # fallback
    res = subprocess.run(["hfst-lookup", "-q", MORF_HFST],
                         input="\n".join(ipa_types) + "\n",
                         capture_output=True, text=True)
    known = set()
    for ln in res.stdout.splitlines():
        p = ln.split("\t")
        if len(p) >= 2 and not p[1].endswith("+?"):
            known.add(p[0])
    return known


def analyses(ipa_types):
    """hfst-lookup analyses (for ambiguity / type-class stats)."""
    res = subprocess.run(["hfst-lookup", "-q", MORF_HFST],
                         input="\n".join(ipa_types) + "\n",
                         capture_output=True, text=True)
    out = {}
    for ln in res.stdout.splitlines():
        p = ln.split("\t")
        if len(p) < 2:
            continue
        if p[1].endswith("+?"):
            out.setdefault(p[0], [])
        else:
            out.setdefault(p[0], []).append(p[1])
    return out


def run(dump_unknowns=0):
    words, enums, n_punct = corpus_classified()
    word_freq = collections.Counter()
    empty = 0
    for sp in words:
        ipa = T.deva2ipa(sp).strip()
        if ipa:
            word_freq[ipa] += 1
        else:
            empty += 1
    enum_freq = collections.Counter(T.deva2ipa(e).strip() for e in enums)

    types = sorted(set(word_freq) | set(enum_freq) - {""})
    known = hfstproc_known([t for t in types if t])
    ana = analyses([t for t in types if t])

    word_tok = sum(word_freq.values())
    word_known = sum(c for ip, c in word_freq.items() if ip in known)
    enum_tok = sum(enum_freq.values())
    all_tok = word_tok + empty + enum_tok + n_punct
    typ_known = sum(1 for ip in word_freq if ip in known)
    amb = (sum(len(ana.get(ip, [])) for ip in word_freq if ip in known)
           / max(typ_known, 1))

    def pct(a, b):
        return 100.0 * a / b if b else 0.0

    print("=== Sunwar STRICT naive coverage — real corpus (SUZWBT Bible) ===")
    print("corpus: nepali-sunwar.bible.jsonl tgt  (768 100 whitespace tokens)")
    print("analyzer: hfst-proc -w apertium-suz.suz.morf.ol  (optimized lookup)")
    print()
    print("--- token inventory (ZWJ-stripped, 3-way classifier) ---")
    print("WORD tokens             : %d  (+%d empty-translit)" % (word_tok, empty))
    print("ENUM bullet tokens      : %d" % enum_tok)
    print("PUNCT/numeral tokens    : %d" % n_punct)
    print("ALL tokens              : %d" % all_tok)
    print("distinct WORD types     : %d" % len(word_freq))
    print()
    print("--- STRICT coverage ---")
    print("WORD-ONLY  (token): %d / %d = %.1f%%" % (word_known, word_tok, pct(word_known, word_tok)))
    print("ALL-TOKENS (token): %d / %d = %.1f%%" % (word_known, all_tok, pct(word_known, all_tok)))
    print("TYPE             : %d / %d = %.1f%%" % (typ_known, len(word_freq), pct(typ_known, len(word_freq))))
    print("ambiguity (avg analyses / known type): %.2f" % amb)

    if dump_unknowns:
        unk = [(ip, c) for ip, c in word_freq.items() if ip not in known]
        unk.sort(key=lambda x: (-x[1], x[0]))
        path = os.path.join(HERE, "suz_corpus_unknowns.tsv")
        with open(path, "w", encoding="utf-8") as f:
            f.write("ipa\tfreq\n")
            for ip, c in unk:
                f.write("%s\t%d\n" % (ip, c))
        print("\nwrote %d unknown WORD types -> %s" % (len(unk), path))
        print("--- top %d unknown WORD types ---" % dump_unknowns)
        for ip, c in unk[:dump_unknowns]:
            print("  %6d  %s" % (c, ip))

    return dict(word_tok=word_tok, word_known=word_known, all_tok=all_tok,
                typ=len(word_freq), typ_known=typ_known)


if __name__ == "__main__":
    n = 0
    if "--unknowns" in sys.argv:
        i = sys.argv.index("--unknowns")
        n = int(sys.argv[i + 1]) if i + 1 < len(sys.argv) else 20
    run(dump_unknowns=n)
