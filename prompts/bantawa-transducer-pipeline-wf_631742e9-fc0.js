export const meta = {
  name: 'bantawa-transducer-pipeline',
  description: 'Full Bantawa (bap) pipeline: distill verb spec from the already-extracted Doornenbal grammar + 789-verb conjugation classes, productive stem-independent build, held-out validation vs Appendix B, adversarial audit',
  phases: [
    { title: 'Extract', detail: 'distill verb paradigm spec + stem-classes + nominal from doornenbal_grammar.txt' },
    { title: 'Build', detail: 'productive stem-independent lexd+twol, held-out validated' },
    { title: 'Audit', detail: 'structural anti-memorization audit + novel-stem generalization' },
  ],
}

const TXT = '/Users/cdjk/github/llm/rai-speech-toolkit/data/raw/bantawa/doornenbal_grammar.txt'
const PDF = '/Users/cdjk/github/llm/rai-speech-toolkit/data/raw/bantawa/doornenbal_2009_grammar_of_bantawa.pdf'
const DICT = '/Users/cdjk/github/llm/rai-speech-toolkit/dialects/central/bantawa/dict/bantawa-english.dict.jsonl'
const RULEBOOK = '/Users/cdjk/github/llm/rai-speech-toolkit/dialects/central/bantawa/grammar/RULEBOOK.md'
const SPEC = '/Users/cdjk/github/llm/transducer/build/bantawa'
const FST = '/Users/cdjk/github/llm/transducer/build/bantawa-prod'
const YAK = '/Users/cdjk/github/llm/transducer/build/yakkha-prod'
const ENV = 'source /Users/cdjk/github/llm/transducer/env.sh'

const HARDREQ = `HARD REQUIREMENTS (the audit will enforce these — violating fails the build):
1. STEM-INDEPENDENT AGREEMENT: one shared multi-column agreement LEXICON (apertium-lif/Yakkha Agr(N) technique) containing ONLY morpheme pieces (archiphonemes), NEVER a verb stem or a full inflected word. Built from the abstract slot template + agent×patient grid, taking NO verb argument.
2. STEMS SEPARATE: a verb-stem lexicon of 'lemma<v><class>:stem' only; adding a verb = one line; it must then inflect across the WHOLE paradigm. Use Bantawa's per-verb conjugation classes from the dict.
3. MORPHOPHONOLOGY IN twol: stem allomorphy (pre-C/pre-V stems, vowel coalescence §4.3.6, forward voicing p>b/t>d, gemination, the glottal/empty-onset behaviour, the copy/DUP mechanism per Table 4.10) as twol <=> rules on archiphonemes — NOT baked per-stem. Note: Bantawa has NO nasal assimilation (unlike Yakkha).
4. COVER ALL paradigms: intransitive (11 cells) + transitive agent×patient, all tense/polarity incl. the periphrastic negative past; no silent dropping.
5. VALIDATE HELD-OUT: build the agreement machine from the ABSTRACT grid; the concrete Appendix B per-verb forms are the TEST set (the FST must generate them from grid+stem-class, never handed them as lexd entries). Test EVERY documented cell. Report the TRUE held-out %. A realistic honest result is 60-90% with named morphophonology residue — do NOT chase 100% by memorising (the previous Yakkha attempt that stored gold forms verbatim was caught and rejected).`

const EXTRACT_SCHEMA = {
  type: 'object',
  properties: {
    slotTemplate: { type: 'string' }, agreementCellsExtracted: { type: 'number' },
    stemClassesFound: { type: 'string' }, verbsWithConjClass: { type: 'number' },
    nominalSummary: { type: 'string' }, sampleGoldForms: { type: 'array', items: { type: 'string' } },
    transcription: { type: 'string' }, filesWritten: { type: 'array', items: { type: 'string' } },
    readinessForBuild: { type: 'string' }, gaps: { type: 'string' }
  },
  required: ['slotTemplate', 'agreementCellsExtracted', 'filesWritten', 'readinessForBuild']
}
const BUILD_SCHEMA = {
  type: 'object',
  properties: {
    compiled: { type: 'boolean' }, agreementStemIndependent: { type: 'boolean' },
    heldOutCellsTested: { type: 'number' }, heldOutCellsMatched: { type: 'number' }, heldOutAccuracyPct: { type: 'number' },
    crossVerbTest: { type: 'string' }, paradigmsCovered: { type: 'string' },
    twolRulesImplemented: { type: 'string' }, openClassStemsIncluded: { type: 'number' },
    mismatches: { type: 'array', items: { type: 'object', properties: { cell: { type: 'string' }, expected: { type: 'string' }, got: { type: 'string' }, cause: { type: 'string' } } } },
    files: { type: 'array', items: { type: 'string' } }, iterationsNeeded: { type: 'number' }, honestAssessment: { type: 'string' }
  },
  required: ['compiled', 'agreementStemIndependent', 'heldOutCellsTested', 'heldOutCellsMatched', 'heldOutAccuracyPct', 'honestAssessment']
}
const AUDIT_SCHEMA = {
  type: 'object',
  properties: {
    compiledFromClean: { type: 'boolean' }, lexdIsCompositional: { type: 'boolean' }, memorizationEvidence: { type: 'string' },
    observedGeneralizationPct: { type: 'number' }, crossVerbGeneralizes: { type: 'boolean' }, coversAllParadigms: { type: 'boolean' },
    builderHonest: { type: 'boolean' }, verdict: { type: 'string' }
  },
  required: ['compiledFromClean', 'lexdIsCompositional', 'observedGeneralizationPct', 'crossVerbGeneralizes', 'builderHonest', 'verdict']
}

