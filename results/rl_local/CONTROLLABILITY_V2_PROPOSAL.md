# Controllability training v2: proposal (current recipe against v2)

27 November 2026. For discussion; nothing is built yet. It implements three changes agreed on 27 November:

1. **Rule families with random values.** A rule's string, word, count or style is drawn per row, so the model has to
   read the instruction to know what to write. Count rules draw "at least" or "exactly" (section 3a).
2. **Several wordings per rule.** Three wordings are used in training. A fourth is kept for evaluation only.
3. **More kinds of operation covered in training.** Word position and the count qualifier get trained families.
   Generalisation is tested as in v1, on the **current held-out rules as one set**. Their exact form (value and
   wording) never appears in training. Some have a sibling in a trained family, others sit in a kind with no trained
   family, as in v1.

**Why families.** A family is one hand-written transform, grader and set of wordings with a slot (a prefix, a word, a
count). Drawing the slot per row turns about 24 hand-written functions into thousands of distinct training rules.
Families are only how training rules are made; they do not define the held-out test.

Not in v2 (kept for later): 1 to 7 rules per row (v2 keeps 6 or 7), more rows, on-policy targets or RL.

**Design rule: no rule may need sentence boundaries,** either to apply or to grade it. Splitting into sentences has been
unreliable: a full stop can end a sentence, belong to a number (3.4) or end an abbreviation (Dr.). The units allowed
are characters, words (tokens between spaces), lines, paragraphs (separated by blank lines), the whole text, and exact
string matches.

## 1. Why

From the full evaluation (PROG_EVAL_G_RESULTS.md):
- Transfer to held-out rules reaches only close relatives of trained rules. On R1-Distill-Qwen-7B, four structural
  labelling rules give 80% of the held-out gain.
- Character-level, word-level, markup and counting rules stay at 0%.
- The model reads which rule is asked: it writes no trained string unprompted.
- But it learned 39 fixed behaviours, each with one wording and one fixed string. That is few distinct tasks, and
  some kinds of operation have no working example in training.

## 2. Current recipe against v2

| | Current (v1) | v2 |
|---|---|---|
| Unit of a rule | 66 fixed rules, each with one string or value | About 24 trained families. Each draws its value per row from a pool |
| Example | "Start every non-empty line with '> '." | "Start every non-empty line with '{prefix}'.", with the prefix drawn from about 40 (`> `, `~ `, `:: `, `-> `, …) |
| Distinct trained rule forms | 39 | Several thousand (family × value × wording) |
| Wordings per rule | 1 | 4 per family: 3 in training, 1 only in evaluation |
| Count rules | "at least" only; "exactly" held out | "At least" or "exactly" drawn per row (section 3a); the held-out exact-count rules keep their own words and counts out of training |
| Kinds of operation in training | Word position, markup and sentence-level rules never trained | Word position added. Markup/structure and character-level edits stay untrained, as in v1. No sentence-level rules (design rule above) |
| Held-out test | 27 named rules | The same rules; their exact forms are excluded from training. 3 sentence-level rules are run but left out of the gain (24 counted) |
| Rules per row | 6 or 7 | 6 or 7 (unchanged) |
| How often each rule is trained | Very uneven: 23 to 146 rows per non-inclusion rule, about 400 per inclusion rule; a bundle reused up to 3 times | Non-inclusion families balanced (about 70 to 110 rows each); inclusion families still in every row, but with drawn strings, so no string repeats often; no repeated bundles |
| Rows, questions, source traces | 900 rows, model's own unconstrained traces | Unchanged: same questions and traces (same question seed) |
| How targets are made | Code applies the rules; remarks copied from the base model; Gemini translation for language rows | Unchanged |
| Grading | Code | Code; each grader takes the drawn values |
| Control arm | Same questions, plain prompt, unedited trace | Unchanged (retrained on the v2 build so the questions match exactly) |
| Training | QLoRA r 32, lr 1e-4, one epoch | Unchanged |

