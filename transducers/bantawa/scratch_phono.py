#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Derive Bantawa phonotactics (attested onsets/codas/nuclei) empirically from
the dict headwords (IPA) + verb-stem IPA, to back the guesser. Prints stats."""
import json
import os
import collections

REPO = '/Users/cdjk/github/llm'
DICT = os.path.join(REPO, 'rai-speech-toolkit/dialects/central/bantawa/dict/'
                    'bantawa-english.dict.jsonl')
TSV = os.path.join(REPO, 'transducer/build/bantawa/bantawa_stems.tsv')

ASP = 'ʰ'
TILDE = '̃'
CCHARS = set('ptkbdgcjmnŋshwyrlʔʈɖɳ')
VCHARS = set('aeiouɨə')
NORM = {'ī': 'i', 'ū': 'u', 'ã': 'a'}  # noqa


def units(s):
    """Split IPA word into list of ('C',base)/('V',base) units."""
    s = s.replace('ī', 'i').replace('ū', 'u')
    out = []
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if ch in VCHARS:
            i += 1
            # consume nasalization
            while i < n and s[i] == TILDE:
                i += 1
            out.append(('V', ch))
        elif ch in CCHARS:
            base = ch
            if i + 1 < n and s[i + 1] == ASP:
                base += ASP
                i += 1
            i += 1
            out.append(('C', base))
        else:
            out.append(('X', ch))  # non-IPA / unknown
            i += 1
    return out


def initial_onset(us):
    cs = []
    for k, b in us:
        if k == 'C':
            cs.append(b)
        else:
            break
    return tuple(cs)


def final_coda(us):
    cs = []
    for k, b in reversed(us):
        if k == 'C':
            cs.append(b)
        else:
            break
    return tuple(reversed(cs))


def words():
    out = []
    for line in open(DICT, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        o = json.loads(line)
        hw = (o.get('headword') or '').strip()
        if hw:
            out.append(hw)
    with open(TSV, encoding='utf-8') as f:
        header = f.readline().rstrip('\n').split('\t')
        col = {n: i for i, n in enumerate(header)}
        for line in f:
            line = line.rstrip('\n')
            if not line:
                continue
            p = line.split('\t')
            ipa = p[col['ipa']].strip()
            lemma = p[col['lemma']].strip()
            if ipa:
                out.append(ipa)
            if lemma:
                out.append(lemma)
    return out


onsets = collections.Counter()
codas = collections.Counter()
nuclei = collections.Counter()
single_intervoc = collections.Counter()
has_x = 0
ws = words()
for w in ws:
    us = units(w)
    if any(k == 'X' for k, _ in us):
        has_x += 1
        continue
    onsets[initial_onset(us)] += 1
    codas[final_coda(us)] += 1
    for k, b in us:
        if k == 'V':
            nuclei[b] += 1
    # collect single intervocalic C (V C V) as both valid onset & coda
    for j in range(1, len(us) - 1):
        if us[j][0] == 'C' and us[j-1][0] == 'V' and us[j+1][0] == 'V':
            single_intervoc[us[j][1]] += 1

print('total words:', len(ws), 'with non-IPA char:', has_x)
print('\n--- INITIAL onsets (count) ---')
for o, c in onsets.most_common():
    print('%4d  %r' % (c, ''.join(o) if o else 'Ø'))
print('\n--- FINAL codas (count) ---')
for o, c in codas.most_common():
    print('%4d  %r' % (c, ''.join(o) if o else 'Ø'))
print('\n--- nuclei ---', dict(nuclei))
print('\n--- single intervocalic C ---')
print(sorted(single_intervoc))
