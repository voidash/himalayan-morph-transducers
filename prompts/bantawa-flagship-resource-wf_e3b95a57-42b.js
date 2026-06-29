export const meta = {
  name: 'bantawa-flagship-resource',
  description: 'Turn the Bantawa transducer into a complete resource: lexical scale-up (739 verbs) + Devanagari<->IPA bridge -> naive corpus coverage -> precision/recall vs Doornenbal glossed texts + overgeneration tests',
  phases: [
    { title: 'Prep', detail: 'lexical scale-up + Devanagari<->IPA transliterator (parallel)' },
    { title: 'Coverage', detail: 'naive coverage + ambiguity on the real Bantawa corpus' },
    { title: 'Evaluate', detail: 'precision/recall vs human-glossed texts + overgeneration/negative tests' },
  ],
}

const ENV = 'source /Users/cdjk/github/llm/transducer/env.sh'
const FST = '/Users/cdjk/github/llm/transducer/build/bantawa-prod'
const SPEC = '/Users/cdjk/github/llm/transducer/build/bantawa'
const GTXT = '/Users/cdjk/github/llm/rai-speech-toolkit/data/raw/bantawa/doornenbal_grammar.txt'
const GPDF = '/Users/cdjk/github/llm/rai-speech-toolkit/data/raw/bantawa/doornenbal_2009_grammar_of_bantawa.pdf'
const DICT = '/Users/cdjk/github/llm/rai-speech-toolkit/dialects/central/bantawa/dict/bantawa-english.dict.jsonl'
const TEXTBOOK = '/Users/cdjk/github/llm/rai-speech-toolkit/dialects/central/bantawa/mono/bantawa.cdc-textbook.jsonl'
const UDHR = '/Users/cdjk/github/llm/rai-speech-toolkit/data/raw/udhr/bap.ocr.txt'
const REFDEV = '/Users/cdjk/github/llm/transducer/reference/apertium-lif/dev'

const SCALE_SCHEMA = { type: 'object', properties: {
  compiledAfterScaleup: { type: 'boolean' }, verbStemsLoaded: { type: 'number' }, nounAdjAdvLoaded: { type: 'number' },
  totalLexemes: { type: 'number' }, classCoverage: { type: 'string' }, paradigmAccuracyHeld: { type: 'string' },
  analyzerArtifact: { type: 'string' }, files: { type: 'array', items: { type: 'string' } }, notes: { type: 'string' } },
  required: ['compiledAfterScaleup', 'verbStemsLoaded', 'totalLexemes', 'analyzerArtifact'] }
const TRANSLIT_SCHEMA = { type: 'object', properties: {
  approach: { type: 'string' }, directionBuilt: { type: 'string' }, roundTripAccuracy: { type: 'string' },
  ambiguities: { type: 'string' }, toolPath: { type: 'string' }, files: { type: 'array', items: { type: 'string' } }, notes: { type: 'string' } },
  required: ['directionBuilt', 'toolPath'] }
const COVERAGE_SCHEMA = { type: 'object', properties: {
  corpora: { type: 'string' }, totalTokens: { type: 'number' }, naiveCoveragePct: { type: 'number' },
  ambiguityPerToken: { type: 'number' }, topUnknowns: { type: 'string' }, unknownBreakdown: { type: 'string' },
  translitLossNote: { type: 'string' }, comparedToLimbuPaper: { type: 'string' }, notes: { type: 'string' } },
  required: ['naiveCoveragePct', 'totalTokens', 'comparedToLimbuPaper'] }
const EVAL_SCHEMA = { type: 'object', properties: {
  goldSource: { type: 'string' }, goldTokens: { type: 'number' }, precisionPct: { type: 'number' }, recallPct: { type: 'number' }, fScore: { type: 'number' },
  overgenTestsRun: { type: 'string' }, overgenFailures: { type: 'string' }, illicitCombosRejected: { type: 'string' },
  errorAnalysis: { type: 'string' }, honestLimitations: { type: 'string' } },
  required: ['goldSource', 'precisionPct', 'recallPct', 'overgenTestsRun', 'honestLimitations'] }

