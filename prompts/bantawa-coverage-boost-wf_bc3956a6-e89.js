export const meta = {
  name: 'bantawa-coverage-boost',
  description: "Execute Codex's coverage plan for Bantawa: expand morphology (infinitive/nominalizer) + lexicon (closed-class + mined corpus stems, separate lexicons) with audit gates, then /ɨ-restoration + dialect alternant + guesser, re-measure with honest strict/relaxed/guesser breakdown",
  phases: [
    { title: 'Expand', detail: 'infinitive+nominalizer cells, closed-class + frequency-ranked mined stems (separate lexicons), re-audit precision' },
    { title: 'Measure', detail: 'strict-then-relaxed /ɨ pass + Homtāṅ dialect alternant + tagged guesser; re-measure coverage by token class' },
  ],
}

const ENV = 'source /Users/cdjk/github/llm/transducer/env.sh'
const FST = '/Users/cdjk/github/llm/transducer/build/bantawa-prod'
const SPEC = '/Users/cdjk/github/llm/transducer/build/bantawa'
const GTXT = '/Users/cdjk/github/llm/rai-speech-toolkit/data/raw/bantawa/doornenbal_grammar.txt'
const DICT = '/Users/cdjk/github/llm/rai-speech-toolkit/dialects/central/bantawa/dict/bantawa-english.dict.jsonl'
const TEXTBOOK = '/Users/cdjk/github/llm/rai-speech-toolkit/dialects/central/bantawa/mono/bantawa.cdc-textbook.jsonl'
const UDHR = '/Users/cdjk/github/llm/rai-speech-toolkit/data/raw/udhr/bap.ocr.txt'

const EXPAND_SCHEMA = { type: 'object', properties: {
  infinitiveNominalizerAdded: { type: 'string' }, closedClassAdded: { type: 'number' }, minedStemsAdded: { type: 'number' },
  minedMethod: { type: 'string' }, separateLexicons: { type: 'string' }, compiled: { type: 'boolean' },
  paradigmHeld: { type: 'string' }, illicitStillRejected: { type: 'string' }, garbageStillRejected: { type: 'string' },
  newLexiconSize: { type: 'number' }, analyzerArtifact: { type: 'string' }, notes: { type: 'string' } },
  required: ['compiled', 'paradigmHeld', 'illicitStillRejected', 'newLexiconSize', 'analyzerArtifact'] }
const MEASURE_SCHEMA = { type: 'object', properties: {
  baselineCoveragePct: { type: 'number' },
  strictCoveragePct: { type: 'number' }, strictPlusIPct: { type: 'number' }, strictPlusIPlusGuesserPct: { type: 'number' },
  wordOnlyStrictPct: { type: 'number' }, ambiguityPerToken: { type: 'number' },
  iRestorationGain: { type: 'string' }, dialectAlternantGain: { type: 'string' }, guesserGain: { type: 'string' },
  breakdownByTokenClass: { type: 'string' }, overgenStillClean: { type: 'string' },
  comparedToCeiling: { type: 'string' }, honestSummary: { type: 'string' } },
  required: ['strictCoveragePct', 'strictPlusIPct', 'strictPlusIPlusGuesserPct', 'honestSummary'] }

