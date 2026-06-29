#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
suz_lexicon.py — LEXICAL SCALE-UP loader for the Sunwar (suz) transducer.

Builds suz_biglex.tsv: one row per net-new lexical entry, drawn from the TWO
biggest available Sunwar lexica, normalised to the analyzer's Borchers
romanisation.  It NEVER touches the abstract agreement grid (suz_grid.py): a
classified verb is only a STEM+CLASS line; the stem-independent agreement machine
inflects it through the SEPARATE BigVStem lexicons suz_build.py emits (the
Bantawa overgeneration-control recipe).

Sources
-------
1. BORCHERS 2008 glossary (Chapter Nine, pp.269-310), pdftotext -layout'd to
   suz_borchers_layout.txt.  Already in Borchers romanisation -> GOLD.  Verbs
   carry an explicit stem group (I/II/III/IV) AND conjugation class (C1vt..C5vr),
   so the class is DIRECTLY derivable; group I/III/IV map to the same stem
   archiphonemes the model uses ({p}/{J}/{W}).  Group II (g/d/ŋ augment not
   recoverable from the citation), C5vr (lexical -si- middle), and class-less
   verbs -> UNINFLECTED + flagged.
2. SIL-APK Nepali-Sunwar dictionary (build/suz/suz_stems.tsv, 5259 entries) in
   SIL Devanagari -> transliterated by suz_translit.  Carries no Borchers
   conjugation class, so every SIL verb is UNINFLECTED + flagged (citation form
   recognised, not conjugated); SIL nominals become bare roots.

The Borchers PDF renders his special letters via private-use-area glyphs (no
ToUnicode in the embedded font).  decode_pua() maps them to the Borchers Latin
inventory, decoded by cross-referencing the audited model verbs.

Output columns (suz_biglex.tsv):
  surface  lemma  pos  cls  underlying  inflect  flagged  source  gloss
