export const meta = {
  name: 'yakkha-transducer-build',
  description: 'Generate + compile the first-ever Yakkha (ybh) morphological transducer (lexd+twol) from extracted Schackow specs; validate char-level against the gold paradigm; adversarially verify',
  phases: [
    { title: 'Build', detail: 'generate verb+nominal lexd/twol from specs, compile, iterate to match the gold paradigm' },
    { title: 'Verify', detail: 'independent clean rebuild + gold-grade + honesty check' },
  ],
}

const ENV = 'source /Users/cdjk/github/llm/transducer/env.sh'
const SPEC = '/Users/cdjk/github/llm/transducer/build/yakkha'
const FST = '/Users/cdjk/github/llm/transducer/build/yakkha-fst'
const LIMBU = '/Users/cdjk/github/llm/transducer/build/limbu-cal'
const REF = '/Users/cdjk/github/llm/transducer/reference/apertium-lif'
const CMDS = `Proven build commands (from the Limbu calibration that hit 176/176): (generator direction)
  lexd -U FILE.lexd FILE.att
  hfst-txt2fst FILE.att -o FILE.lexd.hfst
  hfst-twolc FILE.twol -o FILE.twol.hfst
  hfst-compose-intersect -1 FILE.lexd.hfst -2 FILE.twol.hfst -o FILE.gen.hfst
  generate a form:  echo 'LEMMA<tag1><tag2>...' | hfst-lookup -q FILE.gen.hfst
  analyzer (if needed): hfst-invert FILE.gen.hfst -o FILE.morf.hfst
Check each tool's --help and ${REF}/Makefile.am if a flag differs. Lesson from Limbu: escape any literal '?' in the twol Alphabet as %?; here romanization uses ʔ (U+0294) which is a normal letter, but watch the '=' clitic boundary and the bracket [N] copy symbol.`

const BUILD_SCHEMA = {
  type: 'object',
  properties: {
    compiled: { type: 'boolean' },
    cellsTested: { type: 'number' },
    cellsMatched: { type: 'number' },
    accuracyPct: { type: 'number' },
    dimensionsCovered: { type: 'string' },
    mismatches: { type: 'array', items: { type: 'object', properties: { cell: { type: 'string' }, expected: { type: 'string' }, got: { type: 'string' } } } },
    verbModelStems: { type: 'string' },
    openClassStemsIncluded: { type: 'number' },
    lexCoverageNote: { type: 'string' },
    nasalCopyHandling: { type: 'string' },
    buildCommands: { type: 'string' },
    files: { type: 'array', items: { type: 'string' } },
    iterationsNeeded: { type: 'number' },
    hardestPart: { type: 'string' },
    honestAssessment: { type: 'string' }
  },
  required: ['compiled', 'cellsTested', 'cellsMatched', 'accuracyPct', 'buildCommands', 'files', 'honestAssessment']
}
const VERIFY_SCHEMA = {
  type: 'object',
  properties: {
    compiledFromClean: { type: 'boolean' },
    cellsTested: { type: 'number' },
    cellsMatched: { type: 'number' },
    observedAccuracyPct: { type: 'number' },
    builderReportHonest: { type: 'boolean' },
    compileWarnings: { type: 'string' },
    discrepancies: { type: 'string' },
    verdict: { type: 'string' }
  },
  required: ['compiledFromClean', 'observedAccuracyPct', 'builderReportHonest', 'verdict']
}