phase('Expand')
const expand = await agent(
  `Expand the Bantawa (bap) transducer's morphology + lexicon to raise corpus coverage, following Codex's plan. SETUP: \`${ENV}\`. Build is at ${FST} (apertium-bap.bap.lexd/.twol, bap_grid.py, bap_build.py, bap_lexicon.py). Current strict naive coverage = 23%; the analyzer is CLEAN (no overgeneration) and held-out paradigm = 143/143. Do NOT break either.

DO THESE (keep guessed/mined material in SEPARATE lexicons from gold, per Codex's overgeneration control):
1. INFINITIVE + NOMINALIZER cells: the FST currently cannot recognize its own -ma citation/infinitive form (no zero-agreement cell) or nominalized verb forms. Add the infinitive/citation -ma and the nominalizer(s) to the verb morphotactics (read ${SPEC}/bantawa_verb_paradigm.md and ${GTXT} for the exact -ma infinitive + nominalizer morphology). These are high-frequency.
2. CLOSED-CLASS + BARE NON-VERB entries from the dict ${DICT}: the scale-up excluded closed-class POS (particles, postpositions, conjunctions, numerals, pronouns, verb-suffixes used as words) and may have missed bare nouns. Add them as root entries.
3. CORPUS STEM MINING (frequency-ranked): tokenize ${TEXTBOOK} + ${UDHR}, transliterate Deva->IPA with ${FST}/translit/deva2ipa.py, run the current analyzer, collect the UNKNOWN tokens ranked by frequency. Take the top ~150-300; for each, try to confirm a lemma+POS(+conj class for verbs) from the dict ${DICT} / glossary in ${GTXT}. Add the CONFIDENT ones to a SEPARATE 'mined' lexicon; verbs get a conjugation class only if you can justify it from shape+gloss, else mark them noun/uninflected to avoid overgeneration. Log what you added and your confidence.

Then rebuild (lexd -U; hfst-txt2fst; hfst-twolc; hfst-compose-intersect; hfst-invert -> apertium-bap.bap.morf.hfst). RE-AUDIT (mandatory): held-out paradigm must STILL be 143/143; the 16 illicit agreement bundles must STILL be rejected; the 28 garbage tokens must STILL return unknown. If any regress, fix or revert. Report what you added, new lexicon size, and the audit results. Return the structured report.`,
  { label: 'expand', phase: 'Expand', schema: EXPAND_SCHEMA }
)

phase('Measure')
const measure = await agent(
  `Add relaxed-analysis passes + a guesser to the Bantawa analyzer and RE-MEASURE coverage with an HONEST breakdown. SETUP: \`${ENV}\`. Expanded analyzer: ${expand && expand.analyzerArtifact} at ${FST}. Transliterator: ${FST}/translit/deva2ipa.py. Corpora: ${TEXTBOOK} (~19,576 tok) + ${UDHR} (~1,574 tok).

IMPLEMENT (per Codex):
1. STRICT-THEN-RELAXED /ɨ RESTORATION: for each token, run STRICT analysis first; if no analysis, try a BOUNDED set of /ɨ-restoration candidates (replace up to 2 of a/u/i with ɨ, cap ~16 candidates), re-analyze, tag those readings +Orth/RestoredI. Bound the explosion (vowel nuclei only, k<=2, cache).
2. DIALECT ALTERNANT: the textbook is partly Homtāṅ dialect (2nd-person agent prefix ɨ- where central Sindrāṅ uses tɨ-). Add the ɨ- alternant as a relaxed reading tagged +Dial/Hom (do not pollute the strict central analyzer).
3. GUESSER (separate, tagged): a weighted open-class fallback that analyzes any phonotactically-valid unknown stem + recognized affixes as an unknown-stem reading tagged +Guess. Keep it a SEPARATE analyser variant.

RE-MEASURE on the full corpus and report a BREAKDOWN (Codex is emphatic these must be SEPARATE numbers, never folded together):
- baseline (23%), STRICT coverage now (after Expand), STRICT+/ɨ-restored, STRICT+/ɨ+dialect, and "with GUESSER" (separate column).
- word-only strict (excluding punctuation/numerals from the denominator) vs all-tokens.
- ambiguity per token; coverage by token class (native / loan / punct-numeral / proper-name / translit-fail).
- the marginal gain (pp and tokens) attributable to EACH of: the Expand phase, /ɨ restoration, dialect alternant, guesser.
CONFIRM the analyzer is STILL clean: re-run the 16 illicit + 28 garbage tests on the strict analyzer. Compare to Codex's thresholds (~30% with /ɨ alone, ~40% with morphology+stems, 40-45% honest ceiling). Return the structured report with an honest summary.`,
  { label: 'measure', phase: 'Measure', schema: MEASURE_SCHEMA }
)

return { expand, measure }