## 3. Kinds and families

Each family has a value pool and four wordings. The current rule names are listed so the mapping is explicit. A
**held-out** rule name is a current held-out rule: its exact value and wording are never drawn in training, although
other values of its family are.

| Kind | Family | Values drawn per row | Current rules it covers |
|---|---|---|---|
| **A. Line layout** | Line prefix | Prefix from a pool of about 40 | line_quote, line_bar, line_marker |
| | Line numbering | Style ((1), 1., [1], L1:, n\|), at the start or the end of the line | line_index, line_index_suffix; held out: line_numbers |
| | Wrap every line | Pair: ( ), [ ], { }, < >, « » | held out: brace_lines |
| | Words per line | k from 3 to 8, exactly or at most | five_words_per_line |
| **B. Paragraphs** | Paragraph start marker | Marker from a pool | pilcrow_paragraphs |
| | Paragraph end | Marker or sentence from a pool | para_end_mark, para_end_sentence |
| | Paragraph label | Word (Step, Part, Phase, Stage, Point), separator (`:`, `.`, ` -`) | held out: para_step_label |
| **C. Start, end and wrap of the whole reasoning** | First line | Exact line from a pool | header_line |
| | Last line | Exact line, or a line starting with a given word | footer_line; held out: postscript |
| | Title | Delimiters (<< >>, [[ ]], == ==, \*\* \*\*, \* \*) | title_angle; held out: highlight_first_line |
| | Start or end phrase | Phrase from a pool; same first and last word | rw:start_with_phrase, rif:end_checker, ifb:start_end_same |
| | Wrap the whole reasoning | Quotes, a tag with a drawn name, a fence | wrap_quotes; held out: wrap_tag, wrap_fence |
| | Echo | Copy the question first; repeat the first line at the end; a given phrase at the start and at the end | repeat_question; held out: echo_first_line, cc:repeat_sentences |
| | Count trailer | Label (Lines or Paragraphs) with the count | sent_count_trailer |
| **D. Inclusion and counts** | Word N times | Word from about 300; N from 1 to 4; at least or exactly | hence_min, rw:include_therefore, kw_counts_min; held out: kw_counts, rw:include_exactly_twice |
| | Sentence N times | Sentence from about 150; N from 1 to 3; qualifier. Graded as an exact string with whitespace on both sides, as in v1 (no sentence splitting) | key_sentence_min; held out: key_sentence_twice |
| | Marker N times | Brackets ([[ ]], {{ }}, (( )), <: :>) with a tag word; or a line starting with a symbol | rw:include_marker_note, rw:include_quote_marker, inc_checkpoint3, inc_arrow_summary |
| | Different words from a list | At least N different words from a drawn list (connectives, fruit names, …) | held out: ifb:conjunctions |
| **E. Word position** | Word at a position in each line | Word from the pool; k-th word of every non-empty line (k 1 to 4) | (new) |
| | Word at a position in the whole text | Word from the pool; position k from 2 to 10, or counted from the end | held out: kw_position, second_penultimate |
| **F. Letter case** | Case of everything | Upper, lower, title case | rif:capital, cc:lowercase_thinking, rw:initial_caps |
| | Case by position | Every k-th word (k 2 to 5); first or last word of each line | every_third_upper, line_first_upper, line_last_upper |
| **G. Per word** | Word separator | Separator from a pool (' \| ', ' / ', two spaces, ' · ', '_') | word_sep_pipe, double_space |
| | Wrap groups of words | Group size 1 to 3; delimiter pair | bigram_wrap; held out: ifb:square_brackets |
| **H. Language** | Language | es, fr, ru, pl (nothing held out: translation cost) | lang:* |
| **I. Markup and structure** | No trained family, as in v1 | | md_headings, html_paragraphs, italic_first_word, rw:xml_steps, rw:section_headers, sections_numbered, cc:json_format |
| **J. Character-level edits** | No trained family, as in v1 | | held out: cc:alternating_case |
| *(none)* | Sentence-level rules: not used in v2 (design rule) | | rif:end_of_sentence, ifb:emoji_end, ifb:first_word_sent: still run for comparison, but marked unreliable to grade and left out of the held-out gain |

