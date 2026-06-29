export const meta = {
  name: 'yakkha-resource-map',
  description: 'Map Yakkha (ybh) resources on disk: grammar depth, eval corpus, stem lexicon, and any gold verb paradigm — to drive transducer generation',
  phases: [{ title: 'Map', detail: 'parallel deep-read of Yakkha grammar, corpus, lexicon, and gold-paradigm availability' }],
}

const BASE = '/Users/cdjk/github/llm'
const YAK = '/Users/cdjk/github/llm/rai-speech-toolkit/dialects/eastern/yakkha'

const GRAMMAR_SCHEMA = {
  type: 'object',
  properties: {
    sources: { type: 'array', items: { type: 'object', properties: { path: { type: 'string' }, kind: { type: 'string' }, depth: { type: 'string' } } } },
    scriptSystems: { type: 'array', items: { type: 'string' } },
    verbAgreement: { type: 'string' },
    prefixSlots: { type: 'array', items: { type: 'object', properties: { slot: { type: 'string' }, function: { type: 'string' }, fillers: { type: 'string' } } } },
    suffixSlots: { type: 'array', items: { type: 'object', properties: { slot: { type: 'string' }, function: { type: 'string' }, fillers: { type: 'string' } } } },
    nominalMorphology: { type: 'string' },
    pronouns: { type: 'string' },
    morphophonology: { type: 'string' },
    gapsBlockingTransducer: { type: 'array', items: { type: 'string' } },
    readinessForLexd: { type: 'string' },
    comparedToLimbu: { type: 'string' }
  },
  required: ['verbAgreement', 'readinessForLexd', 'comparedToLimbu']
}

const CORPUS_SCHEMA = {
  type: 'object',
  properties: {
    items: { type: 'array', items: { type: 'object', properties: {
      path: { type: 'string' }, script: { type: 'string' }, approxTokens: { type: 'number' },
      genre: { type: 'string' }, format: { type: 'string' }, suitableForCoverageEval: { type: 'boolean' }, notes: { type: 'string' } } } },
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
      hasPOS: { type: 'boolean' }, hasStemAlternation: { type: 'boolean' }, script: { type: 'string' }, notes: { type: 'string' } } } },
    estimatedUsableStems: { type: 'number' },
    bestStemSource: { type: 'string' },
    gaps: { type: 'array', items: { type: 'string' } }
  },
  required: ['sources', 'bestStemSource']
}

const GOLD_SCHEMA = {
  type: 'object',
  properties: {
    goldParadigmExists: { type: 'boolean' },
    location: { type: 'string' },
    transcription: { type: 'string' },
    cellsAvailable: { type: 'string' },
    completeness: { type: 'string' },
    usableForCharLevelValidation: { type: 'boolean' },
    fallbackValidationPlan: { type: 'string' }
  },
  required: ['goldParadigmExists', 'usableForCharLevelValidation', 'fallbackValidationPlan']
}

phase('Map')

const [grammar, corpus, lexicon, gold] = await parallel([
  () => agent(
    `Map the morphology of YAKKHA (ISO ybh), a Kiranti (Tibeto-Burman) language of eastern Nepal, to prepare to hand-generate an Apertium transducer (lexd + twol). Yakkha has the SAME biactantial (polypersonal, agent+patient) verb-agreement architecture as Limbu — we just validated that architecture on Limbu and it transfers structurally.
READ everything Yakkha on disk. Start at ${YAK} (look for RULEBOOK.md and any grammar/morphology docs), and search the whole ${BASE}/rai-speech-toolkit for Yakkha grammar material; also check whether Schackow 2015 'A Grammar of Yakkha' (Language Science Press, CC-BY) content is distilled anywhere in the repo.
Extract, as completely as the on-disk material allows: the verb agreement system and its prefix/suffix SLOT template (every agreement/TAM/negation morpheme and its function), nominal case + number marking, pronoun paradigm (incl. dual/clusivity), and morphophonological alternations.
CRITICAL: judge the GRAMMAR DEPTH honestly. Limbu had ~70-80% ready-to-code distilled van Driem docs WITH a full gold paradigm grid. Is Yakkha's on-disk material that deep, or only a thin rulebook? State exactly what is present vs. what we'd need to pull from Schackow 2015 (not on disk). Flag gaps that block lexd drafting. End with an explicit comparison to the Limbu material's readiness. Return ONLY the structured object.`,
    { label: 'yakkha-grammar', phase: 'Map', schema: GRAMMAR_SCHEMA }
  ),
  () => agent(
    `Inventory ALL Yakkha (ybh) text on disk usable as an EVALUATION CORPUS for morphological-transducer naive coverage. Search ${YAK} and broadly across ${BASE}/rai-speech-toolkit for Yakkha. For each: path, SCRIPT (verify by inspecting actual bytes — Yakkha is typically written in Devanagari; note if romanized), approx token count, genre, format, suitability for coverage eval. Identify the best eval corpus and any small gold candidate. Note script normalization needs. Return ONLY the structured object.`,
    { label: 'yakkha-corpus', phase: 'Map', schema: CORPUS_SCHEMA, agentType: 'Explore' }
  ),
  () => agent(
    `Inventory Yakkha (ybh) lexical resources usable as the STEM LEXICON for a transducer. Search ${YAK} and ${BASE}/rai-speech-toolkit for any Yakkha dictionary, wordlist, induced lexicon, or G2P lexicon. For each source: path, format, entry count, whether it carries POS, whether it carries verb stem-alternation info, and script. Estimate usable POS-tagged stems, name the best stem source, and list gaps (esp. the same risks seen for Limbu: POS only in a romanized source, native-script sources untagged, no stem-class data). Return ONLY the structured object.`,
    { label: 'yakkha-lexicon', phase: 'Map', schema: LEXICON_SCHEMA }
  ),
  () => agent(
    `Determine whether a GOLD VERB PARADIGM for Yakkha exists ON DISK that we could use to validate a generated transducer character-for-character (the way van Driem's §4.2 grid let us validate Limbu at 176/176). Search ${YAK} and ${BASE}/rai-speech-toolkit for any agreement paradigm tables, conjugation charts, or filled person×number×polarity grids for Yakkha verbs. Report: does such a gold paradigm exist, where, in what transcription/script, how many cells / how complete, and whether it is usable for char-level validation. If NO usable gold paradigm exists on disk, propose a concrete FALLBACK validation plan (e.g. corpus naive-coverage + precision/recall against a hand-annotated sample, or extracting attested verb forms from the parallel corpus). Return ONLY the structured object.`,
    { label: 'yakkha-goldparadigm', phase: 'Map', schema: GOLD_SCHEMA, agentType: 'Explore' }
  ),
])

return { grammar, corpus, lexicon, gold }