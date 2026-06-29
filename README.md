# Finite-State Morphological Transducers for Six Himalayan Languages

LLM-bootstrapped Apertium (`lexd`/`twol`) morphological transducers for six low-resource
languages of eastern Nepal, spanning three verb-agreement architectures:

- **Biactantial** (Kiranti, agent+patient agreement): Yakkha, Bantawa, Khaling, Thulung
- **Single-argument**: Dhimal
- **Subject-conjugation**: Sunwar

Companion code for the paper *"Bootstrapping Finite-State Morphological Transducers for
Six Himalayan Languages from Reference Grammars"* (APSIPA ASC 2026, SLP track).

## Results (see paper)
- Held-out paradigm generation: **89.8–100%** exact-match, all audit-verified productive.
- Corpus coverage (3 corpus languages): **Dhimal 66.2%, Sunwar 56.2%, Bantawa 52.1%**.
- All analyzers reject illicit feature bundles and out-of-vocabulary garbage in our
  negative suites — no measured overgeneration.

## Contents
- `transducers/<lang>/` — the **stem-independent morphotactic generator** (`*_grid.py`),
  the morphophonology (`*.twol`), and the build / test / audit / coverage scripts.
- `transliterators/` — Devanagari→IPA bridges for the corpus languages.
- `prompts/` — the workflow scripts (LLM prompts) that generated the transducers.
- `paper/` — the paper source and PDF.

## Not included (licensing)
The reference grammars, dictionaries, and corpora are third-party copyrighted works.
The **stem lexica derived from them and the source corpora are NOT redistributed here**;
regenerate them with the provided scripts from sources you obtain separately.
Non-redistributable sources (e.g. SIL dictionaries) are excluded. The released
`*_grid.py` morphotactics and `*.twol` morphophonology contain no third-party lexical data.

## Build
Requires the Apertium toolchain (lttoolbox, hfst, lexd, vislcg3). Each language's
`build.sh` runs `lexd → hfst-txt2fst → hfst-twolc → hfst-compose-intersect → hfst-invert`,
after the generator emits the `lexd` from the abstract paradigm + a stem lexicon you supply.

## License
GPL-3.0 (matching the Apertium ecosystem). See `LICENSE`.

## Citation
Ashish Thapa. *Bootstrapping Finite-State Morphological Transducers for Six Himalayan
Languages from Reference Grammars.* APSIPA ASC 2026.