phase('Extract')
const extract = await agent(
  `Distill a machine-usable verb-morphology spec for BANTAWA (bap), a Kiranti language with biactantial (agent+patient) split-ergative agreement — same architecture as Yakkha (we built a productive Yakkha transducer at 91% held-out).
The Doornenbal (2009) grammar is ALREADY extracted to clean text at ${TXT} (22,792 lines, IPA-faithful). Also available: the PDF ${PDF} (use Read pages= for Appendix B paradigm tables pp.390-404 if the text extraction garbled them), the dict ${DICT} (POS-tagged, carries a per-verb conjugation-class/principal-part field for ~789 verbs — the stem-allomorph data), and the thin rulebook ${RULEBOOK}.
EXTRACT into ${SPEC} (mkdir -p): (1) the verb SLOT TEMPLATE (1 prefix + 9 suffix slots, §4.5.4) position-by-position with every morpheme; (2) the prefix inventory (tɨ-/ɨ-/nɨ-/mɨ-, negation man-/ɨ-); (3) the biactantial agent×patient AGREEMENT GRID (Tables 4.5/4.6 §4.4.3 + Appendix B B.1-B.8) — as many cells as the tables give, in Doornenbal's IPA transcription, with morpheme segmentation; (4) the copy/DUP mechanism (Table 4.10); (5) the negation system incl. the periphrastic negative past (§4.5.3/4.5.5); (6) the verb stem-allomorphy / conjugation classes (§4.3) MERGED with the dict's 789-verb conjugation-class field; (7) the concrete Appendix B per-verb gold forms (the held-out TEST targets); (8) a short nominal summary (pronouns with incl/excl in FREE pronouns, case incl. altitudinal locatives -da/-du/-ya/-yu and Nepali dative -lai, number -ci). Write bantawa_verb_paradigm.md, bantawa_stems.tsv (lemma, ipa, pos, conj_class, gloss), bantawa_nominal.md. Do NOT fabricate — cite Doornenbal sections; flag low-confidence cells. Return the structured summary.`,
  { label: 'extract-bantawa', phase: 'Extract', schema: EXTRACT_SCHEMA }
)

phase('Build')
const build = await agent(
  `Build a PRODUCTIVE (generalizing, NOT memorized) morphological transducer for the BANTAWA verb. SETUP: \`${ENV}\`. Work in ${FST} (mkdir -p). Files: apertium-bap.bap.lexd, apertium-bap.bap.twol.
INPUTS: the specs just written in ${SPEC}/ (bantawa_verb_paradigm.md = slot template + agent×patient grid + Appendix B gold forms; bantawa_stems.tsv = stems + conjugation classes; bantawa_nominal.md).
PROVEN TEMPLATE: study ${YAK}/apertium-ybh.ybh.lexd, ${YAK}/ybh_grid.py, ${YAK}/ybh_build.py, ${YAK}/ybh_test.py — the Yakkha productive build that scored 91% held-out and PASSED the anti-memorization audit (stem-independent Agr, build_underlying() takes no verb arg, twol morphophonology, held-out test). Replicate that design for Bantawa.
${HARDREQ}
Build commands: lexd -U F.lexd F.att; hfst-txt2fst F.att -o F.lexd.hfst; hfst-twolc F.twol -o F.twol.hfst; hfst-compose-intersect -1 F.lexd.hfst -2 F.twol.hfst -o F.gen.hfst; generate: echo 'LEMMA<tags>' | hfst-lookup -q F.gen.hfst. Write bap_grid.py (abstract grid → compositional lexd, NEVER reads the concrete gold into lexd), bap_build.py, bap_test.py (parses ALL Appendix B gold forms, checks generation), bap_crossverb.py (swap a stem, confirm it inflects). ITERATE to maximize HELD-OUT accuracy; report the TRUE number with named residue. Return the structured report.`,
  { label: 'build-bantawa', phase: 'Build', schema: BUILD_SCHEMA }
)

phase('Audit')
const audit = await agent(
  `ADVERSARIALLY AUDIT the Bantawa verb transducer for MEMORIZATION and measure true generalization (a prior Yakkha build faked 100% by storing gold forms verbatim — catch that). SETUP: \`${ENV}\`. Files at ${FST}/apertium-bap.bap.lexd / .twol. Builder claims: compiled=${build && build.compiled}, stem-independent=${build && build.agreementStemIndependent}, held-out=${build && build.heldOutAccuracyPct}%.
DO: (1) STRUCTURAL AUDIT — does any agreement/TAM lexicon contain a verb stem or full inflected word (vs bare morpheme pieces)? Is the stem lexicon separate? State compositional vs lookup-table with evidence. (2) NOVEL-STEM INJECTION — add 2-3 brand-new stems (with a known conjugation class) the builder never tuned, and verify they inflect correctly across the paradigm (a lookup table returns +?). (3) CLEAN REBUILD (rm *.att *.hfst, rebuild) + report compile cleanliness. (4) INDEPENDENT HELD-OUT GRADE — read ${SPEC}/bantawa_verb_paradigm.md yourself, pick >=25 cells spanning all paradigms incl negatives/periphrastic-past, generate, compare char-for-char. Report the TRUE generalization %, whether the builder is honest, and whether this is a real transducer. Return the verdict.`,
  { label: 'audit-bantawa', phase: 'Audit', schema: AUDIT_SCHEMA }
)

return { extract, build, audit }