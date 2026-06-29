export const meta = {
  name: 'limbu-biactantial-calibration',
  description: 'Validate LLM generation of a biactantial Limbu verb transducer (lexd+twol) against van Driem gold paradigm, with adversarial re-verification',
  phases: [
    { title: 'Build', detail: 'generate + compile a toy biactantial Limbu verb FST, iterate until it matches the gold paradigm' },
    { title: 'Verify', detail: 'independent adversarial rebuild + gold-grade from a clean state' },
  ],
}

const ENV = 'source /Users/cdjk/github/llm/transducer/env.sh'
const BUILDDIR = '/Users/cdjk/github/llm/transducer/build/limbu-cal'
const GRAMMAR = '/Users/cdjk/github/llm/limbu-speech-toolkit/docs/limbu-grammar'
const REF = '/Users/cdjk/github/llm/transducer/reference/apertium-lif'

const BUILD_SCHEMA = {
  type: 'object',
  properties: {
    compiled: { type: 'boolean' },
    verbUsed: { type: 'string' },
    cellsTested: { type: 'number' },
    cellsMatched: { type: 'number' },
    accuracyPct: { type: 'number' },
    dimensionsCovered: { type: 'string' },
    mismatches: { type: 'array', items: { type: 'object', properties: {
      cell: { type: 'string' }, expected: { type: 'string' }, got: { type: 'string' } } } },
    buildCommands: { type: 'string' },
    files: { type: 'array', items: { type: 'string' } },
    iterationsNeeded: { type: 'number' },
    difficulty: { type: 'string' },
    transferToYakkha: { type: 'string' }
  },
  required: ['compiled', 'cellsTested', 'cellsMatched', 'accuracyPct', 'buildCommands', 'transferToYakkha']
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
  `You are calibrating an LLM-driven generator for Apertium BIACTANTIAL (polypersonal) verb morphology. GOAL: produce a SMALL but COMPLETE, COMPILING Apertium finite-state transducer (a lexd morphotactics file + a twol morphophonology file) for ONE Limbu verb's full subject/object agreement paradigm, written in van Driem ROMAN/phonemic transcription (NOT Sirijunga script), and prove it GENERATES van Driem's published gold paradigm forms.

SETUP: run \`${ENV}\` first (this puts lexd, hfst-twolc, hfst-txt2fst, hfst-compose-intersect, hfst-proc, hfst-fst2fst, lt-proc on PATH). Work in a fresh directory: \`mkdir -p ${BUILDDIR}\` and write toy.lexd + toy.twol there.

INPUTS TO READ:
1. Gold paradigm + slot chart: ${GRAMMAR}/03-verb-agreement-syntax.md (read it FULLY — §1.1 the pf1-pf3 / sf1-sf11 slot chart, §2 morpheme inventory, and §4.2 the COMPLETE gold surface grid for the transitive verb ɔ·mɔpma? 'look at' = ~45 agreement combinations x polarity; plus the intransitive/reflexive paradigms). Also ${GRAMMAR}/02-pronouns-verb-overview.md for the slot diagram. This file IS your answer key.
2. Reference TECHNIQUE: ${REF}/apertium-lif.lif.lexd and ${REF}/apertium-lif.lif.twol. STUDY how the multi-column \`LEXICON SubjPersonNumber\` (8 colon-separated columns per row) is referenced as \`SubjPersonNumber(1)..(8)\` interleaved around the stem in the Verbs PATTERN to encode ONE discontinuous prefix+suffix agreement cell, how per-entry lexd tags \`[ssg1]\` + the pattern-final filter \`[^[..],^[..]]\` enforce one consistent cell, and how twol archiphonemes \`%{X%}:a %{X%}:b\` + \`<=>\` rules realize morphophonology. ADAPT this technique, but in Roman transcription matching the gold forms.
3. Canonical build commands: ${REF}/Makefile.am is the source of truth for the lexd->hfst->twol->compose pipeline. Read it and replicate the GENERATOR direction (you do not need the full Apertium .bin; an hfst generator transducer is enough). Do NOT assume command flags — check each tool's --help and the Makefile.

BUILD (generator direction, adapt exact flags from the Makefile/--help): compile toy.lexd with \`lexd\` to an ATT file, \`hfst-txt2fst\` it; compile toy.twol with \`hfst-twolc\`; compose with \`hfst-compose-intersect\`; then generate a surface form from a lemma+tag string. To generate, try \`echo 'LEMMA<v><tag1><tag2>...' | hfst-lookup -q FST\` or \`hfst-fst2fst\` + \`lt-proc -g\` or \`hfst-proc -g\` — use whichever the installed tools support.

ITERATE (this is the point of the exercise) until: (a) it COMPILES with no errors, AND (b) for a representative sample of AT LEAST 20 paradigm cells spanning 1st/2nd/3rd person, singular/dual/plural number, inclusive/exclusive, transitive subject+object combos, and at least 3 NEGATIVE forms, the GENERATED surface form MATCHES van Driem's gold form character-for-character. Log what failed and how you fixed it each round.

Then return the structured report: whether it compiled, the verb used, how many of how many gold cells matched (with the exact mismatch list expected-vs-got), the dimensions covered, the final build commands, the file paths, iterations needed, an HONEST account of how hard the slot-chart->lexd translation was, and what will vs won't transfer to building Yakkha's verb system (same Kiranti biactantial architecture, also has a published paradigm). Be rigorous and do not overstate the match rate.`,
  { label: 'build-toy', phase: 'Build', schema: BUILD_SCHEMA }
)

phase('Verify')
const verify = await agent(
  `You are ADVERSARIALLY verifying a calibration build. Do NOT trust the builder's self-reported accuracy — re-derive it independently.

SETUP: \`${ENV}\`. The generated files are at ${BUILDDIR}/toy.lexd and ${BUILDDIR}/toy.twol. The builder's claimed result: compiled=${build && build.compiled}, accuracy=${build && build.accuracyPct}% on ${build && build.cellsTested} cells, verb=${build && build.verbUsed}. Build commands it used:
${build && build.buildCommands}

DO THIS:
1. CLEAN REBUILD: delete all derived artifacts in ${BUILDDIR} (the *.hfst, *.att — but NOT toy.lexd/toy.twol), then rebuild from scratch using the documented commands. Report whether it compiles cleanly from a clean state and any warnings.
2. INDEPENDENT GOLD GRADE: read van Driem's gold paradigm yourself in ${GRAMMAR}/03-verb-agreement-syntax.md §4.2 (and the intransitive paradigms). Pick your OWN sample of at least 15 paradigm cells — do NOT reuse the builder's sample; deliberately include cells the builder did NOT report (different person/number/polarity combos). Generate each from the rebuilt FST and compare to gold character-for-character.
3. Report the TRUE match rate you observe, whether the builder's claim was honest (within a few points), and any compile warnings or fragility you find.

Return the structured verdict.`,
  { label: 'verify-toy', phase: 'Verify', schema: VERIFY_SCHEMA }
)

return { build, verify }