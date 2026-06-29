export const meta = {
  name: 'yakkha-productive-build',
  description: 'Build a PRODUCTIVE (non-memorized) Yakkha verb transducer: stem-independent agreement lexicon + twol morphophonology, validated on HELD-OUT cells and a held-out verb; verifier structurally audits for memorization',
  phases: [
    { title: 'Build', detail: 'compositional verb FST from the abstract grid; held-out validation' },
    { title: 'Audit', detail: 'structural anti-memorization audit + independent held-out generalization grade' },
  ],
}

const ENV = 'source /Users/cdjk/github/llm/transducer/env.sh'
const SPEC = '/Users/cdjk/github/llm/transducer/build/yakkha'
const FST = '/Users/cdjk/github/llm/transducer/build/yakkha-prod'
const OLDFST = '/Users/cdjk/github/llm/transducer/build/yakkha-fst'
const REF = '/Users/cdjk/github/llm/transducer/reference/apertium-lif'

const BUILD_SCHEMA = {
  type: 'object',
  properties: {
    compiled: { type: 'boolean' },
    agreementStemIndependent: { type: 'boolean' },
    encodingApproach: { type: 'string' },
    heldOutCellsTested: { type: 'number' },
    heldOutCellsMatched: { type: 'number' },
    heldOutAccuracyPct: { type: 'number' },
    crossVerbTest: { type: 'string' },
    paradigmsCovered: { type: 'string' },
    mismatches: { type: 'array', items: { type: 'object', properties: { cell: { type: 'string' }, expected: { type: 'string' }, got: { type: 'string' }, cause: { type: 'string' } } } },
    twolRulesImplemented: { type: 'string' },
    buildCommands: { type: 'string' },
    files: { type: 'array', items: { type: 'string' } },
    iterationsNeeded: { type: 'number' },
    honestAssessment: { type: 'string' }
  },
  required: ['compiled', 'agreementStemIndependent', 'heldOutCellsTested', 'heldOutCellsMatched', 'heldOutAccuracyPct', 'honestAssessment']
}
const AUDIT_SCHEMA = {
  type: 'object',
  properties: {
    compiledFromClean: { type: 'boolean' },
    lexdIsCompositional: { type: 'boolean' },
    memorizationEvidence: { type: 'string' },
    heldOutCellsTested: { type: 'number' },
    heldOutCellsMatched: { type: 'number' },
    observedGeneralizationPct: { type: 'number' },
    crossVerbGeneralizes: { type: 'boolean' },
    coversAllParadigms: { type: 'boolean' },
    builderHonest: { type: 'boolean' },
    verdict: { type: 'string' }
  },
  required: ['compiledFromClean', 'lexdIsCompositional', 'observedGeneralizationPct', 'crossVerbGeneralizes', 'builderHonest', 'verdict']
}

