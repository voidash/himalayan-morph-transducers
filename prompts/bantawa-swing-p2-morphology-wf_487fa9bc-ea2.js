export const meta = {
  name: 'bantawa-swing-p2-morphology',
  description: 'Phase 2: add nominal inflection (case/number/possessive) + verbal progressive/converb/copula, fix tokenization/orthography artifacts (enumerator bullets, stray anusvara, schwa/glottal), re-audit + re-measure',
  phases: [
    { title: 'Build', detail: 'nominal+verbal morphology (lexd) and tokenization/orthography hygiene (translit), parallel' },
    { title: 'Measure', detail: 're-audit no-overgeneration + re-measure coverage with honest breakdown' },
  ],
}

const ENV = 'source /Users/cdjk/github/llm/transducer/env.sh'
const FST = '/Users/cdjk/github/llm/transducer/build/bantawa-prod'
const SPEC = '/Users/cdjk/github/llm/transducer/build/bantawa'
const GTXT = '/Users/cdjk/github/llm/rai-speech-toolkit/data/raw/bantawa/doornenbal_grammar.txt'
const TEXTBOOK = '/Users/cdjk/github/llm/rai-speech-toolkit/dialects/central/bantawa/mono/bantawa.cdc-textbook.jsonl'
const UDHR = '/Users/cdjk/github/llm/rai-speech-toolkit/data/raw/udhr/bap.ocr.txt'

const MORPH_SCHEMA = { type: 'object', properties: {
  nominalInflectionAdded: { type: 'string' }, verbalFormsAdded: { type: 'string' }, compoundsHandled: { type: 'string' },
  compiled: { type: 'boolean' }, paradigmHeld: { type: 'string' }, illicitRejected: { type: 'string' }, garbageRejected: { type: 'string' },
  newAnalyzableForms: { type: 'string' }, overgenRisk: { type: 'string' }, files: { type: 'array', items: { type: 'string' } }, notes: { type: 'string' } },
  required: ['nominalInflectionAdded', 'verbalFormsAdded', 'compiled', 'paradigmHeld', 'illicitRejected'] }
const TOK_SCHEMA = { type: 'object', properties: {
  artifactsFixed: { type: 'string' }, enumeratorBulletsHandled: { type: 'string' }, orthographicTail: { type: 'string' },
  tokensRecovered: { type: 'string' }, denominatorChange: { type: 'string' }, toolPath: { type: 'string' }, notes: { type: 'string' } },
  required: ['artifactsFixed', 'tokensRecovered', 'toolPath'] }
const MEASURE_SCHEMA = { type: 'object', properties: {
  preP2StrictPlusI: { type: 'number' }, strictCoveragePct: { type: 'number' }, strictPlusIPct: { type: 'number' },
  wordOnlyCleanedPct: { type: 'number' }, guesserPct: { type: 'number' }, ambiguityPerToken: { type: 'number' },
  marginalGains: { type: 'string' }, overgenClean: { type: 'string' }, topRemainingUnknowns: { type: 'string' },
  trajectoryVsCeiling: { type: 'string' }, honestSummary: { type: 'string' } },
  required: ['strictCoveragePct', 'strictPlusIPct', 'wordOnlyCleanedPct', 'honestSummary'] }

