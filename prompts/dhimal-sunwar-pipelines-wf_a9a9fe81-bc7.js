export const meta = {
  name: 'dhimal-sunwar-pipelines',
  description: 'Parallel full pipelines for Dhimal (single-arg agreement) and Sunwar (subject-conjugation): extract grammar PDF -> productive stem-independent build (held-out) -> adversarial audit. Non-biactantial new architectures.',
  phases: [
    { title: 'Extract', detail: 'distill verb spec from each grammar PDF' },
    { title: 'Build', detail: 'productive stem-independent lexd+twol, held-out validated' },
    { title: 'Audit', detail: 'anti-memorization + novel-stem generalization' },
  ],
}

const ENV = 'source /Users/cdjk/github/llm/transducer/env.sh'
const YAK = '/Users/cdjk/github/llm/transducer/build/yakkha-prod'
const BASE = '/Users/cdjk/github/llm'

const HARDREQ = `HARD REQUIREMENTS (the audit enforces these; a prior build that stored gold forms verbatim was caught and REJECTED):
1. STEM-INDEPENDENT agreement: ONE shared agreement/TAM lexicon of morpheme pieces (archiphonemes) only — NO stems, NO full inflected words — built from the abstract paradigm, taking no verb argument. (This language's agreement is SINGLE-dimension, simpler than Yakkha's agent x patient; encode that dimension compositionally.)
2. STEMS SEPARATE: 'lemma<pos><class>:stem' lexicon; adding a verb = one line; it then inflects across the whole paradigm.
3. MORPHOPHONOLOGY in twol on archiphonemes (stem allomorphy, vowel/consonant sandhi), NOT baked per-stem.
4. COVER ALL documented paradigms (every TAM x person/number, negation, plus the documented sub-systems), affirmative + negative; no silent dropping.
5. VALIDATE HELD-OUT: build the agreement machine from the ABSTRACT paradigm; the concrete grammar gold forms are the TEST set (generated from grid+stem-class, never handed to the lexd). Report the TRUE held-out % over ALL documented cells. Honest 60-90% with named residue is success — do NOT chase 100% by memorising.
Build cmds: lexd -U F.lexd F.att; hfst-txt2fst F.att -o F.lexd.hfst; hfst-twolc F.twol -o F.twol.hfst; hfst-compose-intersect -1 F.lexd.hfst -2 F.twol.hfst -o F.gen.hfst; generate: echo 'LEMMA<tags>' | hfst-lookup -q F.gen.hfst. Study ${YAK}/ (ybh_grid.py, ybh_build.py, ybh_test.py) for the proven productive METHOD (adapt the architecture to this language).`

