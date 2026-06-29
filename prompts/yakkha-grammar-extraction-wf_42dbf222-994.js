export const meta = {
  name: 'yakkha-grammar-extraction',
  description: 'Distill Schackow 2015 (622pp PDF) into Limbu-grade Yakkha specs: verb paradigm grid + slot template, nominal/pronoun, phonology+stem-classes, POS-tagged stem lexicon',
  phases: [{ title: 'Extract', detail: 'parallel PDF distillation of verb paradigm, nominal, phonology/stems, and stem lexicon' }],
}

const PDF = '/Users/cdjk/github/llm/nllb-better/data/books_oa/Yakkha__A_Grammar_of_Yakkha__Schackow_LangSci_CCBY.pdf'
const WEBONARY = '/Users/cdjk/github/llm/rai-speech-toolkit/data/raw/webonary/Yakkha-Nepali-English-Dictionary.pdf'
const DICT = '/Users/cdjk/github/llm/rai-speech-toolkit/dialects/eastern/yakkha/dict/nepali-yakkha.sil-apk.dict.jsonl'
const OUT = '/Users/cdjk/github/llm/transducer/build/yakkha'
const PDFNOTE = `The PDF is cleanly text-extractable. Printed page N is roughly PDF page N+20 (Table 8.2 'Templatic representation of the verbal inflection' is around PDF page 225-227). To LOCATE sections fast: \`pdftotext -f A -l B "${PDF}" - | grep -niE "..."\` or pdftotext the whole thing and grep for the section heading. To READ table-heavy pages ACCURATELY, use the Read tool with the pages= parameter (visual rendering preserves multi-column paradigm tables that pdftotext linearizes wrongly). Verify exact pages against the table of contents (front matter, PDF pages ~5-20).`

const VERB_SCHEMA = {
  type: 'object',
  properties: {
    slotTemplate: { type: 'string' },
    slotsOrdered: { type: 'array', items: { type: 'object', properties: { position: { type: 'string' }, function: { type: 'string' }, fillers: { type: 'string' } } } },
    agreementCellsExtracted: { type: 'number' },
    tamFormsCovered: { type: 'string' },
    sampleCells: { type: 'array', items: { type: 'object', properties: { description: { type: 'string' }, form: { type: 'string' } } } },
    transcription: { type: 'string' },
    completeness: { type: 'string' },
    gaps: { type: 'string' },
    fileWritten: { type: 'string' },
    readinessForLexd: { type: 'string' }
  },
  required: ['slotTemplate', 'agreementCellsExtracted', 'fileWritten', 'readinessForLexd']
}
const NOMINAL_SCHEMA = {
  type: 'object',
  properties: {
    cases: { type: 'array', items: { type: 'object', properties: { name: { type: 'string' }, marker: { type: 'string' }, notes: { type: 'string' } } } },
    numberMarking: { type: 'string' },
    possession: { type: 'string' },
    pronounParadigm: { type: 'string' },
    otherNominal: { type: 'string' },
    fileWritten: { type: 'string' },
    readiness: { type: 'string' }
  },
  required: ['cases', 'pronounParadigm', 'fileWritten']
}
const PHON_SCHEMA = {
  type: 'object',
  properties: {
    phonemeInventory: { type: 'string' },
    orthographyMap: { type: 'string' },
    morphophonologicalRules: { type: 'array', items: { type: 'object', properties: { name: { type: 'string' }, environment: { type: 'string' }, example: { type: 'string' } } } },
    verbStemClasses: { type: 'string' },
    copyingAssimilation: { type: 'string' },
    fileWritten: { type: 'string' },
    readinessForTwol: { type: 'string' }
  },
  required: ['morphophonologicalRules', 'verbStemClasses', 'fileWritten', 'readinessForTwol']
}
const LEX_SCHEMA = {
  type: 'object',
  properties: {
    stemsTagged: { type: 'number' },
    posBreakdown: { type: 'string' },
    crosswalkMethod: { type: 'string' },
    crosswalkCoverage: { type: 'string' },
    script: { type: 'string' },
    fileWritten: { type: 'string' },
    gaps: { type: 'string' }
  },
  required: ['stemsTagged', 'fileWritten']
}

phase('Extract')

