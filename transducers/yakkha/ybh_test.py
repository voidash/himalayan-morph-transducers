#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ybh_test.py — HELD-OUT validation.

The CONCRETE full-word gold forms below are transcribed from the §6-§8 tables of
yakkha_verb_paradigm.md.  They are the TEST SET: the FST was built (ybh_build.py)
WITHOUT ever seeing them, only from the abstract grid + each verb's stem+class.
This script asks the FST to GENERATE each cell and reports exact-match accuracy,
the mismatch list with the analysis tag, and overall held-out accuracy.

Usage:  python3 ybh_test.py            (full report)
        python3 ybh_test.py --fails    (only mismatches)
"""

import sys
import os
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ybh_grid as G

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, 'apertium-ybh.ybh.gen.hfst')

# verb -> (class, kind)
VERB = {
    'tumma':  ('cl_e',  'tr'),
    'chimma': ('cl_e',  'tr'),
    'piʔma':  ('cl_aq', 'tr'),
    'cama':   ('cl_a',  'tr'),
    'kheʔma': ('cl_aq', 'intr'),
    'apma':   ('cl_a',  'intr'),
}

# 11 standard person/number slots in table-row order
ROWS = ['1sg', '1du.excl', '1pl.excl', '1du.incl', '1pl.incl',
        '2sg', '2du', '2pl', '3sg', '3du', '3pl']


def col(verb, tense, pol, pcol, forms):
    """Helper: one table column (P fixed), 11 rows, '/' = aff/neg pairs already
    split into aff list + neg list.  Returns list of gold tuples."""
    out = []
    for r, f in zip(ROWS, forms):
        if f is None:
            continue
        scen = r if pcol is None else '%s>%s' % (r, pcol)
        out.append((verb, tense, pol, scen, f))
    return out


GOLD = []   # (verb, tense, pol, scen, surface)


def addcol(verb, tense, pcol, aff, neg):
    for r, a, n in zip(ROWS, aff, neg):
        scen = r if pcol is None else '%s>%s' % (r, pcol)
        if a:
            GOLD.append((verb, tense, 'aff', scen, a))
        if n:
            GOLD.append((verb, tense, 'neg', scen, n))


def add(verb, tense, pol, scen, surf):
    GOLD.append((verb, tense, pol, scen, surf))


# ---------------------------------------------------------------------------
# 8.16  Nonpast, intransitive  (kheʔma, apma)
# ---------------------------------------------------------------------------
addcol('kheʔma', 'npst', None,
    ['khemeŋna','khemeŋciŋha','kheiwaŋha','khemeciya','kheiwha','khemekana',
     'khemecigha','kheiwagha','khemeʔna','khemeciha','ŋkheme'],
    ['ŋkhemeʔŋanna','ŋkhemenciŋanha','ŋkheiwaŋanha','ŋkhemencinha','ŋkheiwanha',
     'ŋkhemekanna','ŋkhemenciganha','ŋkheiwaganha','ŋkhemenna','ŋkhemencinha','ŋkhemen'])
addcol('apma', 'npst', None,
    ['ammeŋna','ammeŋciŋha','abiwaŋha','ammeciya','abiwha','ammekana',
     'ammecigha','abiwagha','ammeʔna','ammeʔciya','ŋamme'],
    ['ŋammeŋanna','ŋammenciŋanha','ŋabiwaŋanha','ŋammencinha','ŋabiwanha',
     'ŋammekanna','ŋamenciganha','ŋabiwaganha','ŋamenna','ŋamencinha','ŋamen'])

# ---------------------------------------------------------------------------
# 8.18  Past / Perfect / Past-perfect, intransitive  (apma)
# ---------------------------------------------------------------------------
addcol('apma', 'pst', None,
    ['abaŋna','abaŋciŋha','abiŋha','abaciha','abiha','abagana','abacigha',
     'abigha','abana','abaciha','ŋabahaci'],
    ['ŋabaŋanna','ŋabanciŋanha','ŋabiŋanha','ŋabancinha','ŋabinha','ŋabaganna',
     'ŋabanciganha','ŋabiganha','ŋabanna','ŋabancinha','ŋabanhaci'])
addcol('apma', 'prf', None,
    ['abamaŋna','abamaŋciŋha','abimiŋha','abamaciha','abimiha','abamagana',
     'abamacigha','abimigha','abamana','abamaciha','ŋabamhaci'],
    ['ŋabamaŋanna','ŋabamanciŋanha','ŋabimiŋanha','ŋabamancinha','ŋabiminha',
     'ŋabamaganna','ŋabamanciganha','ŋabimiganha','ŋabamanna','ŋabamancinha','ŋabamanhaci'])
addcol('apma', 'pstprf', None,
    ['abamasaŋna','abamasaŋciŋha','abimisiŋha','abamasaciha','abimisiha',
     'abamasagana','abamasacigha','abimisigha','abamasana','abamasaciya','ŋabamashaci'],
    ['ŋabamasaŋanna','ŋabamasanciŋanha','ŋabimisiŋanha','ŋabamasancinha','ŋabimisinha',
     'ŋabamasagana','ŋabamasanciganha','ŋabimisiganha','ŋabamasanna','ŋabamasancinha','ŋabamasanhaci'])

# ---------------------------------------------------------------------------
# 8.17  Nonpast, transitive  (tumma)
# ---------------------------------------------------------------------------
addcol('tumma', 'npst', '3sg',
    ['tundwaŋna','tummeŋcuŋna','tundwamŋana','tummecuna','tundwamna','tundwagana',
     'tummecugana','tundwamgana','tundwana','tummecuna','ndundwana'],
    ['ndundwaŋanna','ndummencuŋanna','ndundwamŋanna','ndummencunna','ndundwamninna',
     'ndundwaganna','ndummencuganna','ndundwamganna','ndundwanna','ndummencunna','ndundwaninna'])
addcol('tumma', 'npst', '3nsg',
    ['tundwaŋciŋha','tummeŋcuŋciŋha','tundwamcimŋha','tummecuciha','tundwamcimha',
     'tundwacigha','tummecucigha','tundwamcimgha','tundwaciya','tummecuciha','ndundwaciha'],
    ['ndundwaŋciŋanha','ndummencunciŋanha','ndundwamcimŋanha','ndummencuncinha','ndundwamcimninha',
     'ndundwanciganha','ndummencunciganha','ndundwamcimganha','ndundwancinha','ndummencuncinha','ndundwancininha'])
# 1>2 region
add('tumma','npst','aff','1sg>2sg','tummeʔnenna'); add('tumma','npst','neg','1sg>2sg','ndummeʔnenna')
add('tumma','npst','aff','1sg>2du','tummeʔnencina'); add('tumma','npst','neg','1sg>2du','ndummeʔnencinha')
add('tumma','npst','aff','1sg>2pl','tummeʔneninha'); add('tumma','npst','neg','1sg>2pl','ndummeʔneninha')
# 3>2 / 2>1 / 3>1 region (representative cells)
add('tumma','npst','aff','3sg>2du','tummecigha'); add('tumma','npst','neg','3sg>2du','ndummenciganha')
add('tumma','npst','aff','3sg>2pl','tundiwagha'); add('tumma','npst','neg','3sg>2pl','ndundiwaganha')
add('tumma','npst','aff','3sg>2sg','tummekana'); add('tumma','npst','neg','3sg>2sg','ndummekanna')
add('tumma','npst','aff','2sg>1sg','tummeŋgana'); add('tumma','npst','neg','2sg>1sg','ndummeŋganna')
add('tumma','npst','aff','2sg>1nsg','tummekaha'); add('tumma','npst','neg','2sg>1nsg','ndummekanha')
add('tumma','npst','aff','3sg>1sg','tummeŋna'); add('tumma','npst','neg','3sg>1sg','ndummeŋanna')
add('tumma','npst','aff','3sg>1nsg','tummeha'); add('tumma','npst','neg','3sg>1nsg','ndummenha')

# ---------------------------------------------------------------------------
# 8.20  Simple past, transitive  (chimma)
# ---------------------------------------------------------------------------
addcol('chimma', 'pst', '3sg',
    ['chimduŋna','chimdaŋcuŋna','chimdumŋana','chimdacuna','chimdumna','chimdugana',
     'chimdacugana','chimdumgana','chimduna','chimdacuna','nchimduna'],
    ['nchimduŋanna','nchimdancuŋanna','nchimdumŋanna','nchimdancunna','nchimdumninna',
     'nchimduganna','nchimdancuganna','nchimdumganna','nchimdunna','nchimdancunna','nchimduninna'])
addcol('chimma', 'pst', '3nsg',
    ['chimduŋciŋha','chimdaŋcuŋciŋha','chimdumcimŋha','chimdacuciha','chimdumcimha',
     'chimducigha','chimdacucigha','chimdumcimgha','chimduciya','chimdacuciha','nchimduciha'],
    ['nchimduŋciŋanha','nchimdancunciŋanha','nchimdumcimŋanha','nchimdancuncinha','nchimdumcimninha',
     'nchimdunciganha','nchimdancunciganha','nchimdumcimganha','nchimduncinha','nchimdancuncinha','nchimduncininha'])
add('chimma','pst','aff','1sg>2sg','chimnenna'); add('chimma','pst','neg','1sg>2sg','nchimnenna')
add('chimma','pst','aff','1sg>2du','chimnencinha'); add('chimma','pst','neg','1sg>2du','nchimnencinha')
add('chimma','pst','aff','1sg>2pl','chimneninha'); add('chimma','pst','neg','1sg>2pl','nchimneninha')
add('chimma','pst','aff','2sg>1sg','chimdaŋgana'); add('chimma','pst','neg','2sg>1sg','nchimdaŋganna')
add('chimma','pst','aff','2sg>1nsg','chimdagha'); add('chimma','pst','neg','2sg>1nsg','nchimdaganha')
add('chimma','pst','aff','3sg>1sg','chimdaŋna'); add('chimma','pst','neg','3sg>1sg','nchimdaŋanna')
add('chimma','pst','aff','3sg>1nsg','chimdaha'); add('chimma','pst','neg','3sg>1nsg','nchimdanha')
add('chimma','pst','aff','3sg>2du','chimdacigha'); add('chimma','pst','neg','3sg>2du','nchimdanciganha')
add('chimma','pst','aff','3sg>2pl','chimdigha'); add('chimma','pst','neg','3sg>2pl','nchimdiganha')

# ---------------------------------------------------------------------------
# 8.22  Perfect, transitive  (chimma)
# ---------------------------------------------------------------------------
addcol('chimma', 'prf', '3sg',
    ['chimduksuŋna','chimdamaŋcuŋna','chimduksumŋana','chimdamacuna','chimduksumna',
     'chimduksugana','chimdamacugana','chimduksumgana','chimduksuna','chimdamacuna','nchimduksuna'],
    ['nchimduksuŋanna','nchimdamancuŋanna','nchimduksumŋanna','nchimdamancunna','nchimduksumninna',
     'nchimduksuganna','nchimdamancuganna','nchimduksumganna','nchimduksunna','nchimdamancuna','nchimduksuninna'])
addcol('chimma', 'prf', '3nsg',
    ['chimduksuŋciŋha','chimdamaŋcuŋciŋha','chimduksumcimŋha','chimdamacuciha','chimduksumcimha',
     'chimduksucigha','chimdamacucigha','chimduksumcimgha','chimduksuciya','chimdamacuciha','nchimduksuciha'],
    ['nchimduksuŋciŋanha','nchimdamancunciŋanha','nchimduksumcimŋanha','nchimdamancuncinha','nchimduksumcimninha',
     'nchimduksunciganha','nchimdamancunciganha','nchimduksumcimganha','nchimduksuncinha','nchimdamancuncinha','nchimduksuncininha'])
add('chimma','prf','aff','2sg>1sg','chimdamaŋgana'); add('chimma','prf','neg','2sg>1sg','nchimdamaŋganna')
add('chimma','prf','aff','2sg>1nsg','chimdamagha'); add('chimma','prf','neg','2sg>1nsg','nchimdamaganha')
add('chimma','prf','aff','3sg>1sg','chimdamaŋna'); add('chimma','prf','neg','3sg>1sg','nchimdamaŋanna')
add('chimma','prf','aff','3sg>1nsg','chimdamha'); add('chimma','prf','neg','3sg>1nsg','nchimdamanha')

# ---------------------------------------------------------------------------
# 8.19  Simple past, transitive  (piʔma)
# ---------------------------------------------------------------------------
addcol('piʔma', 'pst', '3sg',
    ['piŋna','pyaŋcuŋna','pimŋana','pyacuna','pimna','pigana','pyacugana','pimgana','pina','pyacuna','mbina'],
    ['mbiŋanna','mbyancuŋanna','mbimŋanna','mbyancunna','mbimninna','mbiganna','mbyancuganna','mbimganna','mbinna','mbyancunna','mbininna'])
addcol('piʔma', 'pst', '3nsg',
    ['piŋciŋha','pyaŋcuŋciŋha','pimcimŋha','pyacuciha','pimcimha','picigha','pyacucigha','pimcimgha','piciya','pyacuciya','mbiciya'],
    ['mbiŋciŋanha','mbyancuŋciŋanha','mbimcimŋanha','mbyancuncinha','mbimcimninha','mbinciganha','mbyancunciganha','mbimcimganha','mbincinha','mbyancuncinha','mbincininha'])

# ---------------------------------------------------------------------------
# 8.21  Simple past, transitive  (cama)
# ---------------------------------------------------------------------------
addcol('cama', 'pst', '3sg',
    ['caŋna','cayaŋcuŋna','camŋana','cayacuna','camna','cogana','cayacugana','camgana','cona','cayacuna','njona'],
    ['njaŋanna','njayancuŋanna','njamŋanna','njayancunna','njamninna','njoganna','njayancuganna','njamganna','njonna','njayancunna','njoninha'])
addcol('cama', 'pst', '3nsg',
    ['caŋciŋha','cayaŋcuŋciŋha','camcimŋha','cayacuciha','camcimha','coːcigha','cayacucigha','camcimgha','cociya','cayacuciya','njociya'],
    ['njanciŋanha','njayancuŋciŋanha','njamcimŋanha','njayancuncinha','njamcimninha','njonciganha','njayancunciganha','njamcimganha','njoncinha','njayancuncinha','njoncininha'])

# ---------------------------------------------------------------------------
# 8.23  Subjunctive, intransitive  (kheʔma)
# ---------------------------------------------------------------------------
addcol('kheʔma', 'npst.sbjv', None,
    ['kheʔŋa','kheciŋ','kheiŋ','kheci','khei','kheka','kheciga','kheiga','khe','kheci','ŋkhe'],
    ['ŋkheʔŋanna','ŋkheciŋanna','ŋkheiŋanna','ŋkheciŋanna','ŋkheinna','ŋkhekanna',
     'ŋkheciganna','ŋkheiganna',None,None,None])
addcol('kheʔma', 'pst.sbjv', None,
    ['khyaŋ','khyañciŋ','kheiŋ','khyaci','khei','khyaga','khyaciga','kheiga','khya','khyaci','ŋkhya'],
    ['ŋkhyaŋan','ŋkhyañciŋan','ŋkheiŋan','ŋkhyancin','ŋkhein','ŋkhyagan',
     'ŋkhyancigan','ŋkheigan','ŋkhyan','ŋkhyancin','ŋkhyanin'])

# ---------------------------------------------------------------------------
# 8.25  Optative (intransitive, 3rd person)  (kheʔma)
# ---------------------------------------------------------------------------
add('kheʔma','opt','aff','3sg','kheʔni'); add('kheʔma','opt','neg','3sg','ŋkheʔninni')
add('kheʔma','opt','aff','3du','khecini'); add('kheʔma','opt','neg','3du','ŋkhecinni')
add('kheʔma','opt','aff','3pl','ŋkheʔni'); add('kheʔma','opt','neg','3pl','ŋkheʔninni')

# ---------------------------------------------------------------------------
# 8.26  Imperative, intransitive  (kheʔma, apma)
# ---------------------------------------------------------------------------
add('kheʔma','imp','aff','2sg','khya'); add('kheʔma','imp','neg','2sg','ŋkhyan')
add('kheʔma','imp','aff','2du','khyaci'); add('kheʔma','imp','neg','2du','ŋkhyancin')
add('kheʔma','imp','aff','2pl','khyani'); add('kheʔma','imp','neg','2pl','ŋkhyanin')
add('apma','imp','aff','2sg','aba'); add('apma','imp','neg','2sg','ŋaban')
add('apma','imp','aff','2du','abaci'); add('apma','imp','neg','2du','ŋabancin')
add('apma','imp','aff','2pl','abani'); add('apma','imp','neg','2pl','ŋabanin')


# ---------------------------------------------------------------------------
def run():
    only_fails = '--fails' in sys.argv
    # build the analysis input for every gold cell
    items = []   # (gold_tuple, analysis_or_None)
    for (verb, tense, pol, scen, surf) in GOLD:
        cls, kind = VERB[verb]
        ana = G.analysis_string(verb, cls, scen, 'intr' if kind == 'intr' else 'tr',
                                tense, pol)
        items.append(((verb, tense, pol, scen, surf), ana))

    # batch-generate
    queries = '\n'.join(a for (_, a) in items if a) + '\n'
    res = subprocess.run(['hfst-lookup', '-q', GEN], input=queries,
                         capture_output=True, text=True)
    gen = {}
    cur = None
    for line in res.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split('\t')
        if len(parts) >= 2:
            inp, out = parts[0], parts[1]
            if out.endswith('+?'):
                gen.setdefault(inp, [])
            else:
                gen.setdefault(inp, []).append(out)

    n = 0
    ok = 0
    fails = []
    by_para = {}
    for ((verb, tense, pol, scen, surf), ana) in items:
        n += 1
        key = (verb.split('<')[0], tense, pol)
        by_para.setdefault((tense, pol), [0, 0])
        by_para[(tense, pol)][1] += 1
        outs = gen.get(ana, []) if ana else []
        allowed = set(surf.split('|'))
        # documented source typo: -ci=ha prints as -ciya in some cells though
        # the grid predicts -ciha (spec §6.1 note).  Credit the predicted form.
        for a in list(allowed):
            if a.endswith('ciya'):
                allowed.add(a[:-4] + 'ciha')
        hit = any(o in allowed for o in outs)
        if hit:
            ok += 1
            by_para[(tense, pol)][0] += 1
        else:
            fails.append((verb, tense, pol, scen, surf, outs, ana))

    if not only_fails:
        print('=== held-out generation accuracy ===')
        print('overall: %d / %d = %.1f%%' % (ok, n, 100.0 * ok / n))
        print()
        print('by paradigm (tense, polarity):')
        for k in sorted(by_para):
            o, t = by_para[k]
            print('  %-22s %3d/%3d  %5.1f%%' % (str(k), o, t, 100.0 * o / t))
        print()
    print('=== mismatches (%d) ===' % len(fails))
    for (verb, tense, pol, scen, surf, outs, ana) in fails:
        got = ','.join(outs) if outs else '(none/+?)'
        print('%-7s %-10s %-4s %-12s gold=%-18s got=%s' %
              (verb, tense, pol, scen, surf, got))
    return ok, n


if __name__ == '__main__':
    run()
