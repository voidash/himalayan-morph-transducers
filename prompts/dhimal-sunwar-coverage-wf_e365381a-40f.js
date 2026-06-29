export const meta = {
  name: 'dhimal-sunwar-coverage',
  description: 'Replicate the proven Bantawa coverage recipe for Dhimal (single-arg) + Sunwar (subject-conj): lexical scale-up -> morphology completeness -> Devanagari bridge + naive coverage, with audit gates and honest strict/relaxed/guesser breakdown',
  phases: [
    { title: 'ScaleLex', detail: 'expand lexicon from biggest available dictionary/glossary' },
    { title: 'Morphology', detail: 'nominal inflection + language-appropriate non-finite/aspect forms + tokenization' },
    { title: 'Measure', detail: 'Devanagari->IPA bridge + naive coverage on the real corpus, audits + honest breakdown' },
  ],
}

const ENV = 'source /Users/cdjk/github/llm/transducer/env.sh'
const BASE = '/Users/cdjk/github/llm'
const BANTAWA = '/Users/cdjk/github/llm/transducer/build/bantawa-prod'

const LANGS = [
  {
    name: 'Dhimal', iso: 'dhi', arch: 'single-argument (S/A) nominative agreement',
    grammarPdf: '/Users/cdjk/github/llm/dhimal-speech-toolkit/data/phonology/King2009_A_Grammar_of_Dhimal.pdf',
    bigDict: 'Also check ' + BASE + '/nllb-better/data/books_zlib/Dhimal__A_Grammar_of_Dhimal.pdf and the dhimal-speech-toolkit/dhimal-toolkit webonary dictionary (~7,103 POS-tagged stems already extracted) for additional stems.',
    corpus: 'Dhimal New Testament, ~175,931 Devanagari tokens — find under ' + BASE + '/dhimal-speech-toolkit and ' + BASE + '/dhimal-toolkit (data/corpus or similar).',
    nominalNote: 'Dhimal nominal morphology (case/number) is in King Ch.3; verb is single-argument S/A agreement (King Ch.4).'
  },
  {
    name: 'Sunwar', iso: 'suz', arch: 'subject-conjugation (not biactantial)',
    grammarPdf: '/Users/cdjk/github/llm/nllb-better/data/books_libgen/Sunuwar__A_Grammar_of_Sunwar_Languages_of_the_Greater_Himalayan_.pdf',
    bigDict: 'Check ' + BASE + '/rai-speech-toolkit/dialects/western/sunwar for any dictionary/wordlist (~5,259 stems known); extract Borchers glossary/appendix for more.',
    corpus: 'Sunwar corpus ~768,100 Devanagari tokens under ' + BASE + '/rai-speech-toolkit/dialects/western/sunwar.',
    nominalNote: 'Sunwar nominal case/number from Borchers; verb agrees with SUBJECT only (+ aspect/tense/negation/reflexive/reciprocal).'
  }
]

const SCALE_SCHEMA = { type: 'object', properties: {
  dictSource: { type: 'string' }, stemsBefore: { type: 'number' }, stemsAfter: { type: 'number' },
  compiled: { type: 'boolean' }, paradigmHeld: { type: 'string' }, auditsHeld: { type: 'string' }, notes: { type: 'string' } },
  required: ['stemsAfter', 'compiled', 'paradigmHeld'] }
const MORPH_SCHEMA = { type: 'object', properties: {
  nominalAdded: { type: 'string' }, verbalAdded: { type: 'string' }, tokenizationFixed: { type: 'string' },
  compiled: { type: 'boolean' }, paradigmHeld: { type: 'string' }, auditsHeld: { type: 'string' }, overgenRisk: { type: 'string' }, notes: { type: 'string' } },
  required: ['nominalAdded', 'compiled', 'paradigmHeld', 'auditsHeld'] }
const MEASURE_SCHEMA = { type: 'object', properties: {
  translitBuilt: { type: 'string' }, corpusTokens: { type: 'number' },
  strictCoveragePct: { type: 'number' }, strictPlusRelaxedPct: { type: 'number' }, wordOnlyPct: { type: 'number' }, guesserPct: { type: 'number' },
  ambiguityPerToken: { type: 'number' }, overgenClean: { type: 'string' }, topUnknowns: { type: 'string' },
  comparedToBantawaAndLimbu: { type: 'string' }, honestSummary: { type: 'string' } },
  required: ['strictCoveragePct', 'strictPlusRelaxedPct', 'wordOnlyPct', 'honestSummary'] }

