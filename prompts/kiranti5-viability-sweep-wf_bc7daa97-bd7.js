export const meta = {
  name: 'kiranti5-viability-sweep',
  description: 'Parallel viability map for 5 candidate languages (Dhimal, Magar, Kulung, Khaling, Sunwar): locate grammar PDF, verify real corpus, confirm biactantial-or-not, lexicon, gold paradigm',
  phases: [{ title: 'Sweep', detail: 'one viability-map agent per language' }],
}

const BASE = '/Users/cdjk/github/llm'
const BOOKS = '/Users/cdjk/github/llm/nllb-better/data/books_oa'

const LANGS = [
  { name: 'Dhimal', iso: 'dhi', repos: 'dhimal-speech-toolkit, dhimal-toolkit', grammar: 'King 2009 "A Grammar of Dhimal" (Brill)', note: 'NOT Kiranti — agglutinative case-marking (does NOT reuse the biactantial machine); audit claims a real New Testament corpus (verify!).' },
  { name: 'Magar', iso: 'mgp', repos: 'magar-speech-toolkit, magar-toolkit, ltk/magar', grammar: 'Grunow-Hårsta 2008 "A Descriptive Grammar of Two Magar Dialects"', note: 'Agglutinative (not biactantial); magar-toolkit/data/bibles reportedly exists (verify it is real running text).' },
  { name: 'Kulung', iso: 'kle', repos: 'rai-speech-toolkit (search dialects for kulung)', grammar: 'Tolsma 2006 "A Grammar of Kulung" (Brill)', note: 'Kiranti — biactantial (reuses the Yakkha agreement machine).' },
  { name: 'Khaling', iso: 'klr', repos: 'rai-speech-toolkit (search for khaling)', grammar: 'Jacques, Lahaussois et al. (CNRS, open access; Khaling verb paradigms are famously well-documented)', note: 'Kiranti — biactantial; likely the best-documented of this batch.' },
  { name: 'Sunwar', iso: 'suz', repos: 'rai-speech-toolkit/dialects/western/sunwar', grammar: 'Borchers 2008 "A Grammar of Sunwar" (Brill)', note: 'Kiranti but SIMPLIFIED — lost most object-indexation (subject-only conjugation); audit claims a full OT+NT Bible (verify!).' },
]

const V_SCHEMA = {
  type: 'object',
  properties: {
    language: { type: 'string' },
    iso: { type: 'string' },
    isBiactantial: { type: 'boolean' },
    verbSystemNote: { type: 'string' },
    grammarPdfLocation: { type: 'string' },
    grammarPdfExtractable: { type: 'boolean' },
    distilledDepth: { type: 'string' },
    hasRealInflectedCorpus: { type: 'boolean' },
    corpusTokens: { type: 'number' },
    corpusScript: { type: 'string' },
    coverageNumberPossible: { type: 'boolean' },
    stemLexiconCount: { type: 'number' },
    stemLexiconHasPOS: { type: 'boolean' },
    goldParadigmAvailable: { type: 'string' },
    viability: { type: 'number' },
    recommendedApproach: { type: 'string' },
    blockers: { type: 'array', items: { type: 'string' } }
  },
  required: ['language', 'isBiactantial', 'grammarPdfLocation', 'hasRealInflectedCorpus', 'viability', 'recommendedApproach']
}

phase('Sweep')
const results = await parallel(LANGS.map(L => () => agent(
  `Map the viability of building an Apertium morphological transducer for ${L.name} (ISO ${L.iso}). VERIFY EVERYTHING ON DISK — never assume; the audit over-claimed Yakkha's corpus (it turned out to be dict-glosses, not running text), so be skeptical and check actual bytes.
Repos to search: ${L.repos} (under ${BASE}). Known reference grammar: ${L.grammar}. Context: ${L.note}
We already built a productive Yakkha (Kiranti, biactantial) transducer at 91% held-out by: locating the reference-grammar PDF, extracting its paradigm tables, and generating a stem-independent compositional lexd+twol.
DETERMINE and report:
1. VERB SYSTEM: is it biactantial (agent+patient agreement → reuses our Yakkha machine) or different (e.g. agglutinative case / subject-only)? Read the on-disk rulebook/grammar to judge.
2. REFERENCE GRAMMAR PDF: locate it — search ${BOOKS}/ (where Schackow's Yakkha grammar was found) AND the language's repos. Report exact path if present, and TEST pdftotext extractability on a verb-morphology page (clean text vs scanned/garbled).
3. DISTILLED on-disk grammar depth (thin rulebook like Yakkha's ~15-25%, or deeper).
4. REAL INFLECTED CORPUS: does running/inflected text exist (a Bible, narratives) — NOT just dict headwords? Verify by inspecting bytes. Set hasRealInflectedCorpus + coverageNumberPossible; report script + approx tokens. (This decides whether the language can give a corpus-coverage number like the paper, which Yakkha could not.)
5. STEM LEXICON: count + whether POS-tagged + script.
6. GOLD PARADIGM: available on disk or extractable from the PDF (for char-level validation)?
Give an overall viability score 1-5 (weight grammar-PDF-availability + biactantial-reuse + corpus most heavily), the recommended build approach, and blockers. Return ONLY the structured object.`,
  { label: `map:${L.name}`, phase: 'Sweep', schema: V_SCHEMA }
)))

return { sweep: results.filter(Boolean) }