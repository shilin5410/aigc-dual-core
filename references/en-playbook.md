# English Academic Rewriting Playbook

Goal: make an English academic draft read like a careful scholar wrote it, by rebuilding rhythm and sharpening claim–evidence links, while preserving every number, citation, quotation, hedge, term, and logical relation.

Read the `sgaofen/humanizer-local-model` and `academic-humanizer` parts of `core-blueprint.md` first.

## 1. Two-pass model (one main rewrite + at most two targeted fixes)

### Pass A — faithful academic rewrite

1. **Ledger first.** List all numbers, units, dates, sample sizes, statistics, p-values, models, dataset names, figure/table numbers, equations, citation markers, quoted text, acronyms, and field-specific terms.
2. **Map each claim to its evidence.** For every empirical sentence, identify:
   - claim type: background / method / result / interpretation / limitation / recommendation;
   - evidence pointer: number, table/figure, citation, or none;
   - strength verb: shows, suggests, is consistent with, may, proves, demonstrates.
   Do not strengthen or weaken the verb unless the rewrite also explicitly reports the evidence that justifies it and keeps the original purpose.
3. **Rewrite for academic rhythm and clarity**, not for a detector score:
   - lead with the subject and action;
   - replace nominalizations (`the utilization of`, `the implementation of`) with verbs where it reads better;
   - cut empty throat-clearing (`It is worth noting that`, `It is important to emphasize that`);
   - remove significance inflation and promotional adjectives;
   - split only sentences that carry more than one independent claim;
   - combine only sentences whose separation is mechanically choppy;
   - vary sentence length naturally: a short sentence can state the consequence; a longer one can carry the condition and comparison;
   - prefer concrete, precise verbs over `leverage / utilize / foster / showcase / underscore / delve`.
4. **Keep legitimate academic features**: evidence-tied hedging (`may`, `suggests`, `is consistent with`, `to some extent`), `we`, passive voice in Methods, definitions, symbols, equations, field terms, and full citations.
5. **Do not add specificity.** If the original says “improves performance”, do not invent “by 18% on ImageNet”. If it says “may reduce”, do not write “reduces”. If it does not name a mechanism, do not add one.
6. **Write the focus card before editing (v1.1).** State the paper's controlling claim in one sentence from the original; give each paragraph one job and one topic sentence; rank at most three supporting points per paragraph; list real limitations and negative results separately so they are preserved once, in the most relevant place.

### Pass B — academic Claim–Evidence review (light touch)

Check only these:

- **Over-claiming verbs**: `demonstrate` / `prove` / `establish` when evidence is observational or modest.
- **Novelty padding**: repeated `novel`, `first`, `to the best of our knowledge`; cut unless essential and accurate.
- **Significance hype**: `paves the way`, `paradigm shift`, `revolutionary`, `unprecedented`, `a testament to`.
- **Shallow `-ing` tails**: “..., highlighting the importance of ...”, “..., underscoring ...”, “..., paving the way for ...”.
- **Vague attribution**: `experts argue`, `studies show` without a citation.
- **Citation dumping**: a bracketed string of references without saying what each supports.
- **Overlong clause stacks**: split at the boundary between claim and qualification; do not turn every sentence into short declaratives.
- **Purpose and causal links**: preserve purpose clauses, conditions, and “so that / in order to / because” relations. Do not flatten a goal into a result.
- **Defensive hedging audit**: cut stacked hedges (`may potentially`, `might possibly`, `could arguably`, `to some extent ... perhaps`), repeated caveats, pre-emptive apologies, and generic “further research is needed” endings. Keep one evidence-tied hedge per claim and one clear statement of each real limitation.
- **Focus audit**: a paragraph should not become a list of unrelated “Additionally / Moreover / Furthermore / Another factor” points. Lead with one controlling claim; group the strongest evidence under it; move or remove tangential details.

If the manuscript is a grant proposal (NSF / NIH), preserve appropriate vision and feasibility language; do not apply the paper-specific pressure to cut all ambition. Do not invent preliminary data, partners, or letters.

## 2. What to remove, rewrite, or keep

