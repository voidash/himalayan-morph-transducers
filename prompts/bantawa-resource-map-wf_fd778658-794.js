export const meta = {
  name: 'bantawa-resource-map',
  description: 'Map Bantawa (bap) resources: grammar depth + locate Doornenbal 2009 PDF, VERIFY the inflected/Bible corpus claim, stem lexicon, gold paradigm — to drive extraction+build',
  phases: [{ title: 'Map', detail: 'parallel: grammar+PDF, corpus verification, lexicon, gold paradigm' }],
}

const BASE = '/Users/cdjk/github/llm'
const BAN = '/Users/cdjk/github/llm/rai-speech-toolkit/dialects/central/bantawa'
const BOOKS = '/Users/cdjk/github/llm/nllb-better/data/books_oa'

const GRAMMAR_SCHEMA = {
  type: 'object',
  properties: {
    distilledSources: { type: 'array', items: { type: 'object', properties: { path: { type: 'string' }, depth: { type: 'string' } } } },
    grammarPdfLocation: { type: 'string' },
    grammarPdfExtractable: { type: 'boolean' },
    verbAgreement: { type: 'string' },
    nominalMorphology: { type: 'string' },
    morphophonology: { type: 'string' },
    distilledReadiness: { type: 'string' },
    comparedToYakkha: { type: 'string' },
    gapsBlockingTransducer: { type: 'array', items: { type: 'string' } }
  },
  required: ['grammarPdfLocation', 'verbAgreement', 'distilledReadiness', 'comparedToYakkha']
}
const CORPUS_SCHEMA = {
  type: 'object',
  properties: {
    hasRealInflectedCorpus: { type: 'boolean' },
    items: { type: 'array', items: { type: 'object', properties: {
      path: { type: 'string' }, script: { type: 'string' }, approxTokens: { type: 'number' },
      genre: { type: 'string' }, isRunningText: { type: 'boolean' }, suitableForCoverageEval: { type: 'boolean' }, notes: { type: 'string' } } } },
    recommendedEvalCorpus: { type: 'string' },
    coverageNumberPossible: { type: 'boolean' },
    scriptNormalizationNeeded: { type: 'string' }
  },
  required: ['hasRealInflectedCorpus', 'items', 'coverageNumberPossible']
}
const LEXICON_SCHEMA = {
  type: 'object',
  properties: {
    sources: { type: 'array', items: { type: 'object', properties: {
      path: { type: 'string' }, entryCount: { type: 'number' }, hasPOS: { type: 'boolean' }, hasStemAlternation: { type: 'boolean' }, script: { type: 'string' }, notes: { type: 'string' } } } },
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
    inDoornenbalPdf: { type: 'string' },
    usableForCharLevelValidation: { type: 'boolean' },
    fallbackValidationPlan: { type: 'string' }
  },
  required: ['goldParadigmExists', 'usableForCharLevelValidation', 'fallbackValidationPlan']
}

phase('Map')
const [grammar, corpus, lexicon, gold] = await parallel([
  () => agent(
    `Map the morphology of BANTAWA (ISO bap), a Kiranti (Tibeto-Burman) language of eastern Nepal — same biactantial (agent+patient) verb architecture as Limbu and Yakkha (we already built a productive Yakkha transducer at 91% held-out reusing this architecture).
READ everything Bantawa on disk: start at ${BAN} (RULEBOOK.md and any grammar/morphology docs), search ${BASE}/rai-speech-toolkit broadly for Bantawa grammar material.
CRITICAL — LOCATE THE REFERENCE GRAMMAR PDF: Doornenbal 2009 'A Grammar of Bantawa' (open access). Check ${BOOKS}/ (where Schackow's Yakkha grammar was found) and anywhere under ${BASE}. Report its exact path if on disk, and whether pdftotext extracts clean text from it (test a sample page from the verb-morphology chapter).
Assess: the verb agreement system + slot template, nominal morphology, morphophonology. Judge GRAMMAR DEPTH of the DISTILLED on-disk material honestly (is it a thin rulebook like Yakkha's, or deeper?), and state what must be extracted from the Doornenbal PDF. Compare readiness explicitly to Yakkha (whose distilled rulebook was ~15-25% and needed the Schackow PDF extracted). Return ONLY the structured object.`,
    { label: 'bantawa-grammar', phase: 'Map', schema: GRAMMAR_SCHEMA }
  ),
  () => agent(
    `VERIFY whether BANTAWA (bap) has a REAL INFLECTED-TEXT corpus usable for naive morphological-transducer coverage (running sentences, NOT just dictionary headwords/glosses). This is the key question — the audit CLAIMED Bantawa has 'Bible parallel pairs', but for Yakkha the analogous claim turned out to be only dictionary glosses with NO running text. Verify with actual bytes.
Search ${BAN} and ${BASE}/rai-speech-toolkit for Bantawa text. For each resource: path, SCRIPT (inspect actual bytes — Devanagari?), approx token count, genre, and CRUCIALLY whether it is real running/inflected text (isRunningText) vs. a dict-gloss/headword list. Determine: does a Bantawa Bible or other inflected corpus actually exist on disk? Set hasRealInflectedCorpus and coverageNumberPossible accordingly, and name the best eval corpus. Be skeptical and precise. Return ONLY the structured object.`,
    { label: 'bantawa-corpus', phase: 'Map', schema: CORPUS_SCHEMA, agentType: 'Explore' }
  ),
  () => agent(
    `Inventory BANTAWA (bap) lexical resources usable as the STEM LEXICON for a transducer. Search ${BAN} and ${BASE}/rai-speech-toolkit for any Bantawa dictionary, wordlist, induced lexicon, or G2P lexicon (the audit mentioned an induced lexicon ~3,080 entries). For each source: path, entry count, whether it carries POS, whether it carries verb stem-alternation info, script. Estimate usable POS-tagged stems, name the best stem source, list gaps. Return ONLY the structured object.`,
    { label: 'bantawa-lexicon', phase: 'Map', schema: LEXICON_SCHEMA }
  ),
  () => agent(
    `Determine whether a GOLD VERB PARADIGM for Bantawa exists to validate a transducer char-for-char (as Schackow's tables did for Yakkha). Search ${BAN} and ${BASE}/rai-speech-toolkit for conjugation tables/paradigm grids. Also note whether the Doornenbal 2009 grammar PDF (if on disk under ${BOOKS}) contains the person-marking/agreement paradigm tables and roughly which pages. Report: does a usable gold paradigm exist (on disk distilled, or extractable from the PDF), in what transcription/script, completeness, and a concrete fallback validation plan if not. Return ONLY the structured object.`,
    { label: 'bantawa-goldparadigm', phase: 'Map', schema: GOLD_SCHEMA, agentType: 'Explore' }
  ),
])
return { grammar, corpus, lexicon, gold }