const out = await pipeline(
  LANGS,
  (L) => agent(
    `LEXICAL SCALE-UP for the ${L.name} (${L.iso}) transducer, replicating the proven Bantawa recipe (which lifted coverage by expanding the lexicon then morphology). SETUP: \`${ENV}\`. The audited productive build is at ${BASE}/transducer/build/${L.iso}-prod (apertium-${L.iso}.${L.iso}.lexd/.twol + its build scripts); specs at ${BASE}/transducer/build/${L.iso}/. Architecture: ${L.arch}.
Find and integrate the BIGGEST available ${L.name} lexicon: ${L.bigDict} Extract from the grammar PDF ${L.grammarPdf} glossary/appendix too. Normalize entries to the analyzer's transcription; verbs get a conjugation/stem class where derivable (else uninflected+flagged); nouns/adj/adv as roots. Keep new material in a SEPARATE lexd lexicon (the Bantawa overgeneration-control rule). Build the ANALYZER (hfst-invert the generator -> apertium-${L.iso}.${L.iso}.morf.hfst). RE-AUDIT: held-out paradigm accuracy must hold; garbage/illicit still rejected (reconstruct the audit if not on disk, mirroring ${BANTAWA}/bap_audit.py). Report stems before/after and audit status. Return the structured report.`,
    { label: `scale:${L.name}`, phase: 'ScaleLex', schema: SCALE_SCHEMA }
  ),
  (prev, L) => agent(
    `MORPHOLOGICAL COMPLETENESS for ${L.name} (${L.iso}) — the decisive coverage lever (Bantawa: nominal inflection let every noun appear inflected). SETUP: \`${ENV}\`. Build at ${BASE}/transducer/build/${L.iso}-prod. Architecture: ${L.arch}. ${L.nominalNote}
ADD (read the grammar ${L.grammarPdf} + specs in ${BASE}/transducer/build/${L.iso}/ for exact morphology; cite sections): (1) NOMINAL INFLECTION as continuation classes on noun/pronoun roots (case, number, possessive if the language has it) so every noun stem appears inflected not just bare — the biggest lever; (2) the language's high-frequency NON-FINITE / ASPECT / converb / copula / nominalizer forms still missing; (3) tokenization hygiene (enumerator bullets, danda, digits, stray marks classified as non-words, excluded from word-only denominator — report all-tokens too). Keep STEM-INDEPENDENT, in SEPARATE lexicons; do NOT modify the verb agreement grid. Rebuild + RE-AUDIT (paradigm held, garbage/illicit rejected); constrain nominal case-stacking overgeneration. Study ${BANTAWA}/bap_build.py for the proven nominal-inflection technique. Report what you added + audit status + overgeneration risk. Return the structured report.`,
    { label: `morph:${L.name}`, phase: 'Morphology', schema: MORPH_SCHEMA }
  ),
  (prev, L) => agent(
    `Build the Devanagari->IPA bridge and MEASURE ${L.name} (${L.iso}) coverage on its real corpus. SETUP: \`${ENV}\`. Build at ${BASE}/transducer/build/${L.iso}-prod. Architecture: ${L.arch}.
Corpus: ${L.corpus} Build a deterministic Devanagari->analyzer-IPA transliterator (derive the orthography map from the grammar ${L.grammarPdf} + corpus bytes; handle inherent-a/schwa, glottal, any language-specific vowel like a high-central vowel; akshara-based with word-final schwa deletion as in the Bantawa translit ${BANTAWA}/translit/deva2ipa.py). Validate it on dict forms.
MEASURE naive coverage (tokenize, transliterate, run the analyzer; use hfst-proc -w on the optimized-lookup analyzer). Implement a strict-then-relaxed pass (orthographic restoration tagged separately) and a SEPARATE guesser, exactly as Bantawa. Report the HONEST breakdown (SEPARATE columns, never folded): STRICT, STRICT+relaxed, word-only-cleaned, all-tokens, guesser(separate); ambiguity; top-20 remaining unknowns. CONFIRM the analyzer is still clean (re-run garbage/illicit). Compare to Bantawa (52-54% strict+relaxed) and the Limbu paper (60.6%). Return the structured summary with an honest assessment of where ${L.name} lands and the dominant remaining gap.`,
    { label: `measure:${L.name}`, phase: 'Measure', schema: MEASURE_SCHEMA }
  )
)

return { dhimal: out[0], sunwar: out[1] }