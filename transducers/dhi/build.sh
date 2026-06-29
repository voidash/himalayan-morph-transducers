#!/bin/zsh
# Build the Dhimal productive verb FST.  Proven command chain.
set -e
cd "$(dirname "$0")"
source /Users/cdjk/github/llm/transducer/env.sh

F=apertium-dhi.dhi

python3 dhi_build.py

lexd -U $F.lexd $F.att
hfst-txt2fst $F.att -o $F.lexd.hfst
hfst-twolc $F.twol -o $F.twol.hfst
hfst-compose-intersect -1 $F.lexd.hfst -2 $F.twol.hfst -o $F.gen.hfst
# the ANALYZER = inverted generator (surface King romanisation -> analysis)
hfst-invert $F.gen.hfst -o $F.morf.hfst
echo "BUILD OK -> $F.gen.hfst (generator)  $F.morf.hfst (analyzer)"