const [verb, nominal, phon, lex] = await parallel([
  () => agent(
    `Extract the YAKKHA VERB inflection system from Schackow 2015 'A Grammar of Yakkha' PDF at ${PDF}. This is the crux — Yakkha is biactantial (agent+patient agreement), same architecture as Limbu (which we just built and validated 176/176).
${PDFNOTE}
TARGETS: §8.1 Stem formation; Table 8.2 'Templatic representation of the verbal inflection' (the ordered prefix/Σ/suffix slot template — read it visually with Read pages=); §8.2 the person-marking paradigm (the FULL agent×patient agreement grid — these are big multi-page tables, read them with Read pages= to preserve columns); §8.4 tense/aspect and especially §8.4.6 the tense/aspect paradigm TABLES (printed ~p.243 ≈ PDF ~263); plus negation (the m-...-n circumfix with -N copying), imperative/subjunctive if tabled.
PRODUCE a Limbu-grade machine-usable spec: (1) the ordered slot template position-by-position (every prefix/suffix slot, its function, and the morphemes that fill it); (2) the biactantial agreement PARADIGM GRID — for as many agent→patient combinations × tense × polarity cells as the tables give, the surface affix string per cell, in Schackow's romanization. Capture the -N copying explicitly. WRITE the full spec to ${OUT}/yakkha_verb_paradigm.md (create dir if needed). 
Return the structured summary: the slot template, how many agreement cells you extracted, TAM coverage, a few sample cells (description + form), the transcription used, completeness vs gaps, and an honest readiness-for-lexd assessment compared to the Limbu van-Driem grid that yielded 176 cells. Do NOT fabricate cells — only what the tables actually give.`,
    { label: 'verb-paradigm', phase: 'Extract', schema: VERB_SCHEMA }
  ),
  () => agent(
    `Extract YAKKHA NOMINAL morphology and the PRONOUN system from Schackow 2015 PDF at ${PDF}.
${PDFNOTE}
TARGETS: ch.5 Nominal inflection (printed ~p.122 ≈ PDF ~142) — case (the enclitics: ergative/instrumental =ŋa, genitive =ka, locative =pe, ablative, comitative =nuŋ; absolutive =Ø; note split-ergativity and case stacking), number (dual -ci, plural -ni), and possessive prefixes (1 a-, 2 N-, 3 u-/o-); the free pronoun paradigm (1sg ka, 1du kanciŋ, 1pl kaniŋ, 2sg nda..., 3sg uŋ, 3nsg uŋci — note clusivity is NOT in free pronouns, only possessives/verb); numerals + classifiers; nominalizers/relativizers (=na etc).
PRODUCE a machine-usable spec of noun continuation classes (case + number + possession), the pronoun grid, and numerals. WRITE to ${OUT}/yakkha_nominal.md.
Return the structured summary. Romanization (Schackow). Do not fabricate.`,
    { label: 'nominal-pronoun', phase: 'Extract', schema: NOMINAL_SCHEMA }
  ),
  () => agent(
    `Extract YAKKHA PHONOLOGY, ORTHOGRAPHY, and VERB STEM CLASSES from Schackow 2015 PDF at ${PDF} — the inputs a twol morphophonology file needs.
${PDFNOTE}
TARGETS: ch.2-3 phonology (phoneme inventory; the four-way? stop series; vowels incl length; phonemic glottal stop /ʔ/; syllable/final-consonant restrictions); the orthography/transcription conventions (Schackow's romanization, AND how phonemic /ʔ/ and other sounds map to the SIL Devanagari orthography used in the corpus — glottal stop written as ॽ U+0975 or अ+्); §8.1 Stem formation and any stem-alternation / ablaut / augment tables (the Kiranti stem-set classes — t~n~ʔ stem-final alternations, etc.); the morphophonological processes (nasal assimilation of the negation prefix, the -N copying mechanism, vowel processes, any sandhi at morpheme boundaries).
PRODUCE: (1) a phoneme inventory; (2) a Roman<->Devanagari orthography mapping table (critical for later transliteration); (3) the verb stem-class inventory with conditioning; (4) the morphophonological RULES formalized enough to write as twol <=> rules (each: name, environment, example). WRITE to ${OUT}/yakkha_phonology_stems.md.
Return the structured summary incl. an honest readiness-for-twol assessment. Do not fabricate.`,
    { label: 'phonology-stems', phase: 'Extract', schema: PHON_SCHEMA }
  ),
  () => agent(
    `Build a POS-TAGGED YAKKHA STEM LEXICON for the transducer by cross-walking two on-disk sources.
SOURCE A (clean Devanagari lemmas, NO POS): ${DICT} — JSONL, 4830 entries {headword (Devanagari), ne:[glosses], en:[glosses]}.
SOURCE B (POS + IPA, Devanagari ~50% font-corrupt): ${WEBONARY} — a PDF. Extract its text: \`pdftotext "${WEBONARY}" ${OUT}/ybh_webonary.txt\`. Each entry has a clean IPA romanization in [brackets] followed by a bare POS token (n, v, vp, adj, adv, pro, interj). ~5116 POS-tagged entries.
TASK: produce a merged stem lexicon TSV with columns: headword_devanagari, ipa, pos, gloss_en. Strategy — parse Webonary into (ipa, pos, gloss) records; parse the SIL dict into (devanagari_headword, gloss) records; align them (by shared English gloss and/or by transliterating the Devanagari headword to IPA and matching — use whatever alignment gives the highest confident coverage). Where a Devanagari headword can be confidently POS-tagged, emit it; also emit Webonary-only entries (IPA + POS) that have no Devanagari match. Note that verb headwords are -ma infinitive citation forms (e.g. खेप्‍मा, उङ्‍खेॽमा) — keep the citation form, flag it as the verb lemma. Normalize the glottal-stop orthography (ॽ vs अ्) and strip ZWJ artifacts.
WRITE the TSV to ${OUT}/yakkha_stems.tsv and a short README of the method to ${OUT}/yakkha_stems_README.md.
Return the structured summary: how many stems tagged, POS breakdown, crosswalk method + coverage %, script, file path, gaps. Be honest about alignment confidence; do not invent POS tags.`,
    { label: 'stem-lexicon', phase: 'Extract', schema: LEX_SCHEMA }
  ),
])

return { verb, nominal, phon, lex }