"""

import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import suz_translit as TR
import suz_build as MODEL                # the audited model stems (dedup set)

PDF = ('/Users/cdjk/github/llm/nllb-better/data/books_libgen/'
       'Sunuwar__A_Grammar_of_Sunwar_Languages_of_the_Greater_Himalayan_.pdf')
LAYOUT = os.path.join(HERE, 'suz_borchers_layout.txt')
SIL_TSV = '/Users/cdjk/github/llm/transducer/build/suz/suz_stems.tsv'
OUT = os.path.join(HERE, 'suz_biglex.tsv')

# ---- Borchers romanisation character inventory (headword validation) -------
BORCHERS_CHARS = set(
    'abcdeghijklmnoprstuwy'
    'āēīōūĩẽũãõ'
    'ṅʃʔḷìïøñ'
    'ṭḍṇ'
) | {'̃', '̄'}
VOWELS = set('aeiouāēīōūĩẽũãõ')

# POS token (as printed) -> apertium-style lexd tag.  'suffix' is a BOUND
# morpheme, never a free word -> excluded (overgeneration control).
POS_TAG = {
    'n': 'n', 'adj': 'adj', 'adv': 'adv', 'pron': 'prn', 'num': 'num',
    'conj': 'cnjcoo', 'postposition': 'post', 'postp': 'post', 'pp': 'post',
    'name': 'np', 'exclamation': 'ij', 'interj': 'ij', 'part': 'part',
    'interr': 'prn',
}
POS_TOKENS = set(POS_TAG) | {'v', 'suffix'}

ROMAN = {'I': 1, 'II': 2, 'III': 3, 'IV': 4}
CONJ_CLASSES = {'C1vt', 'C2vt', 'C3vt', 'C4vi', 'C5vr'}
# classes we inflect through the proven agreement machine (group->archiphoneme is
# safely recoverable).  C5vr is excluded: its lexical -si-/-sā- middle stem shape
# is not reliably recoverable from the citation -> uninflected + flagged.
INFLECT_CLASSES = {'C1vt', 'C2vt', 'C3vt', 'C4vi'}

# Borchers PDF private-use-area diacritics, decoded by cross-referencing the
# audited model verbs (gyapca=gyap, kḷaica=kḷai, ʃosica=ʃosi, yāca=yā, bāca=bā).
PUA_MAP = {
    chr(0xF067): 'g',   # velar stop      (gyapca -> gyap; agadhi ~ Nep. agādi)
    chr(0xF0F1): 'ḷ',   # retroflex lateral  ("follows l";  kḷaica -> kḷai)
    chr(0xF053): 'ʃ',   # esh                ("follows s";  ʃosica -> ʃosi)
    chr(0xF093): 'ṅ',   # velar nasal        ("follows n")
    chr(0xF094): 'ṅ',   # velar nasal variant
    chr(0xF029): '̃',   # combining tilde (nasalisation;  pḷẽ, thiẽ, chaũ)
    chr(0xF0BA): 'ʔ',   # glottal-onset variant (best guess)
}
_PUA_LEN = chr(0xF023)  # length mark -> lengthens the preceding vowel
_LONG = {'a': 'ā', 'e': 'ē', 'i': 'ī', 'o': 'ō', 'u': 'ū'}
STOPS = set('ptkc')


def decode_pua(s):
    """Decode Borchers' PUA diacritic glyphs to the Borchers Latin inventory.
    Unmapped PUA (tone marks, Nepali-transcription marks) are dropped."""
    out = []
    for ch in s:
        if ch == _PUA_LEN:
            if out and out[-1] in _LONG:
                out[-1] = _LONG[out[-1]]
            continue                       # redundant / non-vowel -> drop
        if ch in PUA_MAP:
            out.append(PUA_MAP[ch])
            continue
        if 0xE000 <= ord(ch) <= 0xF8FF:
            continue                       # unmapped PUA -> drop
        out.append(ch)
    return ''.join(out)


def ensure_layout():
    if not os.path.exists(LAYOUT):
        subprocess.run(['pdftotext', '-layout', PDF, LAYOUT], check=True)


def clean_headword(hw):
    """Strip homograph digits / '°' / surrounding junk.  Return a clean
    single-word Borchers headword or None (multiword / out-of-charset)."""
    hw = hw.strip().strip('.,;:°*')
    hw = re.sub(r'\d+$', '', hw).strip()
    if not hw or ' ' in hw:
        return None
    if any(ch not in BORCHERS_CHARS for ch in hw):
        return None
    if not any(ch in VOWELS for ch in hw):
        return None
    return hw


def verb_stem(hw):
    """citation (…cā / …ca) -> bare pre-consonantal stem, or None."""
    if hw.endswith('cā'):
        return hw[:-2]
    if hw.endswith('ca'):
        return hw[:-2]
    return None


def derive_underlying(stem, group):
    """(stem, group) -> underlying archiphoneme stem, or None if not derivable.
    Mirrors the model: group I bare (stop-final p voices via {p}); III coda {J};
    IV coda {W}.  Group II augment (g/d/ŋ) is NOT recoverable from the citation."""
    if not stem:
        return None
    if group == 1:
        return stem[:-1] + '{p}' if stem.endswith('p') else stem
    if group == 3:
        return stem + '{J}'
    if group == 4:
        return stem + '{W}'
    return None


def parse_glossary():
    """Yield dicts for every glossary entry: roots and verbs (inflecting or not)."""
    ensure_layout()
    raw = open(LAYOUT, encoding='utf-8').read().splitlines()
    lines = [decode_pua(l) for l in raw]
    start = end = None
    for i, l in enumerate(lines):
        if start is None and re.match(r'^a exclamation', l):
            start = i
        if 'BIBLIOGRAPHY' in l:
            end = i
            break
    if start is None or end is None:
        raise RuntimeError('could not locate Borchers glossary boundaries')

    entries = []
    cur_first = None
    cur_parts = []

    def flush():
        if cur_first is not None:
            entries.append((cur_first, ' '.join(cur_parts)))

    for l in lines[start:end]:
        if not l.strip():
            continue
        if 'GLOSSARY' in l or 'CHAPTER NINE' in l or re.match(r'^\s*\d+\s*$', l):
            continue
        if l[0].isspace():
            if cur_first is not None:
                cur_parts.append(l.strip())
            continue
        flush()
        cur_first = l
        cur_parts = [l.strip()]
    flush()

    out = []
    for first, joined in entries:
        toks = first.split()
        pos_i = next((k for k, t in enumerate(toks) if t in POS_TOKENS), None)
        if pos_i is None:
            continue
        pos = toks[pos_i]
        if pos == 'suffix':                 # bound morpheme -> not a free word
            continue
        variants = [clean_headword(v) for v in ' '.join(toks[:pos_i]).split(',')]
        variants = [v for v in variants if v]
        if not variants:
            continue
        gloss = re.sub(r'\[.*?\]', '', joined)
        gloss = re.sub(r'\s+', ' ', gloss).strip()[:160]

        if pos == 'v':
            # repair OCR-split class annotations: "C4 vi" -> "C4vi"
            joined = re.sub(r'\bC([1-5])\s+(v[tir])\b', r'C\1\2', joined)
            m = re.search(r'\bC[1-5]v[tir]\b', joined)
            cls = m.group(0) if m and m.group(0) in CONJ_CLASSES else None
            gm = re.search(r'(?<![A-Za-z])(IV|III|II|I)(?![A-Za-z])', joined)
            group = ROMAN.get(gm.group(1)) if gm else None
            for hw in variants:
                stem = verb_stem(hw)
                under = None
                if stem and cls in INFLECT_CLASSES and group in (1, 3, 4):
                    under = derive_underlying(stem, group)
                if under:
                    out.append(dict(surface='', lemma=stem, pos='v', cls=cls,
                                    under=under, inflect=1, flagged=0,
                                    source='borchers', gloss=gloss))
                else:
                    out.append(dict(surface=hw, lemma=stem or hw, pos='v',
                                    cls=cls or '', under='', inflect=0,
                                    flagged=1, source='borchers', gloss=gloss))
        else:
            tag = POS_TAG[pos]
            for hw in variants:
                out.append(dict(surface=hw, lemma=hw, pos=tag, cls='',
                                under='', inflect=0, flagged=0,
                                source='borchers', gloss=gloss))
    return out


def parse_sil():
    """Transliterate the SIL Devanagari dictionary -> roots (nominals) and
    uninflected+flagged verbs (no Borchers class available)."""
    out = []
    with open(SIL_TSV, encoding='utf-8') as f:
        header = f.readline().rstrip('\n').split('\t')
        col = {n: i for i, n in enumerate(header)}
        for line in f:
            p = line.rstrip('\n').split('\t')
            if not p or not p[0].strip():
                continue
            hw_deva = p[col['headword_deva']].strip()
            pos = p[col['pos']].strip() if len(p) > col['pos'] else ''
            stem_deva = (p[col['stem_deva']].strip()
                         if len(p) > col['stem_deva'] else '')
            gloss = (p[col['english_gloss']].strip()
                     if len(p) > col['english_gloss'] else '')
            surf, dropped = TR.translit_strict(hw_deva)
            if not surf or ' ' in surf or dropped:
                continue                    # multiword / dirty -> skip
            if any(ch not in BORCHERS_CHARS for ch in surf):
                continue
            if not any(ch in VOWELS for ch in surf):
                continue
            if pos == 'V':
                stem = TR.translit(stem_deva) if stem_deva else surf
                out.append(dict(surface=surf, lemma=stem or surf, pos='v',
                                cls='', under='', inflect=0, flagged=1,
                                source='sil-apk', gloss=gloss[:160]))
            else:
                out.append(dict(surface=surf, lemma=surf, pos='n', cls='',
                                under='', inflect=0, flagged=0,
                                source='sil-apk', gloss=gloss[:160]))
    return out


def build():
    model_lemmas = MODEL.model_lemmas()
    rows = parse_glossary() + parse_sil()

    best = {}
    order = []
    for r in rows:
        key = (r['lemma'] if r['inflect'] else r['surface'], r['pos'])
        if r['pos'] == 'v' and r['lemma'] in model_lemmas:
            continue                        # never re-add an audited model stem
        if r['pos'] != 'v' and r['surface'] in model_lemmas:
            continue
        if key not in best:
            best[key] = r
            order.append(key)
        else:
            cur = best[key]
            better = ((r['inflect'] and not cur['inflect']) or
                      (r['source'] == 'borchers' and cur['source'] != 'borchers'
                       and r['inflect'] == cur['inflect']))
            if better:
                best[key] = r

    final = [best[k] for k in order]
    with open(OUT, 'w', encoding='utf-8') as o:
        o.write('surface\tlemma\tpos\tcls\tunderlying\tinflect\tflagged\t'
                'source\tgloss\n')
        for r in final:
            o.write('\t'.join([
                r['surface'], r['lemma'], r['pos'], r['cls'], r['under'],
                str(r['inflect']), str(r['flagged']), r['source'],
                (r['gloss'] or '').replace('\t', ' ')]) + '\n')
    return final


def stats(rows):
    import collections
    c = collections.Counter()
    for r in rows:
        if r['pos'] == 'v':
            if r['inflect']:
                c['verb_inflecting'] += 1
                c['verb_infl_' + r['cls']] += 1
            else:
                c['verb_uninflected'] += 1
        else:
            c['root_' + r['pos']] += 1
    return c, collections.Counter(r['source'] for r in rows)


if __name__ == '__main__':
    rows = build()
    c, bysrc = stats(rows)
    print('net-new entries written :', len(rows), '->', OUT)
    print('by source               :', dict(bysrc))
    for k in sorted(c):
        print('  %-22s %d' % (k, c[k]))
