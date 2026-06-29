#!/bin/zsh
# Build the Thulung productive verb FST.  Proven Apertium command chain.
set -e
cd "$(dirname "$0")"
source /Users/cdjk/github/llm/transducer/env.sh

F=apertium-tdh.tdh

python3 tdh_build.py

lexd -U $F.lexd $F.att
hfst-txt2fst $F.att -o $F.lexd.hfst
hfst-twolc $F.twol -o $F.twol.hfst
hfst-compose-intersect -1 $F.lexd.hfst -2 $F.twol.hfst -o $F.gen.hfst
echo "BUILD OK -> $F.gen.hfst"