phase('Prep')
const [scale, translit] = await parallel([
  () => agent(
    `LEXICAL SCALE-UP of the Bantawa (bap) transducer. SETUP: \`${ENV}\`. The productive build is at ${FST} (apertium-bap.bap.lexd/.twol, bap_grid.py, bap_build.py). It currently carries only ~10 model verbs but the agreement machine is stem-independent.
Load the FULL lexicon: from ${SPEC}/bantawa_stems.tsv (has lemma, ipa, pos, conj_class for the 739 classified verbs + nouns/adj/adv) and ${DICT}, add EVERY classified verb as a one-line VStem entry with its conjugation class, and the open-class nouns/adjectives/adverbs/pronouns as root entries. The 47 unclassified verbs: assign a best-guess default class and FLAG them. Modify bap_build.py / the lexd generator to emit these (do NOT hand-write 739 lines — script it from the TSV). Rebuild (lexd -U; hfst-txt2fst; hfst-twolc; hfst-compose-intersect; then hfst-invert the generator to make the ANALYZER apertium-bap.bap.morf.hfst). 
VERIFY: it still compiles; spot-check that a sample of the previously-passing gold paradigm cells STILL generate correctly (scale-up must not break the agreement machine); report how many verbs/lexemes loaded, class coverage, and whether paradigm accuracy held. Return the structured report incl. the analyzer artifact path.`,
    { label: 'scaleup', phase: 'Prep', schema: SCALE_SCHEMA }
  ),
  () => agent(
    `Build a DEVANAGARI->IPA transliterator for Bantawa so we can run the IPA-built analyzer over the Devanagari corpus. SETUP: \`${ENV}\`. 
The transducer is in Doornenbal (2009) IPA (ʔ, ɨ, ŋ, vowels a e i o u ɨ, stem codas p t k m n ŋ, nasalization ĩ/ã). The corpus is Devanagari. Derive the Devanagari<->IPA correspondence from the grammar ${GTXT} (and ${GPDF} if needed) and by inspecting actual corpus bytes in ${TEXTBOOK} and ${UDHR}. Handle: inherent /a/=ə, virama codas, the glottal stop convention, ɨ (high central vowel), and any ZWJ/ZWNJ artifacts. 
Build a deterministic transliterator (a Python script and/or an hfst/lsx FST) that maps Devanagari Bantawa tokens -> Doornenbal-IPA. Validate it ROUND-TRIPS / matches on a sample of forms whose IPA you can confirm from the dict ${DICT} (which has both). Report direction built, round-trip accuracy on the sample, known ambiguities (e.g. unmarked glottal/length), and the tool path. Write tools to ${FST}/translit/. Return the structured report.`,
    { label: 'translit', phase: 'Prep', schema: TRANSLIT_SCHEMA }
  )
])

phase('Coverage')
const coverage = await agent(
  `Measure NAIVE COVERAGE of the scaled Bantawa analyzer on the REAL corpus. SETUP: \`${ENV}\`. 
Analyzer: ${scale && scale.analyzerArtifact} (the inverted, scaled-up analyzer at ${FST}). Transliterator: ${translit && translit.toolPath} (Devanagari->IPA, from the Prep phase). 
Corpora: ${TEXTBOOK} (Class-6 textbook, ~19,576 Devanagari tokens) and ${UDHR} (~1,574 tokens). Extract the Bantawa text, tokenize on whitespace, transliterate Devanagari->IPA, then run each token through the analyzer (hfst-proc -w on the .morf.hfst, or compile to a .bin and use the apertium coverage pipeline at ${REFDEV}/coverage-lt.sh / coverage-hfst.sh). 
COMPUTE (use awk, not 'calc'): naive coverage % = analyzed tokens / total; ambiguity = analyses/token; the top-20 unknown tokens; and a breakdown of unknowns (native OOV stems vs loanwords/Nepali vs proper names vs numerals/punctuation vs transliteration failures). Be explicit about how much loss is TRANSLITERATION vs genuine OOV. Compare to the CHiPSAL Limbu paper's 60.6% naive coverage. Return the structured report.`,
  { label: 'coverage', phase: 'Coverage', schema: COVERAGE_SCHEMA }
)

phase('Evaluate')
const evaluation = await agent(
  `Measure PRECISION/RECALL of the Bantawa analyzer against HUMAN gold, and run OVERGENERATION tests. SETUP: \`${ENV}\`. Analyzer at ${FST}.
GOLD (human, non-circular): Doornenbal (2009) includes INTERLINEAR GLOSSED TEXTS / a text collection — these are human-annotated by the linguist. Find them in ${GTXT} (search for the text/appendix section with morpheme-segmented glossed sentences) and/or ${GPDF}. Extract a sample of glossed Bantawa verb/word forms with their morphological analyses as the gold. (This is the defensible human gold; do NOT use LLM-extracted paradigm cells here.)
PRECISION/RECALL: run the analyzer on the gold forms and compare returned analyses to the human glosses (adapt ${REFDEV}/precisionRecall.py). Report precision (% of returned analyses that are correct), recall (% of gold analyses returned), F-score, and the gold token count.
OVERGENERATION / NEGATIVE TESTS: (a) feed IMPOSSIBLE agreement combinations / illicit tag bundles and confirm the generator rejects them (returns nothing); (b) feed random/garbage stems and non-Bantawa tokens to the analyzer and confirm they return unknown, not spurious analyses; (c) sample N generated forms and judge how many are licit. Report whether the FST overgenerates (accepts nonsense) — a coverage number is worthless without this.
Return the structured report incl. an honest error analysis and limitations (dialect, OCR noise, unclassified verbs, transliteration loss, gold-sample size).`,
  { label: 'evaluate', phase: 'Evaluate', schema: EVAL_SCHEMA }
)

return { scale, translit, coverage, evaluation }