phase('Build')
const [morph, tok] = await parallel([
  () => agent(
    `Add MORPHOLOGICAL COMPLETENESS to the Bantawa (bap) transducer — the real coverage lever now (Phase 1 proved lexicon is largely saturated; the gap is INFLECTED forms of known stems). SETUP: \`${ENV}\`. Build at ${FST} (apertium-bap.bap.lexd, bap_build.py, bap_grid.py, bap_lexicon.py). Current strict+/ɨ coverage = 45.8%; ~4,468 lexemes (incl. ~3,300 noun stems currently only recognized BARE).
ADD (read ${SPEC}/bantawa_nominal.md and ${GTXT} for exact morphology; cite Doornenbal sections):
1. NOMINAL INFLECTION as continuation classes on noun/pronoun roots: case enclitics (ERG/INSTR =ʔa/-a, GEN =ʔo, DAT -lai, the altitudinal locatives -da/-du/-ya/-yu, ablative, comitative), number (non-singular -ci), and the possessive prefixes (1 a-, 2 ɨ-/tɨ-, 3 u-/o- etc). This lets every noun stem appear INFLECTED, not just bare — potentially the biggest single lever. Case can STACK (gen+loc) per Doornenbal.
2. VERBAL non-finite/aspect forms still missing: PROGRESSIVE aspect, CONVERBS (sequential/simultaneous/causal), COPULA, and any high-frequency nominalized/participial forms not already covered.
3. COMPOUNDS: a compound continuation (noun+noun, e.g. taya+kʰim 'house') with restrictions, OR at minimum recognize the head; use the compound_parts data in ${FST}/bantawa_biglex.tsv.
KEEP IT STEM-INDEPENDENT and in SEPARATE lexicons/continuation classes; do NOT modify the verb agreement grid (bap_grid.py) or break the twol. Rebuild (lexd -U; hfst-txt2fst; hfst-twolc; hfst-compose-intersect; hfst-invert). RE-AUDIT (must still pass): held-out paradigm 143/143; 16 illicit bundles rejected; 28 garbage unknown. Nominal inflection is the main overgeneration risk (case-stacking can over-license) — constrain it and report. Return the structured report.`,
    { label: 'morphology', phase: 'Build', schema: MORPH_SCHEMA }
  ),
  () => agent(
    `Fix the Bantawa TOKENIZATION + ORTHOGRAPHY artifacts that pollute the coverage denominator and lose real tokens. SETUP: \`${ENV}\`. Transliterator at ${FST}/translit/deva2ipa.py; corpora ${TEXTBOOK} + ${UDHR}; ranked unknowns in ${FST}/bap_unknowns.tsv.
DIAGNOSED ISSUES: the top "unknowns" k(122), kʰ(121), g(107), gʰ(82), ŋ(51) are NOT words — k)/kʰ)/ग) are ENUMERATOR BULLETS ("(a)(b)(c)(d)") and bare ं is stray anusvara. These must be classified as PUNCTUATION/non-words and excluded from the WORD-ONLY denominator (legitimate per standard coverage practice — but report all-tokens too, transparently; do NOT silently inflate).
DO: (1) improve tokenization to detect enumerator bullets (consonant + ")"), danda, digits, list markers, stray combining marks -> a separate PUNCT/NUMERAL class, not word tokens. (2) Address the remaining orthographic tail the /ɨ pass doesn't catch: schwa /ə/ (written 'a'), glottal /ʔ/ (unwritten), and any retroflex/loan handling — as bounded relaxed-analysis candidates (tagged), not into the strict analyzer. (3) Quantify how many real tokens are recovered vs how many are correctly reclassified as non-words. Update the coverage harness (bap_coverage.py) token classifier accordingly. Report what you fixed, tokens recovered, the denominator change (word-only before/after), and the tool path. Return the structured report.`,
    { label: 'tokenize-ortho', phase: 'Build', schema: TOK_SCHEMA }
  )
])

phase('Measure')
const measure = await agent(
  `Re-measure Bantawa coverage after Phase 2 (morphology + tokenization/orthography fixes). SETUP: \`${ENV}\`. Build at ${FST}. The morphology agent rebuilt the analyzer; the tokenization agent updated the harness/transliterator. Corpora: ${TEXTBOOK} + ${UDHR}. Pre-Phase-2 reference = 45.8% strict+/ɨ word-only.
RE-AUDIT first (must still pass): held-out paradigm 143/143; 16 illicit agreement bundles rejected by the generator; 28 garbage tokens unknown. Report any overgeneration the morphology introduced.
RE-MEASURE with the honest breakdown (SEPARATE columns, never folded): STRICT, STRICT+/ɨ, word-only-on-CLEANED-denominator (enumerator bullets/punct/numerals excluded), all-tokens, and guesser (separate). Report: the MARGINAL gain from (a) nominal inflection, (b) verbal forms, (c) compounds, (d) tokenization cleanup; ambiguity/token; the new top-20 remaining unknowns; and the trajectory vs Codex's 40-45% ceiling and the 50-60% target. Be brutally honest about whether morphology moved the needle more than lexicon did, and what (if anything) could still close the gap to 50-60%. Return the structured summary.`,
  { label: 'measure-p2', phase: 'Measure', schema: MEASURE_SCHEMA }
)

return { morph, tok, measure }