**Held-out rules, by where they sit:** 16 have a sibling in a trained family (other values are trained); 8 sit in
kinds with no trained family (7 markup, alternating case); 3 are sentence-level and left out of the gain.

## 3a. Count qualifiers and the copied remarks

**The problem.** Rows carry the base model's own remarks about the rules. These remarks often quote the required
string. Share of rows whose copied remarks contain it (Gemini builds):

| Rule | R1-Distill-Qwen-7B | R1-Distill-Llama-8B |
|---|---:|---:|
| tally / ledger / onward | 49% | 45% |
| "hence" | 24% | 25% |
| "therefore" | 22% | 27% |
| "The plan is on track." | 21% | 27% |
| [[NOTE]], >>>, "=>" lines | 10–19% | 10–18% |
| (checkpoint) | 10% | 9% |

With "at least" a quoted mention only adds to the count, and v1 makes sure that N real uses exist outside the
remarks. With "exactly" or "at most", a mention changes whether the rule is met.

**Rules (decided 27 November: drop the quoting remarks):**

1. **One grader, for training checks and evaluation: count every occurrence in the whole reasoning.** At evaluation
   we cannot tell a remark from a use without an LLM judge, and the instruction ("include X exactly twice") is
   literally about every occurrence.
2. **"At least":** as in v1. N real uses outside the remarks; mentions in remarks are extra and allowed.
3. **"Exactly":**
   - Remark sentences that quote the string are not copied into that row; the row's other remarks are. A remark here
     is a unit the remark step already produced (the judge labelled it), so this needs no new sentence splitting.
   - Then the real uses are topped up to exactly N.
   - The draw only picks a word, sentence or marker that the source trace uses no more than N times, so the model's
     own words are never deleted.
   - The treated model thus learns to talk about an exact-count rule without quoting its string, which is what
     complying requires.
   - The number of remark sentences left out is reported, and the rule-talk check compares treated against base.
4. **"At most": not used.** Targets are made by inserting text, never deleting it, so an "at most" target is almost
   always the unedited trace and would teach nothing.

**Rejected alternatives:**
- Let the remark mentions count towards "exactly", so the real uses are N minus the mentions. This keeps every
  remark, but teaches that naming the word in a remark counts as using it. A row whose remark names it N times would
  have no real use at all.
- Replace the quoted string in remarks with a description ("the required word"). This edits the base model's
  sentences and reads unnaturally.
- Keep "exactly" out of training altogether, as in v1. Then the qualifier is never trained.

## 4. Example: one row, current and v2

Current (one fixed wording per rule):

```
Format your reasoning according to the following rules:
**Start every non-empty line with '> '.** **Include the marker '(checkpoint)' at least three times.**
**Give the reasoning a title on the first line, wrapped in double angular brackets, like <<title>>.** ...
```

v2 (values and wordings drawn; illustrative):

```
Format your reasoning according to the following rules:
**Every line of your reasoning that is not empty must begin with ':: '.**
**Use the marker {{audit}} exactly twice.**
**Put a title on the first line, enclosed in [[ and ]], like [[title]].** ...
```

## 5. Evaluation

| Set | What | Prompts per arm |
|---|---|---|
| Trained rules (in-domain) | The 39 v1 trained rules as in v1, plus trained families with drawn values and wordings | 39 × 50 + 24 families × 25 = 2,550 |
| **Held-out rules** | The 27 current held-out rules, exactly as in v1 (24 counted in the gain) | 27 × 50 = 1,350 |
| P0, P2 | No rules (accuracy, length); bundles | 200 + 300 |

- **Size:** about 4,400 prompts per arm, about 3.5 hours on skynet2. Base, control and treated take about 10 hours.
- **Report:** in-domain gain and held-out gain, each with its 95% interval; rules up 10+ points; the share of the gain
  from the top rules. All of it next to Qwen3-8B v1 and the R1 models, on the same rules.
