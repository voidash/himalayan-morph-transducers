export const meta = {
  name: 'limbu-transducer-resource-map',
  description: 'Map Limbu resources (grammar, corpus, lexicon) + extract apertium-lif template + Phase-0 audit of all candidate languages',
  phases: [{ title: 'Map', detail: 'parallel deep-read: grammar spec, corpus, lexicon, reference template, multi-language viability audit' }],
}

const BASE = '/Users/cdjk/github/llm'
const SCRATCH = '/private/tmp/claude-501/-Users-cdjk-github-llm-transducer/73f44dbd-de23-46c8-b90b-1a83f8d6deca/scratchpad'

const GRAMMAR_SCHEMA = {
  type: 'object',
  properties: {
    scriptSystems: { type: 'array', items: { type: 'string' } },
    orthographyNotes: { type: 'string' },
    phonology: { type: 'object', properties: {
      phonemeInventory: { type: 'string' },
      morphophonologicalAlternations: { type: 'array', items: { type: 'object', properties: {
        name: { type: 'string' }, context: { type: 'string' }, example: { type: 'string' } } } } } },
    nominalMorphology: { type: 'object', properties: {
      cases: { type: 'array', items: { type: 'object', properties: {
        name: { type: 'string' }, markers: { type: 'string' }, allomorphs: { type: 'string' }, conditioning: { type: 'string' } } } },
      number: { type: 'string' }, otherAffixes: { type: 'string' } } },
    verbMorphology: { type: 'object', properties: {
      prefixSlots: { type: 'array', items: { type: 'object', properties: {
        slot: { type: 'string' }, function: { type: 'string' }, fillers: { type: 'string' } } } },
      suffixSlots: { type: 'array', items: { type: 'object', properties: {
        slot: { type: 'string' }, function: { type: 'string' }, fillers: { type: 'string' } } } },
      agreementSystem: { type: 'string' }, tenseAspectMood: { type: 'string' }, negation: { type: 'string' }, notes: { type: 'string' } } },
    pronouns: { type: 'string' },
    dialectSplits: { type: 'string' },
    gapsBlockingTransducer: { type: 'array', items: { type: 'string' } },
    readinessForLexd: { type: 'string' }
  },
  required: ['verbMorphology', 'nominalMorphology', 'readinessForLexd']
}

const CORPUS_SCHEMA = {
  type: 'object',
  properties: {
    items: { type: 'array', items: { type: 'object', properties: {
      path: { type: 'string' }, script: { type: 'string' }, approxTokens: { type: 'number' },
      genre: { type: 'string' }, format: { type: 'string' }, suitableForCoverageEval: { type: 'boolean' }, notes: { type: 'string' } } } },
    totalApproxTokens: { type: 'number' },
    recommendedEvalCorpus: { type: 'string' },
    recommendedGoldCandidate: { type: 'string' },
    scriptNormalizationNeeded: { type: 'string' }
  },
  required: ['items', 'recommendedEvalCorpus']
}

const LEXICON_SCHEMA = {
  type: 'object',
  properties: {
    sources: { type: 'array', items: { type: 'object', properties: {
      path: { type: 'string' }, format: { type: 'string' }, entryCount: { type: 'number' },
      fields: { type: 'string' }, hasPOS: { type: 'boolean' }, hasMorphology: { type: 'boolean' }, script: { type: 'string' } } } },
    estimatedUsableStems: { type: 'number' },
    bestStemSource: { type: 'string' },
    gaps: { type: 'array', items: { type: 'string' } }
  },
  required: ['sources', 'bestStemSource']
}

const REFERENCE_SCHEMA = {
  type: 'object',
  properties: {
    files: { type: 'array', items: { type: 'object', properties: {
      name: { type: 'string' }, purpose: { type: 'string' }, approxLines: { type: 'number' }, keyConstructs: { type: 'string' } } } },
    lexdStructure: { type: 'string' },
    twolStructure: { type: 'string' },
    rlxStructure: { type: 'string' },
    udxStructure: { type: 'string' },
    evalScripts: { type: 'string' },
    annotatedExample: { type: 'string' },
    reusablePatterns: { type: 'array', items: { type: 'string' } },
    bootstrappingNotes: { type: 'string' }
  },
  required: ['lexdStructure', 'twolStructure', 'annotatedExample', 'bootstrappingNotes']
}

