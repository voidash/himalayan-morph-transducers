#!/bin/zsh
# Build the Khaling productive verb FST.  Proven command chain.
set -e
cd "$(dirname "$0")"
source /Users/cdjk/github/llm/transducer/env.sh

F=apertium-klr.klr

python3 klr_grid.py >/dev/null
python3 klr_build.py
python3 klr_twol.py

lexd -U $F.lexd $F.att
hfst-txt2fst $F.att -o $F.lexd.hfst
hfst-twolc $F.twol -o $F.twol.hfst 2>/dev/null
hfst-compose-intersect -1 $F.lexd.hfst -2 $F.twol.hfst -o $F.gen.hfst
echo "BUILD OK -> $F.gen.hfst"
