#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bap_lexicon.py — LEXICAL SCALE-UP loader for the Bantawa (bap) transducer.

Reads the FULL lexicon from two external sources and turns it into one-line lexd
entries.  It NEVER touches the abstract agreement grid (bap_grid.py) — every verb
is just a STEM + CLASS line; the stem-independent agreement machine inflects it.

Sources
-------
  VERBS    : build/bantawa/bantawa_stems.tsv
             columns: lemma  ipa  pos(vt|vi)  conj_class  confidence  gloss
             - 739 verbs carry a real conj_class; 47 carry 'unknown'.
  NOMINALS : rai-speech-toolkit/.../bantawa-english.dict.jsonl
             open-class n / adj / adv / pro headwords as bare root entries.

Stem derivation
---------------
The citation lemma is the infinitive  <stem>ma  (e.g. kʰatma, konma, cama).
The pre-consonantal root = lemma without the trailing '-ma'.  The class then
fixes the morphophonological archiphoneme that the root carries:

  class            example   root   underlying    twol archiphoneme
  1-t   (t-aug)    kʰatma    kʰat   kʰat{T}       {T}: t /_V , 0 else
  2-s   (s-aug)    amma      am     am{S}         {S}: s /_V , 0 else
  3a n->l          konma     kon    ko{L}         {L}: l /_V , n else
  3a V             cama      ca     ca            (bare vowel stem)
  3-Ø t->r         catma     cat    ca{R}         {R}: r /_V , t else
  3-Ø k->Ø         bokma     bok    bo{K}         {K}: 0 /_V , k else
  3-Ø p->Ø         apma      ap     a{P}          {P}: 0 /_V , p else
  3e n->Ø          cinma     cin    ci{N0}        {N0}: 0 /_V , n else
  3c n->r          cʰonma    cʰon   cʰo{Nr}       {Nr}: r /_V , n else
  3-Ø p->w         cepma     cep    ce{Pw}        {Pw}: w /_V , p else
  3-Ø k->w         yukma     yuk    yu{Kw}        {Kw}: w /_V , k else
  3b V->w  glide   huma      hu     hu{W}         {W}: w /_V , 0 else
  3b V->y  glide   ima       i      i{Y}          {Y}: y /_V , 0 else
  3d n->y          kʰunma    kʰun   kʰu{Ny}       {Ny}: y /_V , n else
  3-Ø ŋ->ŋ / m->m / 3b n->n        (no alternation)  bare invariant root

