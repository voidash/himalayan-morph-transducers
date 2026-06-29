#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bap_mine.py — CONFIDENT corpus stem mining for the Bantawa (bap) analyzer.

Reads the frequency-ranked UNKNOWN corpus tokens (bap_unknowns.tsv, produced by
bap_coverage.py against the CURRENT analyzer) and tries to confirm a lemma + POS
for each from Doornenbal's dictionary (bantawa-english.dict.jsonl).

Confidence model
----------------
The corpus is Devanagari transliterated to Doornenbal-IPA; the transliteration
is LOSSY: ʔ is never written, the high central vowel ɨ has no Devanagari symbol
(written a/i/u or omitted), ə->a, loan retroflex -> dental.  A corpus token U is
a confident realisation of a dict headword H iff U is one of H's lossy variants
AND the candidate lemma is unambiguous.

Output: bap_mined.tsv (SEPARATE 'mined' lexicon, kept apart from the gold
nominal/verb lexicons).  Columns:
  lemma  pos_tag  surface  kind  confidence  gloss
Each mined entry is a LITERAL (analysis-lemma, attested-surface) pair, so it can
NOT overgenerate: only the exact corpus form maps to the dict lemma.

verbs: a verb headword is mined ONLY as its infinitive/citation -ma form
(kind=vinf, carries the dict conj class) — the one cell we can justify from
shape (ends -ma) + gloss.  Inflected verb forms are NOT mined (would require an
unjustified conj-class guess -> overgeneration risk), so they are skipped.
"""

import json
import os
import sys
import itertools
import collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'translit'))
import deva2ipa as T  # noqa: F401  (kept for parity / future use)
import bap_lexicon as L

REPO = '/Users/cdjk/github/llm'
DICT = L.DICT
TSV = L.TSV
UNK = os.path.join(HERE, 'bap_unknowns.tsv')
OUT = os.path.join(HERE, 'bap_mined.tsv')

# dict POS -> mined lexd tag.  Open-class nominal POS map to the same tags the
# gold nominal lexicon uses; closed-class map to the bap_lexicon CLOSED_POS tags.
POS_TAG = {
    'n': 'n', 'adj': 'adj', 'adv': 'adv', 'pro': 'pro',
    'nm': 'np', 'part': 'part', 'conj': 'cnjcoo', 'postp': 'post',
    'nfl': 'cm', 'vsuf': 'vpart',
}
VERB_POS = {'vt': 'vt', 'vi': 'vi'}

MIN_LEN = 3   # skip 1-2 char tokens (single letters / clitics -> too noisy)


def lossy_variants(hw):
    """corpus-IPA forms a dict headword could surface as (see module docstring).
    Returns (variants_set, n_iguesses) where n_iguesses>0 means an ɨ had to be
    guessed (lower confidence)."""
    base = hw.replace('ʔ', '').replace('ə', 'a')
    for r, d in (('ʈ', 't'), ('ɖ', 'd'), ('ɳ', 'n'), ('ī', 'i'), ('ū', 'u')):
        base = base.replace(r, d)
    pos = [i for i, ch in enumerate(base) if ch == 'ɨ']
    if not pos:
        return {base}, 0
    if len(pos) > 4:
        return {base.replace('ɨ', 'a')}, len(pos)
    out = set()
    for combo in itertools.product(['a', 'i', 'u', ''], repeat=len(pos)):
        chars = list(base)
        for idx, v in zip(pos, combo):
            chars[idx] = v
        out.add(''.join(c for c in chars if c != 'ɨ'))
    return out, len(pos)


def load_dict_index():
    """variant -> dict of {lemma: (pos, conj, en, had_iguess)} so we can detect
    lemma ambiguity per surface variant."""
    idx = collections.defaultdict(dict)
    for line in open(DICT, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        o = json.loads(line)
        hw = (o.get('headword') or '').strip()
        pos = o.get('pos')
        if not hw or (pos not in POS_TAG and pos not in VERB_POS):
            continue
        variants, nguess = lossy_variants(hw)
        for v in variants:
            # prefer the first / non-guessed reading for a given (variant,lemma)
            if hw not in idx[v]:
                idx[v][hw] = (pos, o.get('conj'), o.get('en', ''), nguess > 0)
    return idx


def load_unknowns():
    rows = []
    with open(UNK, encoding='utf-8') as f:
        f.readline()
        for line in f:
            ip, c = line.rstrip('\n').split('\t')
            rows.append((ip, int(c)))
    return rows


def main():
    idx = load_dict_index()
    unknowns = load_unknowns()

    mined = []           # (lemma, tag, surface, kind, conf, gloss)
    covered_tokens = 0
    seen_surface = set()
    pos_count = collections.Counter()

    for ip, freq in unknowns:
        if len(ip) < MIN_LEN or ip in seen_surface:
            continue
        cand = idx.get(ip)
        if not cand:
            continue
        # uniqueness: a single dict lemma for this exact surface form
        if len(cand) != 1:
            continue
        lemma, (pos, conj, en, had_guess) = next(iter(cand.items()))
        conf = 'med' if had_guess else 'high'
        if pos in VERB_POS:
            # only the infinitive/citation -ma form is justifiable
            if not ip.endswith('ma'):
                continue
            # the dict conj principal part -> class tag (same map as the verbs)
            cls = None
            if conj in L.CLASS_MAP:
                cls = L.CLASS_MAP[conj][0]
            if cls is None:
                continue  # no justifiable class -> skip (no overgeneration)
            mined.append((lemma, cls, ip, 'vinf', conf, en[:40]))
            pos_count['vinf'] += 1
        else:
            tag = POS_TAG[pos]
            mined.append((lemma, tag, ip, 'root', conf, en[:40]))
            pos_count[tag] += 1
        seen_surface.add(ip)
        covered_tokens += freq

    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('# corpus-mined SEPARATE lexicon (dict-confirmed, attested '
                'surface forms only). lemma\tpos\tsurface\tkind\tconf\tgloss\n')
        for lemma, tag, surf, kind, conf, gloss in mined:
            f.write('%s\t%s\t%s\t%s\t%s\t%s\n'
                    % (lemma, tag, surf, kind, conf, gloss))

    print('mined %d confident entries -> %s' % (len(mined), OUT))
    print('  by pos/kind : %s' % dict(pos_count))
    print('  corpus token occurrences these cover : %d' % covered_tokens)
    hi = sum(1 for m in mined if m[4] == 'high')
    print('  confidence  : high=%d med=%d' % (hi, len(mined) - hi))
    print('  --- sample (top 30 by appearance) ---')
    for lemma, tag, surf, kind, conf, gloss in mined[:30]:
        print('    %-14s -> %-10s <%s> %-5s %s' % (surf, lemma, tag, conf, gloss))


if __name__ == '__main__':
    main()
