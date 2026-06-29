#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bap_relaxed_coverage.py — HONEST coverage RE-MEASUREMENT for the Bantawa analyzer
with the relaxed passes (bap_relaxed.py) layered on the STRICT FST.

Reports a strict BREAKDOWN (separate columns, never folded):
  * baseline (documented pre-Expand) vs STRICT-now vs +/ɨ vs +/ɨ+dialect vs +GUESSER
  * word-only (denominator excludes punctuation/numerals) vs all-tokens
  * ambiguity per token; coverage by token class
  * marginal gain (pp + tokens) of each pass (Expand / /ɨ / dialect / guesser)

Tokenisation: whitespace tokens. A token with >=1 Devanagari base letter yields
its Devanagari word span(s); tokens with no base letter (pure punctuation, danda,
Devanagari/Latin digits) are counted as punct-numeral tokens (the all-tokens
denominator). Word tokens are transliterated (deva2ipa) and analysed.
"""

import json
import os
import re
import sys
import collections

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'translit'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deva2ipa as T
import bap_relaxed as R
import bap_coverage as C

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = '/Users/cdjk/github/llm'
MONO = os.path.join(REPO, 'rai-speech-toolkit/dialects/central/bantawa/mono/'
                    'bantawa.cdc-textbook.jsonl')
UDHR = os.path.join(REPO, 'rai-speech-toolkit/data/raw/udhr/bap.ocr.txt')
DICT = os.path.join(REPO, 'rai-speech-toolkit/dialects/central/bantawa/dict/'
                    'bantawa-english.dict.jsonl')
NEPALI = os.path.join(REPO, 'rai-speech-toolkit/data/corpus/'
                      'bible_nepali_rai.all.jsonl')

BASELINE_PCT = 23.0   # documented pre-Expand strict coverage (Codex)

DEVA_RE = re.compile('[ऀ-ॣॱ-ॿ]+')
BASE_RE = re.compile('[ऄ-हक़-ॡॲ-ॿ]')
# any IPA char the analyzer/transliterator legitimately emits
IPA_OK = set('ptkbdgcjmnŋshwyrlʔʈɖɳaeiouɨə' + 'ʰ' + '̃' + 'īū')


# ---------------------------------------------------------------------------
# corpus tokenisation (word tokens + punct/numeral tokens)
# ---------------------------------------------------------------------------
def iter_texts():
    with open(MONO, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line).get('text', '')
    with open(UDHR, encoding='utf-8') as f:
        for line in f:
            line = line.rstrip('\n')
            if line.strip():
                yield line


def tokenise():
    """Return (word_tokens, n_enum, n_punct_numeral). word_tokens = list of
    Devanagari word strings (occurrences). Enumerator bullets (a single akshara
    + closing bracket, e.g. क) ख) ग) अ)) are NON-WORDS — list markers — and are
    EXCLUDED from the word denominator (shared classifier: bap_coverage). They
    are counted in n_enum and surface in the all-tokens denominator."""
    words = []
    n_enum = 0
    n_pn = 0
    for text in iter_texts():
        w, e, p = C.classify_tokens(text)
        words.extend(w)
        n_enum += len(e)
        n_pn += p
    return words, n_enum, n_pn


# ---------------------------------------------------------------------------
# token-class resources
# ---------------------------------------------------------------------------
def load_proper_name_ipa():
    """IPA forms of dict proper nouns (pos=nm). These are already IPA."""
    s = set()
    for line in open(DICT, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        o = json.loads(line)
        if o.get('pos') == 'nm':
            hw = (o.get('headword') or '').strip()
            if hw:
                s.add(hw)
    return s


def load_nepali_ipa(min_freq=2):
    """Loan-detection set: Nepali wordforms (bible src) transliterated with the
    SAME deva2ipa map, kept when corpus-frequency >= min_freq. APPROXIMATE — the
    Deva->IPA map collapses the retroflex/schwa contrasts that mark Nepali, so
    this is a heuristic loan signal with both false positives and negatives."""
    freq = collections.Counter()
    with open(NEPALI, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                src = json.loads(line).get('src', '')
            except json.JSONDecodeError:
                continue
            for ws in src.split():
                for span in DEVA_RE.findall(ws):
                    if BASE_RE.search(span):
                        ipa = T.deva2ipa(span).strip()
                        if ipa:
                            freq[ipa] += 1
    return {ip for ip, c in freq.items() if c >= min_freq}


def classify(ipa, np_set, nep_set):
    """token class for a word IPA type: translit-fail / proper-name / loan /
    native. (punct-numeral counted separately at tokenisation.)"""
    if not ipa or any(ch not in IPA_OK for ch in ipa):
        return 'translit-fail'
    if ipa in np_set or ipa.endswith('haŋ'):
        return 'proper-name'
    if ipa in nep_set:
        return 'loan'
    return 'native'


# ---------------------------------------------------------------------------
# coverage stage helpers
# ---------------------------------------------------------------------------
STAGES = ['strict', 'i', 'dial', 'orth', 'guess']
STAGE_LABEL = {
    'strict': 'STRICT (after Expand)',
    'i':      'STRICT + /ɨ restored',
    'dial':   'STRICT + /ɨ + dialect',
    'orth':   'STRICT + /ɨ + dial + orth',
    'guess':  'with GUESSER (separate)',
}


def first_covered_stage(layers):
    for st in STAGES:
        if layers[st]:
            return st
    return None


def run():
    words, n_enum, n_pn = tokenise()
    ipa_freq = collections.Counter()
    raw_to_ipa = {}
    for w in words:
        ipa = T.deva2ipa(w).strip()
        raw_to_ipa[w] = ipa
        ipa_freq[ipa] += 1   # includes possible '' (translit-fail) bucket
    types = [ip for ip in ipa_freq if ip != '']
    empty_tok = ipa_freq.get('', 0)

    word_tok_total = sum(ipa_freq.values())     # all word-token occurrences
    all_tok_total = word_tok_total + n_enum + n_pn

    print('=== corpus token inventory ===')
    print('word-token occurrences   : %d' % word_tok_total)
    print('enumerator-bullet tokens : %d  (non-word; excl. from word denom)'
          % n_enum)
    print('punct/numeral tokens     : %d' % n_pn)
    print('all-token occurrences    : %d' % all_tok_total)
    print('distinct word IPA types  : %d  (+%d empty-translit occ.)'
          % (len(types), empty_tok))
    print()

    # ---- analyse every distinct word type through all passes ----
    layers = R.analyze_layers(types)

    # ---- STANDALONE dialect scope (gross, independent of pipeline order) ----
    # How many strict-unknown tokens does the Homtāṅ ɨ-=tɨ- substitution rescue
    # on its own (before /ɨ absorbs most of them as central readings)?
    strict_unknown = [ip for ip in types if not layers[ip]['strict']]
    dsrc = {}
    for ip in strict_unknown:
        cf = R.dialect_central_form(ip)
        if cf is None:
            continue
        dsrc[ip] = [cf] + list(R.i_restore_candidates(cf))
    dflat = sorted({c for cs in dsrc.values() for c in cs})
    dres = R.strict_lookup(dflat)
    dial_gross_typ = dial_gross_tok = 0
    for ip in strict_unknown:
        if ip not in dsrc:
            continue
        ok = False
        for c in dsrc[ip]:
            for a in dres.get(c, []):
                if R.is_second_person(a) and '<guess>' not in a:
                    ok = True
                    break
            if ok:
                break
        if ok:
            dial_gross_typ += 1
            dial_gross_tok += ipa_freq[ip]

    # ---- per-type: which stage first covers it, #analyses contributed ----
    np_set = load_proper_name_ipa()
    sys.stderr.write('building Nepali loan set...\n')
    nep_set = load_nepali_ipa()
    sys.stderr.write('Nepali loan set: %d forms\n' % len(nep_set))

    # cumulative coverage counters (token-weighted), by stage
    cum_cov_tok = {st: 0 for st in STAGES}
    cum_cov_typ = {st: 0 for st in STAGES}
    marginal_tok = {st: 0 for st in STAGES}
    marginal_typ = {st: 0 for st in STAGES}
    # ambiguity: total analyses (cumulative, deduped) over covered tokens
    ambig_tok_num = {st: 0 for st in STAGES}   # sum over covered tokens of #ana
    # class -> stage -> covered tokens ; class -> total tokens
    class_tok = collections.Counter()
    class_cov_tok = {st: collections.Counter() for st in STAGES}
    class_of = {}

    for ip in types:
        f = ipa_freq[ip]
        cls = classify(ip, np_set, nep_set)
        class_of[ip] = cls
        class_tok[cls] += f
        L = layers[ip]
        fc = first_covered_stage(L)
        # cumulative analyses available up to each stage (deduped)
        seen = set()
        cum_ana_count = {}
        for st in STAGES:
            for a in L[st]:
                seen.add(a)
            cum_ana_count[st] = len(seen)
        if fc is not None:
            marginal_tok[fc] += f
            marginal_typ[fc] += 1
        # cumulative coverage: covered at stage st iff first covered at st or before
        reached = False
        for st in STAGES:
            if L[st]:
                reached = True
            if reached:
                cum_cov_tok[st] += f
                cum_cov_typ[st] += 1
                class_cov_tok[st][cls] += f
                ambig_tok_num[st] += f * cum_ana_count[st]

    # translit-fail occurrences include the empty-IPA tokens
    class_tok['translit-fail'] += empty_tok

    # ---- REPORT ----
    print('=== STRICT cleanliness note ===')
    print('All passes wrap the strict FST in Python; the FST itself is unchanged,')
    print('so bap_audit.py (16 illicit + 28 garbage) is unaffected. Guesser is a')
    print('SEPARATE pass; its garbage behaviour is reported by bap_relaxed_audit.py.')
    print()

    def pct(n, d):
        return 100.0 * n / d if d else 0.0

    word_denom = word_tok_total
    all_denom = all_tok_total
    # word-only EXCLUDES translit-fail too? No: word-only = words (incl fails),
    # excludes only punct/numerals. Keep word_tok_total as word-only denom.

    print('=== CUMULATIVE coverage (token-weighted) — SEPARATE columns ===')
    print('%-26s %12s %12s %10s' %
          ('stage', 'word-only', 'all-tokens', 'types'))
    print('%-26s %11.1f%% %11.1f%% %9.1f%%' %
          ('baseline (pre-Expand, doc.)', BASELINE_PCT, BASELINE_PCT, float('nan')))
    for st in STAGES:
        wt = cum_cov_tok[st]
        print('%-26s %5d/%5d=%4.1f%% %5d/%5d=%4.1f%% %5d/%5d=%4.1f%%' % (
            STAGE_LABEL[st],
            wt, word_denom, pct(wt, word_denom),
            wt, all_denom, pct(wt, all_denom),
            cum_cov_typ[st], len(types), pct(cum_cov_typ[st], len(types))))
    print()

    print('=== MARGINAL gain attributable to EACH pass ===')
    strict_now = pct(cum_cov_tok['strict'], word_denom)
    print('Expand phase    : %+.1f pp  (baseline %.1f%% -> STRICT-now %.1f%%, '
          'word-only)  [baseline documented]'
          % (strict_now - BASELINE_PCT, BASELINE_PCT, strict_now))
    prev = cum_cov_tok['strict']
    prev_pct = strict_now
    for st in ['i', 'dial', 'orth', 'guess']:
        gain_tok = marginal_tok[st]
        cur_pct = pct(cum_cov_tok[st], word_denom)
        label = {'i': '/ɨ restoration ', 'dial': 'dialect altern.',
                 'orth': 'orthog. tail   ', 'guess': 'guesser        '}[st]
        print('%s : %+.1f pp  (+%d word tokens, +%d types)  word-only %.1f%%'
              % (label, cur_pct - prev_pct, gain_tok, marginal_typ[st], cur_pct))
        prev_pct = cur_pct
    print()
    print('  dialect STANDALONE scope (gross, before /ɨ absorbs most as central '
          'readings): %d tokens / %d types = %.2f pp of word-only'
          % (dial_gross_tok, dial_gross_typ,
             pct(dial_gross_tok, word_denom)))
    print()

    print('=== AMBIGUITY per token (avg #analyses over COVERED tokens) ===')
    for st in STAGES:
        cov = cum_cov_tok[st]
        amb = ambig_tok_num[st] / cov if cov else 0.0
        print('  %-26s %.2f analyses/token' % (STAGE_LABEL[st], amb))
    print()

    print('=== COVERAGE BY TOKEN CLASS (token-weighted) ===')
    print('non-word tokens uncovered by design: %d enum bullets + %d punct/numeral'
          % (n_enum, n_pn))
    classes = ['native', 'loan', 'proper-name', 'translit-fail']
    hdr = '%-14s %8s' % ('class', 'tokens')
    for st in STAGES:
        hdr += ' %10s' % {'strict': 'strict', 'i': '+/ɨ', 'dial': '+dial',
                          'orth': '+orth', 'guess': '+guess'}[st]
    print(hdr)
    for cls in classes:
        tot = class_tok[cls]
        row = '%-14s %8d' % (cls, tot)
        for st in STAGES:
            c = class_cov_tok[st][cls]
            row += ' %4d=%4.1f%%' % (c, pct(c, tot)) if tot else '       n/a'
        print(row)
    # add non-word rows (0 coverage by design, full denom)
    print('%-14s %8d %s' % ('enum-bullet', n_enum,
          ' '.join(['   0= 0.0%'] * len(STAGES))))
    print('%-14s %8d %s' % ('punct-numeral', n_pn,
          ' '.join(['   0= 0.0%'] * len(STAGES))))
    print()

    # ---- breakdown of WHAT the guesser accepts (honesty) ----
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
        'word_tok_total': word_tok_total,
        'all_tok_total': all_tok_total,
        'n_enum': n_enum,
        'n_pn': n_pn,
        'types': len(types),
        'cum_cov_tok': cum_cov_tok,
        'cum_cov_typ': cum_cov_typ,
        'marginal_tok': marginal_tok,
        'marginal_typ': marginal_typ,
        'word_strict_pct': strict_now,
        'word_i_pct': pct(cum_cov_tok['i'], word_denom),
        'word_dial_pct': pct(cum_cov_tok['dial'], word_denom),
        'word_orth_pct': pct(cum_cov_tok['orth'], word_denom),
        'word_guess_pct': pct(cum_cov_tok['guess'], word_denom),
        'all_strict_pct': pct(cum_cov_tok['strict'], all_denom),
        'all_dial_pct': pct(cum_cov_tok['dial'], all_denom),
        'all_orth_pct': pct(cum_cov_tok['orth'], all_denom),
        'all_guess_pct': pct(cum_cov_tok['guess'], all_denom),
        'ambig': {st: (ambig_tok_num[st] / cum_cov_tok[st] if cum_cov_tok[st] else 0)
                  for st in STAGES},
        'class_tok': dict(class_tok),
        'class_cov': {st: dict(class_cov_tok[st]) for st in STAGES},
    }


if __name__ == '__main__':
    run()
