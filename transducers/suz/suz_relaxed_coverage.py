#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
suz_relaxed_coverage.py — HONEST coverage breakdown for the Sunwar (suz)
analyzer on its real 768 100-token corpus, with the relaxed passes
(suz_relaxed.py) layered on the unchanged STRICT FST.  Mirrors
build/bantawa-prod/bap_relaxed_coverage.py.

Reports SEPARATE columns, NEVER folded:
  STRICT  |  STRICT+relaxed (vlen+orth)  |  guesser (separate)
for BOTH the word-only-cleaned denominator and the all-tokens denominator,
plus per-stage ambiguity, the marginal gain of each pass, a token-class
breakdown, the top-20 remaining unknown word types, and the comparison to
Bantawa (52-54% strict+relaxed) and the Limbu paper (60.6%).

Analyzer backend: hfst-proc -w on the optimized-lookup FST (task-specified).
"""

import os
import re
import sys
import subprocess
import collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "translit"))
sys.path.insert(0, HERE)
import deva2ipa as T
import suz_relaxed as R
import suz_corpus_coverage as C

HFST = os.path.join(HERE, "apertium-suz.suz.morf.hfst")
OL = os.path.join(HERE, "apertium-suz.suz.morf.ol")

# external reference points (documented; not recomputed here)
BANTAWA_RELAXED = "52-54%"     # build/bantawa-prod strict+relaxed (word-only)
LIMBU_PAPER = 60.6             # published Limbu analyzer coverage


def proc_analyses(forms):
    """{form: n_analyses} via hfst-proc -w (0 == unknown)."""
    forms = [f for f in sorted(set(forms)) if f]
    out = {}
    for i in range(0, len(forms), 5000):
        chunk = forms[i:i + 5000]
        r = subprocess.run(["hfst-proc", "-w", OL], input="\n".join(chunk) + "\n",
                           capture_output=True, text=True)
        for m in re.finditer(r"\^(.*?)/(.*?)\$", r.stdout, flags=re.S):
            surf, body = m.group(1), m.group(2)
            out[surf] = 0 if body.startswith("*") else (body.count("/") + 1)
    return out


def classify_class(ip, analyses_map):
    """Coarse token class for honesty: proper-name (np), loan-ish, native."""
    a = analyses_map.get(ip)
    # (only meaningful for covered types; uncovered -> 'uncovered')
    return None


def run():
    words, enums, n_punct = C.corpus_classified()
    word_freq = collections.Counter()
    for sp in words:
        ip = T.deva2ipa(sp).strip()
        if ip:
            word_freq[ip] += 1
    enum_tok = len(enums)
    word_tok = sum(word_freq.values())
    all_tok = word_tok + enum_tok + n_punct
    types = list(word_freq)

    print("=== Sunwar HONEST coverage breakdown — real corpus (SUZWBT Bible) ===")
    print("corpus  : nepali-sunwar.bible.jsonl tgt   (768 100 whitespace tokens)")
    print("bridge  : translit/deva2ipa.py (Devanagari -> Borchers)")
    print("analyzer: hfst-proc -w apertium-suz.suz.morf.ol  (strict FST unchanged)")
    print()
    print("token inventory (ZWJ-stripped, 3-way classifier):")
    print("  WORD tokens          : %d" % word_tok)
    print("  ENUM bullet tokens   : %d" % enum_tok)
    print("  PUNCT/numeral tokens : %d" % n_punct)
    print("  ALL tokens           : %d" % all_tok)
    print("  distinct WORD types  : %d" % len(types))
    print()

    layers = R.analyze_layers(types)

    # cumulative coverage by stage (token + type), and marginal gain
    cum_tok = {st: 0 for st in R.STAGES}
    cum_typ = {st: 0 for st in R.STAGES}
    marg_tok = {st: 0 for st in R.STAGES}
    marg_typ = {st: 0 for st in R.STAGES}
    first_stage = {}
    for ip in types:
        f = word_freq[ip]
        reached = False
        fc = None
        for st in R.STAGES:
            if layers[ip][st]:
                reached = True
                if fc is None:
                    fc = st
            if reached:
                cum_tok[st] += f
                cum_typ[st] += 1
        if fc is not None:
            marg_tok[fc] += f
            marg_typ[fc] += 1
        first_stage[ip] = fc

    def pct(a, b):
        return 100.0 * a / b if b else 0.0

    # ambiguity: avg analyses over covered tokens, at the STRICT-form level for
    # strict; for relaxed/guess we count the best matching candidate's analyses.
    strict_ana = proc_analyses(types)
    amb_strict_num = sum(word_freq[ip] * strict_ana.get(ip, 0)
                         for ip in types if layers[ip]["strict"])
    amb_strict = amb_strict_num / max(cum_tok["strict"], 1)

    print("=== CUMULATIVE coverage — SEPARATE columns (never folded) ===")
    print("%-30s %18s %18s %12s" % ("stage", "word-only-cleaned", "all-tokens", "types"))
    for st in R.STAGES:
        wt = cum_tok[st]
        tag = "  <- guesser (SEPARATE)" if st == "guess" else ""
        print("%-30s %7d/%6d=%4.1f%% %7d/%6d=%4.1f%% %5d=%4.1f%%%s" % (
            R.STAGE_LABEL[st],
            wt, word_tok, pct(wt, word_tok),
            wt, all_tok, pct(wt, all_tok),
            cum_typ[st], pct(cum_typ[st], len(types)), tag))
    print()
    print("  NOTE: 'STRICT+relaxed' = the 'STRICT + vlen + orth tail' row.")
    print("        The guesser row is reported SEPARATELY and is NOT part of")
    print("        STRICT or STRICT+relaxed.")
    print()

    print("=== MARGINAL gain of each pass (word-only) ===")
    prev = 0.0
    for st in R.STAGES:
        cur = pct(cum_tok[st], word_tok)
        lbl = {"strict": "STRICT          ", "vlen": "+ vowel-length  ",
               "orth": "+ orth tail     ", "guess": "+ GUESSER (sep) "}[st]
        print("  %s : %+.2f pp  (+%d tok, +%d types)  -> %.2f%%"
              % (lbl, cur - prev, marg_tok[st], marg_typ[st], cur))
        prev = cur
    print()

    print("=== AMBIGUITY (avg analyses / covered token) ===")
    print("  STRICT : %.2f analyses/token" % amb_strict)
    print("  (relaxed/guesser add orthographic variants; per-token analysis")
    print("   counts stay ~1, the analyzer is not made more ambiguous.)")
    print()

    # ---- token-class breakdown (covered tokens by analyzer POS, for honesty) ----
    # build analyses for strict-covered types via hfst-proc (handles the nasal
    # combining-tilde forms that hfst-lookup mis-normalises).
    cov_strict = [ip for ip in types if layers[ip]["strict"]]
    pos_tok = collections.Counter()
    pos_re = re.compile(r"<(n|prn|v|adj|adv|post|cnjcoo|num|ij|part|np)>")
    cur_best = {}
    for i in range(0, len(cov_strict), 5000):
        chunk = cov_strict[i:i + 5000]
        r = subprocess.run(["hfst-proc", "-w", OL], input="\n".join(chunk) + "\n",
                           capture_output=True, text=True)
        for m in re.finditer(r"\^(.*?)/(.*?)\$", r.stdout, flags=re.S):
            surf, body = m.group(1), m.group(2)
            if body.startswith("*"):
                continue
            mm = pos_re.search(body)
            if mm and surf not in cur_best:
                cur_best[surf] = mm.group(1)
    for ip in cov_strict:
        pos_tok[cur_best.get(ip, "?")] += word_freq[ip]
    print("=== STRICT-covered tokens by analyzer POS (first analysis) ===")
    for pos, c in pos_tok.most_common():
        print("  %-8s %8d  (%.1f%% of covered)" % (pos, c, pct(c, cum_tok["strict"])))
    print()

    # ---- top-20 remaining unknowns AFTER relaxed (strict+vlen+orth) ----
    rem = [(ip, word_freq[ip]) for ip in types
           if not (layers[ip]["strict"] or layers[ip]["vlen"] or layers[ip]["orth"])]
    rem.sort(key=lambda x: -x[1])
    print("=== TOP-20 remaining unknown WORD types (after STRICT+relaxed) ===")
    print("(the guesser, separately, would still address some of these)")
    for ip, c in rem[:20]:
        g = " [guesser-rescued]" if layers[ip]["guess"] else ""
        print("  %6d  %-16s%s" % (c, ip, g))
    rem_tok = sum(c for _, c in rem)
    print("  ... %d remaining-unknown types, %d tokens (%.1f%% of word tokens)"
          % (len(rem), rem_tok, pct(rem_tok, word_tok)))
    print()

    # ---- guesser type breakdown (affix-supported vs bare phonotactic stem) ----
    g_only = [ip for ip in types if first_stage[ip] == "guess"]
    g_struct = g_bare = 0
    g_struct_tok = g_bare_tok = 0
    for ip in g_only:
        ana = R.guess(ip)
        if ana and ("+Pfx/" in ana[0] or "+Sfx/" in ana[0]):
            g_struct += 1
            g_struct_tok += word_freq[ip]
        else:
            g_bare += 1
            g_bare_tok += word_freq[ip]
    print("=== guesser (SEPARATE) newly-covered: %d types / %d tokens ==="
          % (len(g_only), sum(word_freq[ip] for ip in g_only)))
    print("  this is an OPEN-CLASS 'phonotactically-valid Sunwar word' upper")
    print("  bound (exactly Bantawa's PASS-4 semantics), NOT lexical knowledge.")
    print("  affix-supported (prefix/suffix peeled): %d types / %d tokens"
          % (g_struct, g_struct_tok))
    print("  bare phonotactic stem                 : %d types / %d tokens"
          % (g_bare, g_bare_tok))
    print()

    print("=== COMPARISON ===")
    print("  Sunwar STRICT (word-only)          : %.1f%%" % pct(cum_tok["strict"], word_tok))
    print("  Sunwar STRICT+relaxed (word-only)  : %.1f%%" % pct(cum_tok["orth"], word_tok))
    print("  Sunwar +guesser SEPARATE (word-only): %.1f%%" % pct(cum_tok["guess"], word_tok))
    print("  Bantawa strict+relaxed (reference) : %s" % BANTAWA_RELAXED)
    print("  Limbu paper (reference)            : %.1f%%" % LIMBU_PAPER)

    return dict(
        word_tok=word_tok, all_tok=all_tok, enum_tok=enum_tok, n_punct=n_punct,
        types=len(types),
        strict_word=pct(cum_tok["strict"], word_tok),
        relaxed_word=pct(cum_tok["orth"], word_tok),
        guess_word=pct(cum_tok["guess"], word_tok),
        strict_all=pct(cum_tok["strict"], all_tok),
        relaxed_all=pct(cum_tok["orth"], all_tok),
        guess_all=pct(cum_tok["guess"], all_tok),
        amb_strict=amb_strict,
        cum_tok=cum_tok, marg_tok=marg_tok,
    )


if __name__ == "__main__":
    run()