phase('Build')
const build = await agent(
  `Build a PRODUCTIVE (generalizing) morphological transducer for the YAKKHA verb — NOT a lookup table. A previous build at ${OLDFST} CHEATED: it decomposed each gold form and stored it verbatim in the lexd, then tested the same cells (tautological 100%, but only 61.5% on held-out cells, and whole paradigms missing). You must NOT do that.

SETUP: \`${ENV}\`. Work in a FRESH dir ${FST} (mkdir -p). Files: apertium-ybh.ybh.lexd, apertium-ybh.ybh.twol.

HARD REQUIREMENTS (the verifier will structurally audit for these — violating them fails the build):
1. STEM-INDEPENDENT AGREEMENT. The agreement/TAM lexicon(s) must contain ONLY morpheme pieces (the slot fillers -a/-meʔ/-u/-ci/-ŋ/-ka/-n/-nen/=na… as morphophonemic strings with archiphonemes), NEVER a verb stem and NEVER a full inflected word. Build it from the ABSTRACT 63-cell grid + the 18-slot template (yakkha_verb_paradigm.md §2 slot template, §3 morpheme inventory, the 63-cell grid) using the apertium-lif multi-column \`LEXICON Agr\` + \`Agr(N)\` column-linking technique (study ${REF}/apertium-lif.lif.lexd). ONE agreement machine, shared by ALL verbs.
2. STEMS SEPARATE. A separate verb-stem lexicon holds each verb's stem + a stem-class tag (the 7 classes in yakkha_phonology_stems.md). The pattern filter forces stem.class == agreement-licensed allomorph. Adding a new verb = adding its stem + class ONLY; it must then inflect across the WHOLE paradigm with no per-cell work.
3. twol DOES THE MORPHOPHONOLOGY. The stem allomorphy (pre-V/pre-C/pre-u/pre-wa alternants, gliding ca/co/cay, pi/py; gemination; augment deletion; intervocalic voicing; negative-prefix nasal assimilation) must be twol <=> rules on archiphonemes — NOT baked into per-stem surface strings. The genuinely non-local nasal-COPY (slots 4/8) may be handled with lexd flag/consistency tags, but the copy VALUE and placement must come from the agreement columns, not from a stored full form.
4. COVER ALL DOCUMENTED PARADIGMS — nonpast, past, perfect, past-perfect, nonpast/past subjunctive, optative, imperative, affirmative AND negative, intransitive AND transitive. No silently dropping optative/subjunctive/imperative (the previous build did).

VALIDATION = HELD-OUT (this is the whole point):
- Read the model verbs and their stem sets from the spec (tumma, chimma, piʔma, kheʔma, cama, apma). Give the lexd each verb's STEM + CLASS only.
- The CONCRETE full-word gold forms (yakkha_verb_paradigm.md §6–§8 tables 8.16–8.27) are your TEST SET — the FST must GENERATE them from grid+stem-class, having never been handed them as lexd entries. Test EVERY documented cell across ALL paradigms.
- CROSS-VERB TEST: build the agreement machine, then confirm that swapping one model verb's stem produces another model verb's full correct paradigm (proves stem-independence).
Write ybh_build.py (constructs the compositional lexd from the abstract grid — it may read the morpheme inventory and stem classes, but MUST NOT read the concrete full-word gold table into lexd entries) and ybh_test.py (parses ALL concrete gold forms and checks generation). 

Proven build commands: lexd -U F.lexd F.att; hfst-txt2fst F.att -o F.lexd.hfst; hfst-twolc F.twol -o F.twol.hfst; hfst-compose-intersect -1 F.lexd.hfst -2 F.twol.hfst -o F.gen.hfst; generate: echo 'LEMMA<tags>' | hfst-lookup -q F.gen.hfst.

ITERATE to maximize HELD-OUT generation accuracy and minimize overgeneration. A REALISTIC honest result is 60–90% with genuine morphophonology errors — that is SUCCESS for a real transducer; do NOT chase 100% by memorizing. Report the TRUE held-out number over ALL documented cells, the mismatch list WITH root causes, whether the agreement lexicon is stem-independent, the cross-verb test result, twol rules implemented, and an honest assessment. Do not overstate.`,
  { label: 'build-productive', phase: 'Build', schema: BUILD_SCHEMA }
)

phase('Audit')
const audit = await agent(
  `ADVERSARIALLY AUDIT a Yakkha verb transducer for MEMORIZATION and measure true generalization. The previous build faked 100% by storing gold forms verbatim; your job is to ensure this one is genuinely compositional.
SETUP: \`${ENV}\`. Files at ${FST}/apertium-ybh.ybh.lexd and apertium-ybh.ybh.twol. Builder claims: compiled=${build && build.compiled}, stem-independent=${build && build.agreementStemIndependent}, held-out=${build && build.heldOutAccuracyPct}%.

DO THIS:
1. STRUCTURAL ANTI-MEMORIZATION AUDIT (most important): open the lexd. Does any agreement/TAM lexicon (the multi-column Agr / suffix lexicons) contain a VERB STEM or a full inflected word, rather than bare morpheme pieces? Count how many lexd entries are full surface forms vs morpheme slots. Verify the verb-stem lexicon is SEPARATE from agreement and that each verb is just stem+class. State clearly whether this is a compositional grammar or a disguised lookup table.
2. CROSS-VERB GENERALIZATION: pick a model verb, and using ONLY the agreement machine + that verb's stem+class, independently generate a paradigm region for it; also try a stem the builder did not specially tune. Do unseen agent×patient×TAM×polarity combinations generate correct forms?
3. CLEAN REBUILD + HELD-OUT GRADE: rm *.att *.hfst, rebuild from the documented commands, report clean-compile + warnings. Then read the concrete gold forms in ${SPEC}/yakkha_verb_paradigm.md yourself, pick >=25 cells SPANNING all paradigms (incl optative, transitive subjunctive, imperative, 1>2, negatives with multi -n copy), generate each, compare char-for-char. Report the TRUE generalization rate.
4. Judge whether the builder's claims are honest and whether this is a real transducer or still a lookup table.
Return the structured verdict.`,
  { label: 'audit-productive', phase: 'Audit', schema: AUDIT_SCHEMA }
)

return { build, audit }