const LANGS = [
  {
    name: 'Dhimal', iso: 'dhi',
    pdf: '/Users/cdjk/github/llm/dhimal-speech-toolkit/data/phonology/King2009_A_Grammar_of_Dhimal.pdf',
    verbRefs: 'King 2009 Ch.4 (printed pp.101-220). KEY: Diagram 7 (~p.119) = the simple agreement paradigm: 8 person/number values (1s 1d 1p 2s 2d 2p 3 3c) x 5 TAM (perfective, past, imperfective, future, inceptive). NOTE affix ORDERING flips by number (plural indices PRECEDE the TAM suffix; non-plural FOLLOW). Plus: negation §4.4 (prefixal); valency middle/passive/causative §4.9; deictic motion §4.8; affinal-kin register (~p.131); the TWO imperious transitive portmanteaus only (1s>2 -nV, 3s>2 -nau; patient number NOT encoded). Nominal case in Ch.3. Use Read pages= for the paradigm diagrams/tables.',
    architecture: 'SINGLE-ARGUMENT (S/A) nominative agreement — NOT biactantial. The verb indexes exactly ONE core argument (intransitive subject OR transitive agent). One person/number dimension x TAM, with number-conditioned affix order. Do NOT build an agent x patient grid.',
    stemSrc: 'Find the Dhimal/Webonary dictionary under ' + BASE + '/dhimal-speech-toolkit and ' + BASE + '/dhimal-toolkit (~7,100 POS-tagged stems; verbs are -li infinitive citation forms -> strip to stems; ~4,900 nouns).',
    transcription: 'Build in King romanization/IPA and validate char-level vs King gold forms. (The Devanagari NT corpus = 175,931 tokens; a Devanagari transliteration layer for naive-coverage is a SECONDARY follow-on, not required for this build.)'
  },
  {
    name: 'Sunwar', iso: 'suz',
    pdf: '/Users/cdjk/github/llm/nllb-better/data/books_libgen/Sunuwar__A_Grammar_of_Sunwar_Languages_of_the_Greater_Himalayan_.pdf',
    verbRefs: "Borchers 'A Grammar of Sunwar' (Brill, Languages of the Greater Himalayan Region). KEY: Table 50 = the verb SLOT TEMPLATE (negation + stem + reciprocal/REC + aspect + reflexive + tense + subject person/number ...) and the following paradigm Tables (~50-5x) giving the filled subject-conjugation forms. Also aspect/tense system and negation. Use Read pages= to find Table 50 and the paradigm tables (locate via the table of contents / pdftotext grep for 'Table 50').",
    architecture: 'SUBJECT-conjugation — NOT biactantial. Sunwar lost most object indexation (Nepali contact); the verb agrees with the SUBJECT (person/number) only, plus aspect/tense/negation/reflexive/reciprocal slots. Author the agreement machine fresh from Borchers Table 50.',
    stemSrc: 'Find the Sunwar lexicon (~5,259 stems) under ' + BASE + '/rai-speech-toolkit/dialects/western/sunwar.',
    transcription: 'Borchers paradigms are romanized/IPA; build in that romanization and validate char-level vs Borchers gold. (The 768K-token corpus + lexicon are Devanagari; a Devanagari transliteration bridge for naive-coverage is a SECONDARY follow-on flagged by the sweep, not required for this build.)'
  }
]

const EXTRACT_SCHEMA = { type: 'object', properties: {
  slotTemplate: { type: 'string' }, paradigmCellsExtracted: { type: 'number' }, stemClasses: { type: 'string' },
  sampleGoldForms: { type: 'array', items: { type: 'string' } }, nominalSummary: { type: 'string' },
  transcription: { type: 'string' }, filesWritten: { type: 'array', items: { type: 'string' } }, readinessForBuild: { type: 'string' }, gaps: { type: 'string' } },
  required: ['slotTemplate', 'paradigmCellsExtracted', 'filesWritten', 'readinessForBuild'] }
const BUILD_SCHEMA = { type: 'object', properties: {
  compiled: { type: 'boolean' }, agreementStemIndependent: { type: 'boolean' }, architectureUsed: { type: 'string' },
  heldOutCellsTested: { type: 'number' }, heldOutCellsMatched: { type: 'number' }, heldOutAccuracyPct: { type: 'number' },
  crossVerbTest: { type: 'string' }, twolRulesImplemented: { type: 'string' }, openClassStemsIncluded: { type: 'number' },
  files: { type: 'array', items: { type: 'string' } }, honestAssessment: { type: 'string' } },
  required: ['compiled', 'agreementStemIndependent', 'heldOutAccuracyPct', 'honestAssessment'] }
const AUDIT_SCHEMA = { type: 'object', properties: {
  compiledFromClean: { type: 'boolean' }, lexdIsCompositional: { type: 'boolean' }, memorizationEvidence: { type: 'string' },
  observedGeneralizationPct: { type: 'number' }, crossVerbGeneralizes: { type: 'boolean' }, builderHonest: { type: 'boolean' }, verdict: { type: 'string' } },
  required: ['compiledFromClean', 'lexdIsCompositional', 'observedGeneralizationPct', 'builderHonest', 'verdict'] }