const AUDIT_SCHEMA = {
  type: 'object',
  properties: {
    languages: { type: 'array', items: { type: 'object', properties: {
      name: { type: 'string' }, repos: { type: 'string' }, grammarDepth: { type: 'string' },
      grammarEvidence: { type: 'string' }, lexiconStatus: { type: 'string' }, corpusStatus: { type: 'string' },
      transducerViability: { type: 'number' }, notes: { type: 'string' } } } },
    recommendedTen: { type: 'array', items: { type: 'string' } },
    buildOrder: { type: 'array', items: { type: 'string' } },
    reasoning: { type: 'string' }
  },
  required: ['languages', 'recommendedTen', 'buildOrder']
}

phase('Map')

const [grammar, corpus, lexicon, reference, audit] = await parallel([
  () => agent(
    `You are mapping the morphology of LIMBU (Yakthung) to prepare to hand-write an Apertium finite-state morphological transducer (lexd morphotactics + twol morphophonology). Read these files FULLY:
${BASE}/limbu-speech-toolkit/docs/limbu-grammar/01-phonology-nouns.md
${BASE}/limbu-speech-toolkit/docs/limbu-grammar/02-pronouns-verb-overview.md
${BASE}/limbu-speech-toolkit/docs/limbu-grammar/03-verb-agreement-syntax.md
${BASE}/limbu-speech-toolkit/docs/limbu-grammar/04-crosscheck-dialect.md
${BASE}/limbu-speech-toolkit/docs/limbu-grammar/05-learning-materials.md
${BASE}/limbu-speech-toolkit/docs/limbu-grammar/06-translator-architecture.md
${BASE}/limbu-speech-toolkit/docs/limbu-grammar/07-data-resources.md
Also list and skim any other grammar/morphology docs under ${BASE}/limbu-speech-toolkit/docs/. These are distilled mostly from van Driem (1987) A Grammar of Limbu.
Extract a COMPLETE structured morphological specification good enough to draft lexd/twol directly: every nominal case + marker(s)/allomorphs + phonological conditioning; number marking; the FULL verb agreement template slot-by-slot (every prefix slot pf1..pfN and suffix slot sf1..sfN, the morphemes that fill each, and their person/number/tense/aspect/mood/negation function); the pronoun paradigm; ALL morphophonological alternations (with rule context + example) that twol must handle; orthography/script details (Sirijunga/Limbu script vs Devanagari vs van Driem transcription) and transliteration concerns; dialect splits. Flag any gaps/ambiguities that would block writing the transducer, and judge concretely how ready this is to draft lexd from and what is missing. Be exhaustive and precise — this spec is the actual input to code generation. Return ONLY the structured object.`,
    { label: 'grammar-spec', phase: 'Map', schema: GRAMMAR_SCHEMA }
  ),
  () => agent(
    `Inventory ALL Limbu (Yakthung) text/corpus data on disk usable as an EVALUATION CORPUS for morphological-transducer coverage (naive coverage = fraction of tokens that get any analysis). Search under:
${BASE}/limbu-speech-toolkit/ (especially data/, eval/, corpus/)
${BASE}/ltk/limbu/ (data/, dataset/)
and grep broadly for other Limbu text anywhere under ${BASE}/.
For each text resource report: path, script (Sirijunga/Limbu script vs Devanagari vs romanized — verify by inspecting actual bytes/characters), approximate token count, genre (Bible, interview, news, dictionary examples, ASR transcripts, etc.), file format, and whether it is clean running text suitable for coverage eval. Identify the single best corpus to evaluate against and a small held-out gold-standard candidate, mirroring the CHiPSAL Limbu paper (which used a Bible translation + field interviews). Note any script normalization/transliteration needed. Return ONLY the structured object.`,
    { label: 'corpus-inventory', phase: 'Map', schema: CORPUS_SCHEMA, agentType: 'Explore' }
  ),
  () => agent(
    `Inventory Limbu (Yakthung) lexical resources usable as the STEM LEXICON for a morphological transducer. Inspect:
${BASE}/ltk/limbu/lexicon/  (READ builder.py and scraper.py to learn exactly what they produce and from which sources)
${BASE}/ltk/limbu/data/ and ${BASE}/ltk/limbu/dataset/
any dictionary/wordlist/lexicon data under ${BASE}/limbu-speech-toolkit/
Also check whether an already-built lexicon file exists on disk anywhere for Limbu.
For each source report: path, format, entry count, fields present, whether entries carry POS, whether entries carry any morphological info or are bare surface forms, and script. Estimate how many usable POS-tagged stems we could realistically extract, identify the single best stem source, and list concrete gaps (e.g. no POS, surface-only, Devanagari-not-Sirijunga). Return ONLY the structured object.`,
    { label: 'lexicon-inventory', phase: 'Map', schema: LEXICON_SCHEMA }
  ),
  () => agent(
    `Extract a concrete REUSABLE TEMPLATE from the real apertium-lif transducer so we can bootstrap similar transducers for other languages. First ensure the repo is present: if ${SCRATCH}/ref-apertium-lif does not exist or is empty, run:
git clone --depth 1 https://github.com/apertium/apertium-lif ${SCRATCH}/ref-apertium-lif
Then read IN FULL: apertium-lif.lif.lexd, apertium-lif.lif.twol, apertium-lif.lif.rlx, apertium-lif.lif.udx, apertium-lif.lif.spellrelax, apertium-lif.post-lif.dix, modes.xml, and the dev/ scripts (coverage-hfst.sh, coverage-lt.sh, precisionRecall.py).
Explain precisely: how the .lexd file is organized (its LEXICON and PATTERN blocks, and HOW the biactantial verb agreement morphotactics — prefix/suffix slots — are encoded in lexd); how the .twol morphophonology rules are written (rule syntax, what alternations they implement); how the CG-3 .rlx disambiguator is structured; how the .udx UD-feature mapping works; what the dev/ eval scripts compute and how to run them. Provide ONE small annotated worked example tracing a Limbu surface form through morphological analysis using these files. Then give a reusable skeleton + concrete, actionable notes for LLM-assisted bootstrapping of a NEW language's lexd/twol from a reference grammar. Return ONLY the structured object.`,
    { label: 'reference-template', phase: 'Map', schema: REFERENCE_SCHEMA }
  ),
  () => agent(
    `PHASE-0 VIABILITY AUDIT. For each candidate Himalayan/Nepalese language with resources under ${BASE}/, grade how ready it is to build an Apertium morphological transducer. Inspect these repos at MEDIUM depth (locate and assess; do not deep-read everything):
- Limbu: limbu-speech-toolkit, ltk/limbu
- Gurung: gurung-speech-toolkit, gurung-language-toolkit
- Magar: magar-speech-toolkit, magar-toolkit, ltk/magar
- Rai: rai-speech-toolkit
- Dhimal: dhimal-speech-toolkit, dhimal-toolkit
- Tamang: ltk/tamang
- Newa/Newari: nepa-newa-text-frontend
- Nepali: nepali-tts, nepal-asr, nepali_text_frontend, nepali-mfa, g2p
Also scan ${BASE}/ for any OTHER language-specific repos I may have missed (e.g. lang-toolkit, nllb-better contents) that imply a usable language.
For EACH language grade: grammarDepth — exactly one of [none, wordlist-only, corpus-mined-grammar, full-reference-grammar] — with the file evidence; lexiconStatus [none/wordlist/tagged]; corpusStatus [none/small/large + which script]; and an overall transducerViability 1-5. The BINDING CONSTRAINT is morphological-grammar depth (which affixes exist, their ordering, and morphophonology), NOT data volume — weight grammarDepth most heavily. Recommend the best ~10 languages to target and a build order (most-viable first), with reasoning. Return ONLY the structured object.`,
    { label: 'language-audit', phase: 'Map', schema: AUDIT_SCHEMA, agentType: 'Explore' }
  ),
])

return { grammar, corpus, lexicon, reference, audit }