export const meta = {
  name: 'khaling-thulung-pipelines',
  description: 'Parallel full pipelines for Khaling (klr) and Thulung (tdh): both Kiranti biactantial, reuse the Yakkha/Bantawa machine. Extract grammar PDF -> productive stem-independent build (held-out) -> adversarial audit.',
  phases: [
    { title: 'Extract', detail: 'distill biactantial verb spec from each grammar/verb-dict PDF' },
    { title: 'Build', detail: 'productive stem-independent lexd+twol, held-out validated' },
    { title: 'Audit', detail: 'anti-memorization + novel-stem generalization' },
  ],
}

const ENV = 'source /Users/cdjk/github/llm/transducer/env.sh'
const YAK = '/Users/cdjk/github/llm/transducer/build/yakkha-prod'
const BASE = '/Users/cdjk/github/llm'

const HARDREQ = `HARD REQUIREMENTS (the audit enforces these; a prior build that stored gold forms verbatim was caught and REJECTED):
1. STEM-INDEPENDENT biactantial agreement: ONE shared multi-column agreement LEXICON (apertium-lif/Yakkha Agr(N) technique: prefix column + tag/suffix column linked per row) of morpheme pieces (archiphonemes) only — NO stems, NO full words — built from the abstract agent x patient grid, taking no verb argument.
2. STEMS SEPARATE: 'lemma<v><class>:stem' lexicon; adding a verb = one line; it then inflects across the whole paradigm.
3. MORPHOPHONOLOGY in twol on archiphonemes (stem allomorphy, sandhi); non-local copy via lexd flag/consistency tags. NOT baked per-stem.
4. COVER ALL documented paradigms (agent x patient x TAM x polarity, intransitive + transitive); no silent dropping.
5. VALIDATE HELD-OUT: build the agreement machine from the ABSTRACT grid; concrete grammar gold forms are the TEST set (generated from grid+stem-class, never handed to the lexd). Report the TRUE held-out % over ALL documented cells. Honest 60-90% with named residue is success — do NOT chase 100% by memorising.
Build cmds: lexd -U F.lexd F.att; hfst-txt2fst F.att -o F.lexd.hfst; hfst-twolc F.twol -o F.twol.hfst; hfst-compose-intersect -1 F.lexd.hfst -2 F.twol.hfst -o F.gen.hfst; gen: echo 'LEMMA<tags>' | hfst-lookup -q F.gen.hfst. Study the PROVEN templates ${YAK}/ (ybh_grid.py, ybh_build.py, ybh_test.py) and ${BASE}/transducer/build/bantawa-prod/ if present.`

const LANGS = [
  {
    name: 'Khaling', iso: 'klr',
    pdf: '/Users/cdjk/github/llm/nllb-better/data/books_libgen/Khaling__KhalingNepaliEnglish_verb_dictionary.pdf',
    verbRefs: "The Khaling-Nepali-English VERB dictionary (Jacques, Lahaussois, Rai et al.; born-digital, the romanized IPA layer extracts cleanly via pdftotext) — it gives per-verb FULL paradigms and principal parts (the gold + stem-class source). Also search " + BASE + "/rai-speech-toolkit for the Khaling RULEBOOK/grammar dir and Pangloss corpus. Jacques et al.'s reconstructed-root model: each verb has multiple stems via ordered stem-mutation (TWO TONES + vowel length + final-consonant mutation).",
    architecture: 'BIACTANTIAL agent x patient (Kiranti) — reuse the Yakkha/Bantawa multi-column Agr machine. RISK (sweep-flagged): the stem alternation is extreme (2 tones, length, final-C mutation), so the twol morphophonology is heavier than Yakkha and gates held-out accuracy. Encode stem classes carefully; lexicalize only what cannot be cleanly ruled, but keep the AGREEMENT stem-independent.',
    stemSrc: 'the verb dictionary above + ~4,513 stems under ' + BASE + '/rai-speech-toolkit (search khaling).',
    transcription: 'Build in the verb-dictionary romanized IPA and validate char-level vs its per-verb paradigms. Corpus is small (~8k tok); coverage is secondary.'
  },
  {
    name: 'Thulung', iso: 'tdh',
    pdf: '/Users/cdjk/github/llm/rai-speech-toolkit/data/raw/grammars/thulung_lahaussois.pdf',
    verbRefs: "Lahaussois 'Aspects of the grammar of Thulung Rai' (PhD; also at " + BASE + "/nllb-better/data/books_oa/Thulung__Aspects_of_the_grammar_of_Thulung_Rai__Lahaussois.pdf, ~400pp, pdftotext-clean). Read the VERB MORPHOLOGY chapter: the biactantial agent x patient agreement paradigm + slot template, stem alternations, negation, TAM. Plus " + BASE + "/rai-speech-toolkit/dialects/western/thulung/{grammar,dict,parallel,mono} and the Pangloss corpus. Use Read pages= for paradigm tables.",
    architecture: 'BIACTANTIAL agent x patient (Kiranti) — reuse the Yakkha/Bantawa multi-column Agr machine directly.',
    stemSrc: BASE + '/rai-speech-toolkit/dialects/western/thulung/dict (+ Pangloss).',
    transcription: 'Build in Lahaussois/Pangloss romanization; validate char-level vs Lahaussois paradigm forms.'
  }
]

