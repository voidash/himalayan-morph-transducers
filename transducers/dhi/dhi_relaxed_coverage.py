#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dhi_relaxed_coverage.py — HONEST coverage breakdown for the Dhimal NT, with the
relaxed orthographic-restoration passes + the SEPARATE guesser (dhi_relaxed.py)
layered on the STRICT FST.  Mirrors build/bantawa-prod/bap_relaxed_coverage.py.

Reports SEPARATE columns, never folded:
  * STRICT  ->  STRICT+Roman  ->  STRICT+Roman+Schwa (= STRICT+relaxed)  ->  +GUESSER
  * each as word-only (denominator excludes enum/punct) AND all-tokens
  * ambiguity per token (avg #analyses over covered tokens) at each stage
  * marginal gain (pp + tokens) of each pass
  * coverage by token class (native / Nepali-loan-or-name) — the dominant gap
  * top-20 remaining unknowns AFTER relaxed (true lexical gap, guesser excluded)

Tokenisation + 3-way classifier are shared with dhi_coverage.py (identical to
the Bantawa harness).  The relaxed passes WRAP the unchanged strict FST.
"""

import json
import os
import re
import sys
import collections

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                'translit'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deva2ipa as T
import dhi_relaxed as R
import dhi_coverage as C

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS = C.CORPUS

# any analyzer-surface char a legitimate Dhimal form may contain
IPA_OK = set('abcdefghijklmnoprstuwyz') | set('ŋʔːʈɖʌəãĩõũ') | set('̃')

STAGES = R.STAGES                       # ['strict','roman','schwa','guess']
STAGE_LABEL = {
    'strict': 'STRICT',
    'roman':  'STRICT + Roman (y~j/dz~j)',
    'schwa':  'STRICT + Roman + Schwa  [= STRICT+relaxed]',
    'guess':  'with GUESSER (SEPARATE)',
}
RELAXED_LAST = 'schwa'                   # last orthographic (non-guesser) stage


def first_covered_stage(layers):
    for st in STAGES:
        if layers[st]:
            return st
    return None


# ---------------------------------------------------------------------------
# Nepali-side loan / proper-name signal (heuristic, parallel 'nepali' field)
# ---------------------------------------------------------------------------
def load_nepali_ipa(min_freq=2):
    """Transliterate the NEPALI side of the parallel NT with the SAME deva2ipa
    map; keep forms with corpus frequency >= min_freq.  APPROXIMATE (the bridge
    is tuned for Dhimal orthography, and Nepali schwa/retroflex differ), so this
    is a heuristic loan/proper-name signal, not ground truth."""
    freq = collections.Counter()
    with open(CORPUS, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            nep = json.loads(line).get('nepali', '') or ''
            for ws in nep.split():
                for span in C.DEVA_RE.findall(ws):
                    if C.BASE_RE.search(span):
                        ipa = T.deva2ipa(span).strip()
                        if ipa:
                            freq[ipa] += 1
    return {ip for ip, c in freq.items() if c >= min_freq}


def classify(ipa, nep_set):
    if not ipa or any(ch not in IPA_OK for ch in ipa):
        return 'translit-fail'
    if ipa in nep_set:
        return 'nepali-loan/name'
    return 'native'


def run():
    words, enums, n_punct = C.corpus_classified()
    ipa_freq = collections.Counter()
    for w in words:
        ipa_freq[T.deva2ipa(w).strip()] += 1
    types = [ip for ip in ipa_freq if ip != '']
    empty_tok = ipa_freq.get('', 0)

    word_tok_total = sum(ipa_freq.values())
    enum_tok = len(enums)
    all_tok_total = word_tok_total + enum_tok + n_punct

    print('=== Dhimal NT corpus token inventory ===')
    print('corpus: bible_nep_dhi.jsonl (FCBH NT, dhimal field)')
    print('word-token occurrences   : %d' % word_tok_total)
    print('enumerator-bullet tokens : %d  (non-word; excl. from word denom)'
          % enum_tok)
    print('punct/numeral tokens     : %d' % n_punct)
    print('all-token occurrences    : %d' % all_tok_total)
    print('distinct word IPA types  : %d  (+%d empty-translit occ.)'
          % (len(types), empty_tok))
    print()

    layers = R.analyze_layers(types)

    nep_set = load_nepali_ipa()
    sys.stderr.write('Nepali loan/name signal set: %d forms\n' % len(nep_set))

    cum_cov_tok = {st: 0 for st in STAGES}
    cum_cov_typ = {st: 0 for st in STAGES}
    marginal_tok = {st: 0 for st in STAGES}
    marginal_typ = {st: 0 for st in STAGES}
    ambig_tok_num = {st: 0 for st in STAGES}
    class_tok = collections.Counter()
    class_cov_tok = {st: collections.Counter() for st in STAGES}

    for ip in types:
        f = ipa_freq[ip]
        cls = classify(ip, nep_set)
        class_tok[cls] += f
        L = layers[ip]
        fc = first_covered_stage(L)
        seen = set()
        cum_ana = {}
        for st in STAGES:
            for a in L[st]:
                seen.add(a)
            cum_ana[st] = len(seen)
        if fc is not None:
            marginal_tok[fc] += f
            marginal_typ[fc] += 1
        reached = False
        for st in STAGES:
            if L[st]:
                reached = True
            if reached:
                cum_cov_tok[st] += f
                cum_cov_typ[st] += 1
                class_cov_tok[st][cls] += f
                ambig_tok_num[st] += f * cum_ana[st]

    class_tok['translit-fail'] += empty_tok

    pct = lambda n, d: 100.0 * n / d if d else 0.0
    wd, ad = word_tok_total, all_tok_total

    print('=== STRICT cleanliness note ===')
    print('All passes wrap the strict FST in Python; the FST itself is unchanged,')
    print('so dhi_audit.py (garbage/illicit) is unaffected.  The GUESSER is a')
    print('SEPARATE pass, reported in its own column and never folded in.')
    print()

    print('=== CUMULATIVE coverage (token-weighted) — SEPARATE columns ===')
    print('%-44s %14s %14s %12s' %
          ('stage', 'word-only', 'all-tokens', 'types'))
    for st in STAGES:
        wt = cum_cov_tok[st]
        print('%-44s %5d/%6d=%4.1f%% %5d/%6d=%4.1f%% %5d/%5d=%4.1f%%' % (
            STAGE_LABEL[st],
            wt, wd, pct(wt, wd),
            wt, ad, pct(wt, ad),
            cum_cov_typ[st], len(types), pct(cum_cov_typ[st], len(types))))
    print()

    print('=== MARGINAL gain attributable to EACH pass (word-only) ===')
    prev = pct(cum_cov_tok['strict'], wd)
    print('STRICT          : %.1f%%  (%d word tokens)'
          % (prev, cum_cov_tok['strict']))
    for st in ['roman', 'schwa', 'guess']:
        cur = pct(cum_cov_tok[st], wd)
        print('%-15s : %+.1f pp  (+%d word tokens, +%d types)  -> %.1f%%'
              % ('+ ' + st, cur - prev, marginal_tok[st], marginal_typ[st], cur))
        prev = cur
    print()

    print('=== AMBIGUITY per token (avg #analyses over COVERED tokens) ===')
    for st in STAGES:
        cov = cum_cov_tok[st]
        print('  %-44s %.2f analyses/token'
              % (STAGE_LABEL[st], (ambig_tok_num[st] / cov) if cov else 0.0))
    print()

    print('=== COVERAGE BY TOKEN CLASS (token-weighted) — the dominant gap ===')
    classes = ['native', 'nepali-loan/name', 'translit-fail']
    hdr = '%-18s %9s' % ('class', 'tokens')
    for st in STAGES:
        hdr += ' %12s' % {'strict': 'strict', 'roman': '+roman',
                          'schwa': '+schwa', 'guess': '+guess'}[st]
    print(hdr)
    for cls in classes:
        tot = class_tok[cls]
        row = '%-18s %9d' % (cls, tot)
        for st in STAGES:
            c = class_cov_tok[st][cls]
            row += ' %5d=%4.1f%%' % (c, pct(c, tot)) if tot else '         n/a'
        print(row)
    print('%-18s %9d %s' % ('enum-bullet', enum_tok,
          ' '.join(['   0= 0.0%'] * len(STAGES))))
    print('%-18s %9d %s' % ('punct-numeral', n_punct,
          ' '.join(['   0= 0.0%'] * len(STAGES))))
    print()

    # ---- top-20 remaining unknowns AFTER relaxed (guesser EXCLUDED) ----
    remaining = []
    for ip in types:
        L = layers[ip]
        covered_by_relaxed = any(L[st] for st in STAGES if st != 'guess')
        if not covered_by_relaxed:
            remaining.append((ip, ipa_freq[ip], classify(ip, nep_set)))
    remaining.sort(key=lambda x: -x[1])
    rem_tok = sum(c for _, c, _ in remaining)
    print('=== TOP-20 remaining UNKNOWNS after STRICT+relaxed (guesser excluded) ===')
    print('total remaining-unknown word tokens: %d (%.1f%% of word tokens)'
          % (rem_tok, pct(rem_tok, wd)))
    for ip, c, cls in remaining[:20]:
        print('  %6d  %-22s [%s]' % (c, ip, cls))
    print()

    # ---- guesser honesty: what does it accept ----
    g_struct = g_bare = 0
    for ip in types:
        if first_covered_stage(layers[ip]) == 'guess':
            ana = layers[ip]['guess'][0]
            if ('+Pfx/' in ana) or ('+Sfx/' in ana):
                g_struct += 1
            else:
                g_bare += 1
    print('=== guesser type breakdown (newly-covered types) ===')
    print('  affix-supported (prefix/suffix peeled): %d types' % g_struct)
    print('  bare phonotactic stem                 : %d types' % g_bare)
    print()

    return {
        'word_tok_total': wd, 'all_tok_total': ad, 'types': len(types),
        'enum_tok': enum_tok, 'n_punct': n_punct,
        'strict_word': pct(cum_cov_tok['strict'], wd),
        'roman_word': pct(cum_cov_tok['roman'], wd),
        'relaxed_word': pct(cum_cov_tok[RELAXED_LAST], wd),
        'guess_word': pct(cum_cov_tok['guess'], wd),
        'strict_all': pct(cum_cov_tok['strict'], ad),
        'relaxed_all': pct(cum_cov_tok[RELAXED_LAST], ad),
        'guess_all': pct(cum_cov_tok['guess'], ad),
        'ambig': {st: (ambig_tok_num[st] / cum_cov_tok[st]
                       if cum_cov_tok[st] else 0) for st in STAGES},
        'class_tok': dict(class_tok),
        'class_cov': {st: dict(class_cov_tok[st]) for st in STAGES},
        'remaining_tok': rem_tok,
        'remaining_pct': pct(rem_tok, wd),
        'remaining_top': remaining[:20],
        'cum_cov_tok': cum_cov_tok,
    }


if __name__ == '__main__':
    run()
