#!/bin/sh
# Build the Sunwar productive verb transducer from scratch.
# Requires the no-sudo Apertium toolchain:  source ../../env.sh
set -e
cd "$(dirname "$0")"

python3 suz_lexicon.py          # (re)extract the big external lexicon -> suz_biglex.tsv
python3 suz_build.py            # emit lexd (model paradigm + SEPARATE big lexicons)
lexd -U apertium-suz.suz.lexd apertium-suz.suz.att
hfst-txt2fst apertium-suz.suz.att -o apertium-suz.suz.lexd.hfst
hfst-twolc apertium-suz.suz.twol -o apertium-suz.suz.twol.hfst
hfst-compose-intersect -1 apertium-suz.suz.lexd.hfst \
                       -2 apertium-suz.suz.twol.hfst \
                       -o apertium-suz.suz.gen.hfst
# the ANALYZER = inverted generator (surface Borchers romanisation -> analysis)
hfst-invert apertium-suz.suz.gen.hfst -o apertium-suz.suz.morf.hfst
# optimized-lookup analyzer for the corpus coverage pass (hfst-proc -w); it
# normalises the combining-tilde nasal vowels that plain hfst-lookup mis-handles.
hfst-fst2fst -O -i apertium-suz.suz.morf.hfst -o apertium-suz.suz.morf.ol
echo "built apertium-suz.suz.gen.hfst (generator) + apertium-suz.suz.morf.hfst"
echo "      + apertium-suz.suz.morf.ol (optimized-lookup analyzer for coverage)"