const out = await pipeline(
  LANGS,
  // Stage 1: extract
  (L) => agent(
    `Distill a machine-usable VERB-morphology spec for ${L.name} (ISO ${L.iso}) from its reference grammar PDF at ${L.pdf}.
VERB SYSTEM: ${L.architecture}
WHAT TO READ: ${L.verbRefs}
Use pdftotext to locate sections and Read with pages= for the paradigm tables (they linearize badly in pdftotext). Extract: the verb SLOT TEMPLATE position-by-position with every morpheme; the full paradigm grid (every person/number x TAM x polarity cell the tables give), in the grammar's transcription, with morpheme segmentation; negation; the stem-allomorphy / conjugation classes; the concrete gold forms (held-out TEST targets); and a short nominal summary (case, number, pronouns). Also locate the stem lexicon: ${L.stemSrc}
Write into ${BASE}/transducer/build/${L.iso}/ : ${L.iso}_verb_paradigm.md, ${L.iso}_stems.tsv, ${L.iso}_nominal.md (mkdir -p). Do NOT fabricate; cite grammar sections; flag low-confidence cells. Return the structured summary.`,
    { label: `extract:${L.name}`, phase: 'Extract', schema: EXTRACT_SCHEMA }
  ),
  // Stage 2: build
  (prev, L) => agent(
    `Build a PRODUCTIVE (generalizing, not memorized) morphological transducer for the ${L.name} (${L.iso}) verb. SETUP: \`${ENV}\`. Work in ${BASE}/transducer/build/${L.iso}-prod (mkdir -p). Files apertium-${L.iso}.${L.iso}.lexd/.twol.
ARCHITECTURE: ${L.architecture}
INPUTS: the specs in ${BASE}/transducer/build/${L.iso}/ (verb paradigm + slot template + gold forms; stems w/ classes; nominal). Transcription: ${L.transcription}
${HARDREQ}
Write ${L.iso}_grid.py (abstract paradigm -> compositional lexd; never reads concrete gold into lexd), ${L.iso}_build.py, ${L.iso}_test.py (parses ALL gold forms, checks generation), ${L.iso}_crossverb.py (swap a stem, confirm it inflects). Iterate to maximize HELD-OUT accuracy; report the TRUE number with named residue. Return the structured report.`,
    { label: `build:${L.name}`, phase: 'Build', schema: BUILD_SCHEMA }
  ),
  // Stage 3: audit
  (prev, L) => agent(
    `ADVERSARIALLY AUDIT the ${L.name} (${L.iso}) verb transducer for memorization and measure true generalization. SETUP: \`${ENV}\`. Files at ${BASE}/transducer/build/${L.iso}-prod/apertium-${L.iso}.${L.iso}.lexd/.twol. Builder claims: compiled=${prev && prev.compiled}, stem-independent=${prev && prev.agreementStemIndependent}, held-out=${prev && prev.heldOutAccuracyPct}%.
DO: (1) STRUCTURAL AUDIT — does any agreement/TAM lexicon contain a stem or full inflected word vs bare morpheme pieces? Is the stem lexicon separate? Compositional or lookup-table? (2) NOVEL-STEM INJECTION — add 2-3 brand-new stems the builder never tuned; do they inflect across the paradigm (a lookup table returns +?)? (3) CLEAN REBUILD (rm *.att *.hfst, rebuild) + compile cleanliness. (4) INDEPENDENT HELD-OUT GRADE — read ${BASE}/transducer/build/${L.iso}/${L.iso}_verb_paradigm.md yourself, pick >=25 cells across all paradigms incl negatives, generate, compare char-for-char. Report TRUE generalization %, builder honesty, and whether it is a real transducer. Return the verdict.`,
    { label: `audit:${L.name}`, phase: 'Audit', schema: AUDIT_SCHEMA }
  )
)

return { dhimal: out[0], sunwar: out[1] }