#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bap_relaxed_audit.py — cleanliness audit for the RELAXED passes + guesser.

The strict FST audit (bap_audit.py) is unaffected by these passes (they wrap the
FST in Python and never modify it). This script additionally checks that the
RELAXED layers do not spuriously rescue the 28 phonotactic-garbage non-words:
  * /ɨ restoration  : feeds strict; a garbage token is "rescued" only if some
    /ɨ candidate is a real lexicon form.
  * dialect         : tɨ-substitution then strict; rescued only via a real 2nd-
    person reading.
  * GUESSER         : a good phonotactic guesser should reject illicit clusters /
    triplications and may accept only genuinely phonotactic-valid shapes.
Reports per-pass accept/reject over the 28 garbage tokens.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bap_relaxed as R
import bap_audit as A   # reuse the canonical GARBAGE list


def main():
    garbage = A.GARBAGE
    layers = R.analyze_layers(list(garbage))
    print('=== RELAXED-pass behaviour on the 28 garbage non-words ===')
    print('(strict already rejects all 28 — see bap_audit.py)')
    rej = {'i': 0, 'dial': 0, 'orth': 0, 'guess': 0}
    acc = {'i': [], 'dial': [], 'orth': [], 'guess': []}
    for g in garbage:
        L = layers[g]
        for st in ('i', 'dial', 'orth', 'guess'):
            if L[st]:
                acc[st].append((g, L[st][0]))
            else:
                rej[st] += 1
    for st, label in (('i', '/ɨ restoration'), ('dial', 'dialect altern.'),
                      ('orth', 'orthog. tail  '), ('guess', 'GUESSER       ')):
        print('%s : reject %2d/28 ; accept %2d/28'
              % (label, rej[st], len(acc[st])))
        for g, a in acc[st]:
            print('      ACCEPT %-18s -> %s' % (g, a))
    # overall: a garbage token is "rescued" if ANY relaxed pass accepts it
    rescued = [g for g in garbage
               if (layers[g]['i'] or layers[g]['dial']
                   or layers[g]['orth'] or layers[g]['guess'])]
    print('\nany-relaxed-pass rescued: %d/28' % len(rescued))
    print('guesser clean rate (reject): %d/28 = %.1f%%'
          % (rej['guess'], 100.0 * rej['guess'] / len(garbage)))
    return rescued, rej


if __name__ == '__main__':
    main()