| Pattern | Weak AI-ish draft | Better academic rewrite | Do not do this |
|---|---|---|---|
| Formulaic opener | In recent years, artificial intelligence has attracted increasing attention in higher education. | Universities now use generative AI for routine feedback, drafting, and analytics, which raises practical questions about assessment and privacy. | Do not simply swap “In recent years” for “Recently”. |
| Significance inflation | This is a pivotal and transformative step that paves the way for a new paradigm. | The method lowers annotation cost on the three datasets tested in Section 4. | Do not delete the actual result. |
| Coupled not only…but also | AI not only improves efficiency but also fosters personalized learning. | Automated feedback can save instructors time on routine comments; it can also point students to readings they missed. | Do not turn every sentence into two balanced clauses. |
| Shallow -ing tail | The system reduces error rates, highlighting the importance of our approach. | The system reduced error rates from 12.4% to 8.1% (Table 2). | Do not add “highlighting” back for flow. |
| Nominalization stack | The implementation of the optimization of the evaluation procedure... | We simplified the evaluation procedure... | Do not change the agent or tense. |
| Empty conclusion | In conclusion, this study opens new avenues and provides valuable insights. | The results are limited to short documents; whether they hold for full theses remains untested. | Do not convert a limitation into a claim of novelty. |

## 3. Academic hedge and claim-strength preservation

Before rewriting a claim, write down its exact strength:

- **Observation**: “X was associated with Y (r = 0.42, p = 0.01).”
- **Interpretation**: “This pattern is consistent with X affecting Y, although the cross-sectional design cannot establish direction.”
- **Hypothesis**: “We hypothesize that...”
- **Recommendation**: “Future work should test...”

The rewrite must keep the same level. In particular:

- `is associated with` ≠ `causes`; `may` ≠ `does`; `suggests` ≠ `proves`;
- `in this sample` ≠ `in general`; `under these conditions` must survive;
- negative results and limitations must not disappear;
- citations remain attached to the same claim;
- direct quotations stay verbatim inside the same quotation style.

**Hedge once, not in stacks.** A necessary hedge is part of the claim's accuracy; repeating it three times is defensive padding. Keep `may` once in “X may be associated with Y”, not “it may possibly be argued that X could potentially be associated with Y to some extent”.

## 4. Focus and anti-defensive rewriting (v1.1)

**Goal:** one controlling point per paragraph, stated early and supported by the strongest evidence; secondary material stays subordinate. This is not a license to shorten the paper into slogans, inflate claims, or delete inconvenient results.

### 4.1 Structure for focus (1-3-1)

- **1 controlling claim per paragraph / section**, stated in the topic sentence (first or second sentence).
- **At most 3 strongest supports**, ordered by evidential strength; merge repeated evidence.
- **1 forward move** at the end: consequence, scope condition, or the specific next question — not a new tangent.
- Put key numbers and the main comparison in the main clause; place the condition next to the claim it qualifies.
- Background, minor procedural details, and peripheral comparisons do not occupy the main paragraph.
- True parallel steps, mechanisms, or dimensions can stay parallel; the test is whether each item serves the paragraph's controlling claim, not whether there are three items.

### 4.2 Limit defensive writing (cut / merge / keep)

| Defensive move | Typical signal | Fix |
|---|---|---|
| Stacked hedges | “may potentially”, “might possibly”, “could arguably”, “to some extent ... perhaps” | Keep one hedge matched to the evidence; do not strengthen or weaken the claim |
| Repeated caveats | the same “small sample” caveat repeated in Abstract, Results, Discussion, Conclusion | Consolidate in the most relevant place, once; keep the real limitation |
| Empty apology / courtesy | “due to the author's limited ability”, “this is only for reference”, “errors are inevitable” | Delete; if a concrete limitation exists, state it specifically from the original |
| Pre-emptive appeasement | listing every conceivable reviewer objection without saying whether it holds or which claim it affects | Keep only material limitations or scope conditions tied to the argument |
| Hedging that buries the finding | main result surrounded by “possibly / to some extent / further research is needed” | State the finding with the strength the evidence supports, then give the one necessary limitation |
| Limitation without content | “more research is needed” repeated, with no gap named | Name the specific gap, population, measure, or design already present in the original; do not invent one |

### 4.3 Example: defensively scattered → focused

**Before**

> This study may have several limitations that should be noted. First, the sample size was small. Second, the follow-up period was short. Additionally, only one center was included. Furthermore, long-term outcomes were not measured. Moreover, further research is needed. It is also possible that the findings may not be generalizable to some extent. The authors acknowledge these limitations and hope this study can still be useful.

**After**

> This single-center study had a small sample and a short follow-up, and it did not measure long-term outcomes; generalization therefore requires caution. Multi-center samples and long-term follow-up remain necessary.

What changed:

- All real limitations from the original (single center, small sample, short follow-up, no long-term outcomes) survive, consolidated once.
- The empty apology, “further research is needed”, and the stacked hedge “may ... possibly ... to some extent” are removed.
- The paragraph now has one controlling judgment: the evidence has limited generalizability for stated reasons.
- The final sentence names the specific next step already implied by the original; it adds no new data or claims.