Irregular / uncertain classes (n->t, ŋ->?, n->?) and every 'unknown' verb get a
best-guess default and are FLAGGED.  The flag travels as an inline lexd comment
on the entry and is reported by the build.
"""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = '/Users/cdjk/github/llm'
TSV = os.path.join(REPO, 'transducer/build/bantawa/bantawa_stems.tsv')
DICT = os.path.join(
    REPO, 'rai-speech-toolkit/dialects/central/bantawa/dict/'
    'bantawa-english.dict.jsonl')
# the large Winter-2003-dictionary lexicon (2427 net-new entries) extracted by
# bap_biglex.py.  Loaded into SEPARATE lexd lexicons (see load_biglex_*).
BIGLEX = os.path.join(HERE, 'bantawa_biglex.tsv')

# --- conj_class -> (lexd class tag, build-mode, archiphoneme) ---------------
# build-mode:  'aug'   -> root + {X}            (augment after pre-cons. root)
#              'repl'  -> root[:-1] + {X}       (final consonant becomes {X})
#              'glide' -> root + {X}            (glide inserted after vowel root)
#              'bare'  -> root                  (invariant stem, no archiphoneme)
CLASS_MAP = {
    '1-t':               ('cl_1t',  'aug',   'T'),
    '2-s':               ('cl_2s',  'aug',   'S'),
    '3a-Ø(n->l)':        ('cl_3l',  'repl',  'L'),
    '3a-Ø(V)':           ('cl_3v',  'bare',  None),
    '3a-Ø(V-coalesce)':  ('cl_3v',  'bare',  None),
    '3-Ø(ŋ->ŋ)':         ('cl_3ng', 'bare',  None),
    '3-Ø(m->m)':         ('cl_3m',  'bare',  None),
    '3b-Ø(n->n)':        ('cl_3n',  'bare',  None),
    '3-Ø(t->r)':         ('cl_3tr', 'repl',  'R'),
    '3c-Ø(n->r)':        ('cl_3nr', 'repl',  'Nr'),
    '3-Ø(k->Ø)':         ('cl_3k0', 'repl',  'K'),
    '3-Ø(p->Ø)':         ('cl_3p0', 'repl',  'P'),
    '3e-Ø(n->Ø)':        ('cl_3n0', 'repl',  'N0'),
    '3-Ø(p->w)':         ('cl_3pw', 'repl',  'Pw'),
    '3-Ø(k->w)':         ('cl_3kw', 'repl',  'Kw'),
    '3b-Ø(V->w)':        ('cl_3vw', 'glide', 'W'),
    '3b-Ø(V->y)':        ('cl_3vy', 'glide', 'Y'),
    '3d-Ø(n->y)':        ('cl_3ny', 'repl',  'Ny'),
}

# classes whose alternation is unknown/irregular -> flagged, best-guess bare
IRREGULAR = {'3-Ø(n->t)', '3-Ø(ŋ->?)', '3-Ø(n->?)'}

# best-guess default for 'unknown' verbs: the single most frequent class (1-t)
DEFAULT = ('cl_1t', 'aug', 'T')

# every multichar archiphoneme that the scaled lexicon can emit, with the
# (surface-before-vowel, surface-elsewhere) realisation pair.  Used to generate
# the twol Alphabet pairs + alternation rules so the build stays in sync.
ARCHIPHONEMES = {
    # name : (before_vowel, elsewhere)
    'R':  ('r', 't'),
    'Nr': ('r', 'n'),
    'K':  ('0', 'k'),
    'P':  ('0', 'p'),
    'N0': ('0', 'n'),
    'Pw': ('w', 'p'),
    'Kw': ('w', 'k'),
    'W':  ('w', '0'),
    'Y':  ('y', '0'),
    'Ny': ('y', 'n'),
}

# nominal characters that are NOT already in the verb twol Alphabet and must be
# declared so nominal words survive hfst-compose-intersect with the twol rules.
NOMINAL_EXTRA_CHARS = ['ə', 'ɖ', 'ī', 'ʈ', 'ɳ', 'ū', '̃']  # U+0303 = tilde

NOMINAL_POS = {'n': 'n', 'adj': 'adj', 'adv': 'adv', 'pro': 'pro'}

# CLOSED-CLASS / bare-root POS excluded from the original scale-up.  These are
# uninflected function words straight from Doornenbal's dictionary (Appendix C),
# so they are GOLD, but we keep them in their own lexicon with their own tags.
#   nm   proper noun / name        part  particle
#   conj conjunction               postp postposition
#   nfl  case ending / nominal flexion word (used as a word)
#   vsuf verb suffix used as a word
CLOSED_POS = {
    'nm':   'np',     # proper noun
    'part': 'part',   # particle
    'conj': 'cnjcoo',  # conjunction
    'postp': 'post',  # postposition
    'nfl':  'cm',     # case marker / nominal flexion
    'vsuf': 'vpart',  # verbal particle / suffix-as-word
}


def _root(lemma):
    """pre-consonantal root = lemma minus the infinitive -ma (if present)."""
    return lemma[:-2] if lemma.endswith('ma') else lemma


def build_underlying(root, mode, archi):
    if mode == 'aug':
        return '%s{%s}' % (root, archi)
    if mode == 'glide':
        return '%s{%s}' % (root, archi)
    if mode == 'repl':
        return '%s{%s}' % (root[:-1], archi)
    return root  # bare


def load_verbs(tsv_path=TSV):
    """Return (tr_entries, itr_entries, stats).
    Each entry = (lemma, class_tag, underlying, flagged_bool, conj_class).
    Deduplicated by (lemma, class_tag, underlying, kind); when a real
    classification and an 'unknown' best-guess collapse to the same key, the
    classified (non-flagged) reading wins so it is not spuriously flagged."""
    stats = {
        'rows': 0, 'classified': 0, 'unknown': 0, 'irregular': 0, 'dupes': 0,
        'by_class': {},
    }
    order = []          # keys in first-seen order
    by_key = {}         # key -> entry tuple
    kinds = {}          # key -> 'tr'|'itr'
    with open(tsv_path, encoding='utf-8') as f:
        header = f.readline().rstrip('\n').split('\t')
        col = {name: i for i, name in enumerate(header)}
        for line in f:
            line = line.rstrip('\n')
            if not line:
                continue
            parts = line.split('\t')
            lemma = parts[col['lemma']].strip()
            pos = parts[col['pos']].strip()
            conj = parts[col['conj_class']].strip()
            if not lemma:
                continue
            stats['rows'] += 1
            stats['by_class'][conj] = stats['by_class'].get(conj, 0) + 1

            flagged = False
            if conj in CLASS_MAP:
                tag, mode, archi = CLASS_MAP[conj]
                stats['classified'] += 1
            elif conj in IRREGULAR:
                tag, mode, archi = 'cl_3irr', 'bare', None
                flagged = True
                stats['irregular'] += 1
            else:  # 'unknown' or anything unforeseen
                tag, mode, archi = DEFAULT
                flagged = True
                stats['unknown'] += 1

            root = _root(lemma)
            under = build_underlying(root, mode, archi)
            kind = 'tr' if pos == 'vt' else 'itr'
            key = (lemma, tag, under, kind)
            entry = (lemma, tag, under, flagged, conj)
            if key not in by_key:
                by_key[key] = entry
                kinds[key] = kind
                order.append(key)
            else:
                stats['dupes'] += 1
                # a classified reading supersedes a best-guess with the same key
                if by_key[key][3] and not flagged:
                    by_key[key] = entry

    tr, itr = [], []
    stats['flagged'] = 0
    stats['by_tag'] = {}
    for key in order:
        entry = by_key[key]
        tag = entry[1]
        stats['by_tag'][tag] = stats['by_tag'].get(tag, 0) + 1
        if entry[3]:
            stats['flagged'] += 1
        if kinds[key] == 'tr':
            tr.append(entry)
        else:
            itr.append(entry)
    stats['tr'] = len(tr)
    stats['itr'] = len(itr)
    return tr, itr, stats


def load_nominals(dict_path=DICT):
    """Return (entries, stats).  entry = (headword, pos_tag).
    Deduplicated by (headword, pos_tag)."""
    entries = []
    seen = set()
    stats = {'rows': 0, 'by_pos': {}, 'dupes': 0}
    with open(dict_path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            pos = obj.get('pos')
            if pos not in NOMINAL_POS:
                continue
            hw = (obj.get('headword') or '').strip()
            if not hw:
                continue
            tag = NOMINAL_POS[pos]
            key = (hw, tag)
            if key in seen:
                stats['dupes'] += 1
                continue
            seen.add(key)
            entries.append((hw, tag))
            stats['rows'] += 1
            stats['by_pos'][tag] = stats['by_pos'].get(tag, 0) + 1
    return entries, stats


def load_closed_class(dict_path=DICT):
    """Return (entries, stats).  entry = (headword, pos_tag).  Loads the
    closed-class / bare-root function words (nm/part/conj/postp/nfl/vsuf) that
    the open-class nominal scale-up skipped.  Deduplicated by (headword, tag).
    Multiword / lexd-special headwords are dropped (handled by fmt_nominal)."""
    entries = []
    seen = set()
    stats = {'rows': 0, 'by_pos': {}, 'dupes': 0}
    with open(dict_path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            pos = obj.get('pos')
            if pos not in CLOSED_POS:
                continue
            hw = (obj.get('headword') or '').strip()
            if not hw:
                continue
            tag = CLOSED_POS[pos]
            key = (hw, tag)
            if key in seen:
                stats['dupes'] += 1
                continue
            seen.add(key)
            entries.append((hw, tag))
            stats['rows'] += 1
            stats['by_pos'][tag] = stats['by_pos'].get(tag, 0) + 1
    return entries, stats


# ---------------------------------------------------------------------------
# LARGE WINTER-DICTIONARY lexicon (bantawa_biglex.tsv) — loaded into its OWN
# lexd lexicons (BigLexVerbTr / BigLexVerbItr / BigLexRoot) so the 2427 net-new
# best-guess dictionary entries stay distinct from the gold/mined material
# (overgeneration-control rule).  Verbs reuse the SAME conj_class -> archiphoneme
# derivation as load_verbs(); they therefore inflect through the existing
# stem-independent agreement machine without touching bap_grid.py or the twol.
# The TSV conj_class column uses the same labels as CLASS_MAP keys; empty /
# unsupported labels are best-guess defaulted and FLAGGED (visible <guess> tag).
# ---------------------------------------------------------------------------
BIGLEX_NOMINAL_POS = {'n': 'n', 'adj': 'adj', 'adv': 'adv', 'pro': 'pro'}

# A Bantawa lexical root must carry at least one vowel nucleus.  The Winter
# extractor occasionally emits vowel-less headwords that are NOT free words:
#   * the 1-char 'ŋ' (a bound pronominal plural clitic, glossed PLURAL MARKER) —
#     spuriously rescues the frequent bare-anusvara translit artifact 'ŋ';
#   * OCR-garbage verb stems ('mctma', 'lcma') whose stem has no vowel.
# Constrained out here (overgeneration control) so the scale-up cannot ground a
# bound morpheme / junk shape as a real open-class entry.
_VOWELS = set('aeiouɨ')


def _has_vowel(s):
    return any(ch in _VOWELS for ch in s)


def load_biglex_verbs(tsv_path=BIGLEX):
    """Return (tr, itr, stats).  Each entry = (lemma, class_tag, underlying,
    flagged_bool, conj_class) — same shape as load_verbs(), so bap_build.py can
    emit it with the identical STEM+CLASS line format.  Deduplicated within the
    biglex by (lemma, class_tag, underlying, kind)."""
    stats = {'rows': 0, 'classified': 0, 'flagged': 0, 'irregular': 0,
             'dupes': 0, 'novowel': 0, 'by_tag': {}, 'by_class': {}}
    order, by_key, kinds = [], {}, {}
    with open(tsv_path, encoding='utf-8') as f:
        header = f.readline().rstrip('\n').split('\t')
        col = {name: i for i, name in enumerate(header)}
        for line in f:
            line = line.rstrip('\n')
            if not line:
                continue
            parts = line.split('\t')
            pos = parts[col['pos']].strip()
            if pos not in ('vt', 'vi'):
                continue
            lemma = parts[col['ipa_headword']].strip()
            conj = parts[col['conj_class']].strip()
            if not lemma:
                continue
            if not _has_vowel(_root(lemma)):
                stats['novowel'] += 1   # OCR-garbage vowel-less stem -> drop
                continue
            stats['rows'] += 1
            stats['by_class'][conj or '(empty)'] = (
                stats['by_class'].get(conj or '(empty)', 0) + 1)

            if conj in CLASS_MAP:
                tag, mode, archi = CLASS_MAP[conj]
                flagged = False
                stats['classified'] += 1
            elif conj in IRREGULAR:
                tag, mode, archi = 'cl_3irr', 'bare', None
                flagged = True
                stats['irregular'] += 1
            else:  # '' / 'unknown' / unforeseen -> best-guess default + flag
                tag, mode, archi = DEFAULT
                flagged = True
                stats['flagged'] += 1

            root = _root(lemma)
            under = build_underlying(root, mode, archi)
            kind = 'tr' if pos == 'vt' else 'itr'
            key = (lemma, tag, under, kind)
            entry = (lemma, tag, under, flagged, conj)
            if key not in by_key:
                by_key[key] = entry
                kinds[key] = kind
                order.append(key)
            else:
                stats['dupes'] += 1
                if by_key[key][3] and not flagged:  # classified supersedes guess
                    by_key[key] = entry

    tr, itr = [], []
    for key in order:
        entry = by_key[key]
        stats['by_tag'][entry[1]] = stats['by_tag'].get(entry[1], 0) + 1
        (tr if kinds[key] == 'tr' else itr).append(entry)
    stats['tr'] = len(tr)
    stats['itr'] = len(itr)
    return tr, itr, stats


def load_biglex_nominals(tsv_path=BIGLEX):
    """Return (entries, stats).  entry = (headword, pos_tag) for every non-verb
    biglex row.  Deduplicated by (headword, pos_tag)."""
    entries, seen = [], set()
    stats = {'rows': 0, 'by_pos': {}, 'dupes': 0, 'novowel': 0}
    with open(tsv_path, encoding='utf-8') as f:
        header = f.readline().rstrip('\n').split('\t')
        col = {name: i for i, name in enumerate(header)}
        for line in f:
            line = line.rstrip('\n')
            if not line:
                continue
            parts = line.split('\t')
            pos = parts[col['pos']].strip()
            if pos not in BIGLEX_NOMINAL_POS:
                continue
            hw = parts[col['ipa_headword']].strip()
            if not hw:
                continue
            if not _has_vowel(hw):
                stats['novowel'] += 1   # bound clitic / junk -> not a free root
                continue
            tag = BIGLEX_NOMINAL_POS[pos]
            key = (hw, tag)
            if key in seen:
                stats['dupes'] += 1
                continue
            seen.add(key)
            entries.append((hw, tag))
            stats['rows'] += 1
            stats['by_pos'][tag] = stats['by_pos'].get(tag, 0) + 1
    return entries, stats


if __name__ == '__main__':
    tr, itr, vs = load_verbs()
    noms, ns = load_nominals()
    closed, cs = load_closed_class()
    print('CLOSED  : %d  %s  (dupes=%d)' % (cs['rows'], cs['by_pos'], cs['dupes']))
    print('VERBS  : %d tr + %d itr = %d  (classified=%d unknown=%d irregular=%d '
          'flagged=%d dupes=%d)' % (vs['tr'], vs['itr'], vs['tr'] + vs['itr'],
                                    vs['classified'], vs['unknown'],
                                    vs['irregular'], vs['flagged'], vs['dupes']))
    print('  by lexd tag:')
    for tag in sorted(vs['by_tag']):
        print('    %-9s %d' % (tag, vs['by_tag'][tag]))
    print('NOMINALS: %d  %s  (dupes=%d)' % (ns['rows'], ns['by_pos'], ns['dupes']))
