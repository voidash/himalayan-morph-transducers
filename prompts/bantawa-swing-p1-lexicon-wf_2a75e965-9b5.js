export const meta = {
  name: 'bantawa-swing-p1-lexicon',
  description: 'Phase 1 of the coverage swing: extract the 268pp Bantawa Dictionary + Doornenbal word list, normalize to IPA with conjugation classes, integrate at scale, re-audit + re-measure coverage',
  phases: [
    { title: 'ExtractDict', detail: 'parse the 268pp dictionary PDF + Doornenbal Appendix C into a normalized IPA stem lexicon' },
    { title: 'Integrate', detail: 'load at scale (separate lexicon), rebuild, re-audit no-overgeneration, re-measure coverage' },
  ],
}

const ENV = 'source /Users/cdjk/github/llm/transducer/env.sh'
const FST = '/Users/cdjk/github/llm/transducer/build/bantawa-prod'
const DICTPDF = '/Users/cdjk/github/llm/nllb-better/data/books_zlib/Bantawa__A_Bantawa_Dictionary.pdf'
const GTXT = '/Users/cdjk/github/llm/rai-speech-toolkit/data/raw/bantawa/doornenbal_grammar.txt'
const SPEC = '/Users/cdjk/github/llm/transducer/build/bantawa'

const EXTRACT_SCHEMA = { type: 'object', properties: {
  orthographyKey: { type: 'string' }, entriesExtracted: { type: 'number' }, posBreakdown: { type: 'string' },
  verbsWithStemClass: { type: 'number' }, conjClassDerivation: { type: 'string' }, ipaNormalization: { type: 'string' },
  compoundsHandled: { type: 'string' }, fileWritten: { type: 'string' }, dedupVsExisting: { type: 'string' }, gaps: { type: 'string' } },
  required: ['entriesExtracted', 'fileWritten', 'conjClassDerivation'] }
const INTEGRATE_SCHEMA = { type: 'object', properties: {
  compiled: { type: 'boolean' }, lexiconSizeBefore: { type: 'number' }, lexiconSizeAfter: { type: 'number' },
  paradigmHeld: { type: 'string' }, illicitRejected: { type: 'string' }, garbageRejected: { type: 'string' },
  strictCoveragePct: { type: 'number' }, strictPlusIPct: { type: 'number' }, guesserPct: { type: 'number' },
  coverageDelta: { type: 'string' }, overgenClean: { type: 'string' }, topRemainingUnknowns: { type: 'string' }, honestSummary: { type: 'string' } },
  required: ['compiled', 'lexiconSizeAfter', 'paradigmHeld', 'strictCoveragePct', 'strictPlusIPct', 'honestSummary'] }

phase('ExtractDict')
const extract = await agent(
  `Extract a LARGE Bantawa stem lexicon from the 268-page Bantawa-English dictionary at ${DICTPDF} (and Doornenbal's Appendix C "Word list", p.410, in ${GTXT}). This is the highest-leverage step in raising the transducer's corpus coverage (a guesser diagnostic showed ~81% of currently-uncovered tokens are real Bantawa words missing from our small 2,040-entry lexicon).
SETUP: \`${ENV}\`. pdftotext extracts this dictionary cleanly.
FIRST, determine the dictionary's ORTHOGRAPHY/transcription key (read its front matter, pages ~1-15): the sample shows conventions like 'ü'=/ɨ/ (high central vowel — IMPORTANT, this dictionary WRITES the vowel that Devanagari cannot), 'q'=/ŋ/ (e.g. cüq=cɨŋ), '?'=/ʔ/ glottal, '+'=compound/morpheme boundary, and verb headwords carry a pre-vocalic stem vowel in parentheses '-(u)'/'-(a)' (e.g. cant-(u), ca+nus-(u)) which encodes the CONJUGATION CLASS. Confirm these against the dictionary's own key before parsing.
PARSE every entry: headword -> normalize to Doornenbal IPA (ü->ɨ, q->ŋ, ?->ʔ, strip/record compound '+' boundaries), POS, gloss, and for verbs derive the conjugation class from the -(u)/-(a) stem-alternation notation (map to the existing class scheme used in ${SPEC}/bantawa_stems.tsv / ${FST}/bap_lexicon.py: cl_1t, cl_2s, cl_3l, cl_3v, the class-3 mutation/deletion/glide subclasses). 
DEDUP against the existing ${SPEC}/bantawa_stems.tsv (749 verbs) and the dict-derived nominals already loaded — report only NET-NEW entries.
WRITE a normalized TSV to ${FST}/bantawa_biglex.tsv with columns: ipa_headword, pos, conj_class (verbs; blank/uninflected for nouns), gloss, compound_parts, source. Report the entry count, POS breakdown, how many verbs got a conjugation class, your normalization rules, and gaps/low-confidence cases. Do NOT fabricate classes — if the stem notation is ambiguous, mark the verb uninflected/flagged rather than guess. Return the structured summary.`,
  { label: 'extract-bigdict', phase: 'ExtractDict', schema: EXTRACT_SCHEMA }
)

phase('Integrate')
const integrate = await agent(
  `Integrate the large Bantawa lexicon and re-measure coverage. SETUP: \`${ENV}\`. Build at ${FST}. New lexicon: ${FST}/bantawa_biglex.tsv (${extract && extract.entriesExtracted} entries, from the 268pp dictionary). Existing harness: bap_lexicon.py, bap_build.py, bap_coverage.py, bap_relaxed.py, bap_audit.py.
LOAD the big lexicon into the transducer in a SEPARATE lexd lexicon (e.g. BigLexRoot / BigLexVerb) so it stays distinct from the gold/mined material (Codex's overgeneration-control rule). Verbs get their derived conjugation class -> they inflect through the existing stem-independent agreement machine; nouns/adj/adv/etc become root entries; uninflected/flagged verbs carry a visible tag. Do NOT modify bap_grid.py or the twol agreement machine. Rebuild (lexd -U; hfst-txt2fst; hfst-twolc; hfst-compose-intersect; hfst-invert -> apertium-bap.bap.morf.hfst).
RE-AUDIT (mandatory, must still pass): held-out paradigm 143/143; the 16 illicit agreement bundles still rejected; the 28 garbage tokens still unknown. If lexicon scale-up introduces overgeneration (e.g. a wrong conj class makes a real word generate spurious analyses), report it and constrain.
RE-MEASURE coverage on the same corpus (CDC textbook + UDHR) with bap_coverage.py + bap_relaxed.py: report STRICT, STRICT+/ɨ, and guesser (separate) coverage % word-only; the DELTA vs the 41.5% (strict+/ɨ) pre-Phase-1 number; ambiguity; and the new top-20 remaining unknowns (to target Phase 2). Be honest about how much the big dictionary moved the needle. Return the structured summary.`,
  { label: 'integrate-bigdict', phase: 'Integrate', schema: INTEGRATE_SCHEMA }
)

return { extract, integrate }