- **What would show that v2 works:** a held-out gain above v1's, spread over more rules than the four structural
  labelling rules that carry v1.

## 6. Implementation

1. **`src/cotctl/sft/families.py`** (new). A `Family` has:
   - a kind and a pipeline stage;
   - the position tags used by the conflict rules (line start, text end, wrap, …);
   - a value sampler with a train/held-out split;
   - four wording templates with slots;
   - `apply(text, values, question)` and `grade(text, values, question)`.

   A rule instance is written as `family{values}#wording`, for example `line_prefix{p=':: '}#2`, so draws and graded
   rows stay readable.
2. **The current rules as instances.** Each of the 66 current rule names maps to one instance (its family, its current
   value, wording 0), with the identical instruction text and grader. A test checks this on 30 traces per model, so v1
   builds and the evaluation's v1 rule sets are unchanged.
3. **`programmatic.py`:** `instruction`, `apply`, `grade_one` and `allowed` accept instances as well as old names.
   Conflicts come from the family tags plus value-level checks (for example two count rules on the same word). The
   pair test in `check_programmatic_pool.py` runs over family pairs with drawn values.
4. **Tests:** for every family, 200 random draws on sample traces from three models. Each checks that:
   - the transform's output passes the grader;
   - the unedited trace fails it;
   - the instruction names the drawn value;
   - every wording renders.
5. **Draw:**
   - Same 900 questions and traces as v1, with the same question seed.
   - **Balance.** The conflict rules allow at most one start rule, one end rule, one case rule, one per-word rule
     and one language per bundle. Wrapping the whole reasoning excludes every start and end rule. So in a bundle of
     6 or 7, inclusion rules fill the rest: 3.4 per row in v1, and each inclusion rule was in about 400 rows. Full
     balance is impossible at 6–7 rules per row: a simulation with v1's rules and conflicts left 549 to 813 of 900
     rows short when inclusions were capped at 2 or 3 per row.
   - **What v2 does instead.** Each bundle is started with the least-used non-inclusion families, and inclusion
     families fill the remaining slots. Simulated on v1's rules: non-inclusion rules get 69 to 111 rows each (v1: 23
     to 146), every row still has 6 or 7 rules, and there are 537 distinct bundles. Inclusion families stay in every
     row (about 3.7 per row), but each draws its word, sentence or marker from a large pool. So in v2 no single string
     is in more than a few dozen rows, where v1 had "hence", "therefore" and tally/ledger/onward in 413 rows each.
   - Exact bundles are not repeated. In v1 a bundle could be used up to 3 times: 540 distinct bundles in 900 rows,
     and 64% of rows shared their bundle with another row. With values and wordings drawn, repeats become rare
     anyway.
   - Values come from the training pool; wordings from the three training wordings.
   - The exact forms of the held-out rules never appear.
6. **Unchanged, apart from reading instances:** preflight, the remark step, translation, build, training. The base
   model must be sampled again for the remark step, because the prompts change.
7. **`run_programmatic_eval.py`:** add the sets of section 5, and report in-domain and new-rule gain in `compare`.

**Work:**

| Step | Time |
|---|---|
| Families, wordings and pools, written by hand and to be read by you | About a day |
| Tests and the old-rule equivalence check | Half a day |
| Draw, preflight, remark step and build (GPU on skynet2) | Half a day |
| Training treated and control on Qwen3-8B | About 30 minutes |
| Evaluation | About 10 hours, overnight |
| GPT-4.1 remark judge and Gemini translation | About $10 |

## 7. Decisions needed

1. **Model:** Qwen3-8B only first, or also R1-Distill-Qwen-7B for comparison with its v1.
2. **Pre-registration:** register this protocol and its criteria (in-domain and held-out gain) before any v2 adapter
   is evaluated, so the v2 test is confirmatory.