phase('Build')
const build = await agent(
  `Build the FIRST-EVER morphological transducer for YAKKHA (ISO ybh), a Kiranti language. No transducer has ever existed for Yakkha. You will generate an Apertium lexd morphotactics file + a twol morphophonology file, compile them, and validate against the gold paradigm we just extracted from Schackow (2015).

SETUP: \`${ENV}\`. Work in ${FST} (mkdir -p it). Name files apertium-ybh.ybh.lexd and apertium-ybh.ybh.twol.

READ THESE INPUTS FULLY:
- ${SPEC}/yakkha_verb_paradigm.md — the 18-position slot template (Table 8.2), the 63-cell biactantial agreement grid, the negation circumfix N-…-n with -N nasal copying, the TAM/mood system, and ~600 CONCRETE decomposed gold forms (e.g. \`tund-a-ŋ-c-u-ŋ-ci-ŋ=ha\` 1du.excl>3nsg PST; \`chim-me-ŋ-ga=na\` 2sg>1sg NPST; \`n-chimd-a-n-c-u-n-ci-ŋa-n=ha\` NEG with three -n copies). THESE CONCRETE FORMS ARE YOUR VALIDATION TARGETS.
- ${SPEC}/yakkha_nominal.md — case enclitics (=ŋa erg, =ka gen, =pe loc, =nuŋ com, =phaŋ abl), number (-ci du, -ni pl), possessive prefixes (a-/N-/u-), pronoun grid, numerals.
- ${SPEC}/yakkha_phonology_stems.md — the 7 verb stem classes + allomorph matrix (the pre-V/pre-C/pre-u/pre-wa stem alternants for the model verbs), the morphophonological rules (~10 are twol-encodable; the nasal-copy R15 and complex-predicate repairs are NOT pure-twol → handle by lexicalizing in the morphotactics, exactly as the Limbu build did), and the Roman↔Devanagari orthography map.
- TEMPLATE (proven): ${LIMBU}/toy.lexd and ${LIMBU}/toy.twol — the Limbu biactantial transducer that scored 176/176. REUSE its technique: the multi-column \`LEXICON Agr\` whose columns are scattered across discontinuous prefix/suffix positions referenced \`Agr(1)..Agr(K)\` in the Verbs PATTERN, per-entry stem-class tags + a pattern-final \`[^[..]]\` filter to force one consistent cell and the right stem allomorph.
- REFERENCE: ${REF}/apertium- lif.lif.lexd / .twol for additional idioms.

WORK IN SCHACKOW ROMANIZATION (not Devanagari) for this build — that is what the gold forms are in, so we can validate char-for-char. (Devanagari transliteration is a later step.)

SCOPE for this build:
1. VERB ENGINE (priority): encode the full biactantial agreement grid (intransitive S + transitive A>P), all TAM (nonpast -meʔ/-wa, past -a, perfect, past-perfect), mood (subjunctive, optative, imperative), and the negation system with -N copying, as a lexd Agr multi-column lexicon. Include the MODEL VERBS that appear in the paradigm tables (at least tumma 'understand' tum-/tums-~tund-/tumm-, chimma 'ask', piʔ 'give', kheʔma 'go', cama 'eat') with their stem-class + allomorphs, so you can validate.
2. NOMINAL morphotactics: noun continuation classes (case + number + possessive prefix), the pronoun grid, numerals.
3. OPEN-CLASS LEXICON for coverage: load the non-verb open-class stems (n, adj, adv, num, pro) from ${SPEC}/yakkha_stems.tsv (IPA/roman column) as simple \`lemma<pos>:lemma\` root entries (these need no agreement). You do NOT need to stem-class the 700 verbs for this build (that lexical task is deferred) — model verbs suffice for verb validation.
4. twol: implement the ~10 encodable morphophonological rules; lexicalize the nasal-copy and other non-local processes in the lexd columns.

${CMDS}

ITERATE until: (a) the whole pipeline COMPILES cleanly, and (b) you maximize char-for-char matches against the gold forms. Write a test script (like the Limbu gen.py/test.py) that parses the concrete decomposed forms from yakkha_verb_paradigm.md and checks generation for AT LEAST 60 cells spanning intransitive + transitive, 1/2/3 person for both arguments, sg/dual/plural, inclusive/exclusive, all TAM, and affirmative + negative (incl. the 3×-n-copy negatives). Log each iteration's failures and fixes. Be honest — report the REAL match rate, do not overstate.

Return the structured report: compiled?, cells tested/matched + accuracy%, the mismatch list (expected vs got), which model verbs + how many open-class stems you included, how you handled nasal copying, final build commands, file paths, iterations, the hardest part, and an honest assessment of remaining work for broad coverage.`,
  { label: 'build-yakkha', phase: 'Build', schema: BUILD_SCHEMA }
)

phase('Verify')
const verify = await agent(
  `ADVERSARIALLY verify the first-ever Yakkha transducer just built. Do NOT trust the builder's self-report.
SETUP: \`${ENV}\`. Files at ${FST}/apertium-ybh.ybh.lexd and apertium-ybh.ybh.twol. Builder claims: compiled=${build && build.compiled}, accuracy=${build && build.accuracyPct}% on ${build && build.cellsTested} cells. Build commands it used:
${build && build.buildCommands}

DO THIS:
1. CLEAN REBUILD: delete derived artifacts (*.att, *.hfst) in ${FST} but keep the .lexd/.twol; rebuild from scratch with the documented commands; report whether it compiles cleanly and any warnings.
2. INDEPENDENT GOLD GRADE: open ${SPEC}/yakkha_verb_paradigm.md yourself, pick your OWN sample of >=20 concrete gold forms — deliberately include cells the builder did NOT report and include negatives with -n copying, perfect/past-perfect, subjunctive, optative, and 1>2 portmanteau. Generate each from the rebuilt FST (hfst-lookup) and compare char-for-char to the gold form.
3. Report the TRUE match rate, whether the builder's claim was honest (within a few points), and any fragility (overgeneration = multiple outputs per input, empty outputs, compile warnings).
Return the structured verdict.`,
  { label: 'verify-yakkha', phase: 'Verify', schema: VERIFY_SCHEMA }
)

return { build, verify }