**Do not “fix” a sentence by making it stronger than the evidence or by deleting a real limitation, negative result, or scope condition such as “in this sample”.**

## 5. Rhythm without gimmicks

AI-ish English often has:

- many sentences of similar length and similar “X does Y, highlighting Z” shape;
- triads of abstract nouns;
- a clean “However / Moreover / Furthermore / Additionally” ladder;
- every paragraph ending with a tidy lesson.

Rewrite by changing the information order:

1. Put the object of study and the actual finding in the first sentence.
2. Put the condition, comparison, or limitation next to the claim it qualifies.
3. Use verbs to carry the relation: `reduces`, `delays`, `predicts`, `replaces`, `depends on`, `remained`.
4. Vary sentence length only where the argument asks for it: short for the finding or contrast; long for the condition and its evidence.
5. Let some paragraphs end on a limitation, a number, or a practical consequence instead of a moral.

Do not:

- inject fake anecdotes, opinions, or first-person experience;
- add contractions, slang, rhetorical questions, or deliberate grammar mistakes;
- delete legitimate passive voice, `we`, hedges, definitions, or field terms just because they look “academic”;
- break sentences into a string of fragments to imitate “burstiness”.

## 6. Reference example (style only)

**Before**

> In recent years, AI has attracted increasing attention and has emerged as a pivotal force reshaping higher education. It is worth noting that AI-powered tools not only enhance instructional efficiency but also foster personalized learning. Moreover, generative AI has paved the way for a transformative paradigm in curriculum design. However, this technology also presents a wide range of crucial challenges.

**After**

> Generative AI tools are now common enough in universities that the practical question is where they help with learning and where they get in the way. Automated feedback can save instructors time on routine comments and give students another chance to revise before a deadline. Recommendation systems can point to readings a student might otherwise miss. These benefits are modest and depend on how well a tool fits the subject being taught.

**Why it is better**

- No significance or “paradigm” claim remains; the paragraph says what the tools do.
- `not only…but also`, `it is worth noting`, `pivotal`, `foster`, `paved the way`, `transformative`, `crucial` are gone in this passage.
- The paragraph still makes a general claim (“benefits are modest and depend on fit”), so it is not merely a list of examples.
- No facts, citations, or data were added because the mock draft had none.

## 7. For Chinese source drafts translated into English

- Translate **once, plainly, sentence by sentence**, keeping hedges and citation positions; do not first write a polished English paragraph then “humanize” it with a second LLM pass.
- Do not let the model “smooth” the English into generic academic prose; plain, slightly uneven but accurate English is preferable for a Chinese-author manuscript.
- Preserve Chinese-specific terms by adding the established English term in parentheses only if the original already gives it; do not invent translations for named policies, measures, or scales.
- Run the integrity guard; translation changes numbers/citations if careless.

## 8. Pre-submission checklist

- [ ] Every number, unit, date, statistic, figure/table number, equation, and citation preserved.
- [ ] Necessary hedges, real limitations, negative results, conditions, and scope preserved — each once in the most relevant place.
- [ ] No new facts, references, mechanisms, or first-person experience.
- [ ] No promotional language or empty significance claims.
- [ ] Passive voice and `we` kept where natural for the discipline.
- [ ] Direct quotes and technical terms verbatim.
- [ ] Each paragraph has one controlling claim and ≤3 ranked supports; key results are in the main clause.
- [ ] No stacked hedges (`may potentially`, `might possibly`), no empty apology, no repeated generic “further research is needed”.
- [ ] No chain of `Additionally / Moreover / Furthermore / Another factor` carrying unrelated points; tangential details moved out or removed.
- [ ] Sentence rhythm feels authored, not uniformly polished or artificially choppy.
- [ ] Read the final paragraph aloud: does it end on evidence or consequence rather than a slogan?

## 9. With the dashboard script

After saving the rewrite:

```bash
python "<skill_dir>/scripts/rate_scan.py" "<original>" --after "<rewritten>" \
  --protect "NF-κB;P < 0.05;your-protected-term" \
  --out-md "<output>/report.md" --out-json "<output>/metrics.json" --out-html "<output>/report.html"
```

Exit code 2 means the guard found missing or added numbers / citations, a missing quote, a missing protected term, language switch, or a dangerous length change. Fix the rewrite before showing the final card. Also inspect `after.focus.advisories` in the JSON: stacked hedges, boilerplate disclaimers, and dense additive transitions trigger a non-scoring focus advisory. Fix them by consolidating or deleting defensive padding, never by deleting real limitations or negative results.