const EXTRACT_SCHEMA = { type: 'object', properties: {
  slotTemplate: { type: 'string' }, agreementCellsExtracted: { type: 'number' }, stemClasses: { type: 'string' },
  sampleGoldForms: { type: 'array', items: { type: 'string' } }, nominalSummary: { type: 'string' },
  transcription: { type: 'string' }, filesWritten: { type: 'array', items: { type: 'string' } }, readinessForBuild: { type: 'string' }, gaps: { type: 'string' } },
  required: ['slotTemplate', 'agreementCellsExtracted', 'filesWritten', 'readinessForBuild'] }
const BUILD_SCHEMA = { type: 'object', properties: {
  compiled: { type: 'boolean' }, agreementStemIndependent: { type: 'boolean' },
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
  (L) => agent(
    `Distill a machine-usable BIACTANTIAL verb-morphology spec for ${L.name} (ISO ${L.iso}), a Kiranti language with agent+patient agreement (same architecture as Yakkha, which we built at 91% held-out).
VERB SYSTEM: ${L.architecture}
READ: ${L.verbRefs}
Use pdftotext to locate sections and Read pages= for paradigm tables. Extract: the verb SLOT TEMPLATE position-by-position; the agent x patient AGREEMENT GRID (every documented cell) in the grammar's transcription with morpheme segmentation; negation; the stem-alternation / conjugation classes; the concrete gold forms (held-out TEST targets); a short nominal summary. Stem lexicon: ${L.stemSrc}
Write into ${BASE}/transducer/build/${L.iso}/ : ${L.iso}_verb_paradigm.md, ${L.iso}_stems.tsv, ${L.iso}_nominal.md (mkdir -p). Do NOT fabricate; cite grammar sections; flag low-confidence cells. Return the structured summary.`,
    { label: `extract:${L.name}`, phase: 'Extract', schema: EXTRACT_SCHEMA }
  ),
  (prev, L) => agent(
    `Build a PRODUCTIVE (generalizing, not memorized) biactantial morphological transducer for the ${L.name} (${L.iso}) verb. SETUP: \`${ENV}\`. Work in ${BASE}/transducer/build/${L.iso}-prod (mkdir -p). Files apertium-${L.iso}.${L.iso}.lexd/.twol.
ARCHITECTURE: ${L.architecture}
INPUTS: specs in ${BASE}/transducer/build/${L.iso}/. Transcription: ${L.transcription}
${HARDREQ}
Write ${L.iso}_grid.py (abstract grid -> compositional lexd; never reads concrete gold into lexd), ${L.iso}_build.py, ${L.iso}_test.py (parses ALL gold forms), ${L.iso}_crossverb.py (swap a stem). Iterate to maximize HELD-OUT accuracy; report the TRUE number with named residue. Return the structured report.`,
    { label: `build:${L.name}`, phase: 'Build', schema: BUILD_SCHEMA }
  ),
  (prev, L) => agent(
    `ADVERSARIALLY AUDIT the ${L.name} (${L.iso}) biactantial verb transducer for memorization and measure true generalization. SETUP: \`${ENV}\`. Files at ${BASE}/transducer/build/${L.iso}-prod/apertium-${L.iso}.${L.iso}.lexd/.twol. Builder claims: compiled=${prev && prev.compiled}, stem-independent=${prev && prev.agreementStemIndependent}, held-out=${prev && prev.heldOutAccuracyPct}%.
DO: (1) STRUCTURAL AUDIT — any stem/full word inside the agreement lexicon vs bare morpheme pieces? stem lexicon separate? compositional or lookup-table? (2) NOVEL-STEM INJECTION — add 2-3 brand-new stems (known class) the builder never tuned; do they inflect across the paradigm (lookup table returns +?)? (3) CLEAN REBUILD + compile cleanliness. (4) INDEPENDENT HELD-OUT GRADE — read ${BASE}/transducer/build/${L.iso}/${L.iso}_verb_paradigm.md, pick >=25 cells across all paradigms incl negatives, generate, compare char-for-char. Report TRUE generalization %, builder honesty, real-transducer-or-not. Return the verdict.`,
    { label: `audit:${L.name}`, phase: 'Audit', schema: AUDIT_SCHEMA }
  )
)
return { khaling: out[0], thulung: out[1] }