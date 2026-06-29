#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
suz_relaxed_audit.py — cleanliness audit for the RELAXED passes + the SEPARATE
guesser, mirroring build/bantawa-prod/bap_relaxed_audit.py.

The strict FST audit (suz_audit.py) is unaffected by these passes — they wrap the
FST in Python and never modify it (re-confirmed: 29 illicit rejected, 40 garbage
+?, 16 well-formed analysed).  This script additionally checks that the relaxed
passes (vowel-length, orthographic tail) and the phonotactic guesser do not
spuriously rescue the canonical garbage non-words from suz_audit.GARBAGE:
  * vlen / orth : feed the strict FST; a garbage token is "rescued" only if some
    vowel-length / dental / glottal candidate is a real lexicon form.
  * guesser     : a good phonotactic guesser rejects illicit clusters and
    full reduplications; it may accept only genuinely phonotactic-valid shapes.
Reports per-pass accept/reject over the garbage list.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import suz_relaxed as R
import suz_audit as A   # reuse the canonical GARBAGE list


def main():
    garbage = A.GARBAGE
    layers = R.analyze_layers(list(garbage))
    print("=== RELAXED-pass behaviour on the %d garbage non-words ===" % len(garbage))
    print("(strict already rejects all of them — see suz_audit.py)")
    rej = {"vlen": 0, "orth": 0, "guess": 0}
    acc = {"vlen": [], "orth": [], "guess": []}
    for g in garbage:
        L = layers[g]
        for st in ("vlen", "orth", "guess"):
            if L[st]:
                acc[st].append(g)
            else:
                rej[st] += 1
    n = len(garbage)
    for st, label in (("vlen", "vowel-length "), ("orth", "orthog. tail "),
                      ("guess", "GUESSER      ")):
        print("%s : reject %2d/%d ; accept %2d/%d" % (label, rej[st], n, len(acc[st]), n))
        for g in acc[st]:
            extra = "  -> %s" % R.guess(g) if st == "guess" else ""
            print("      ACCEPT %-18s%s" % (g, extra))
    rescued = [g for g in garbage if layers[g]["vlen"] or layers[g]["orth"] or layers[g]["guess"]]
    print("\nany-relaxed-pass rescued    : %d/%d" % (len(rescued), n))
    print("guesser clean rate (reject) : %d/%d = %.1f%%"
          % (rej["guess"], n, 100.0 * rej["guess"] / n))
    print("relaxed (vlen+orth) clean   : %d/%d = %.1f%%"
          % (sum(1 for g in garbage if not (layers[g]["vlen"] or layers[g]["orth"])),
             n, 100.0 * sum(1 for g in garbage if not (layers[g]["vlen"] or layers[g]["orth"])) / n))
    return rescued


if __name__ == "__main__":
    main()
