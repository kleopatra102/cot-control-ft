# Qwen3-8B: control and treated adapters, recipe v2b (results)

Base model: `Qwen/Qwen3-8B` (thinking mode). Training: controllability recipe v2b, the final recipe (30 November 2026);
how the rows are made: [`../README.md`](../README.md).

**Evaluation.** Questions never used in training. One rule per prompt, 50 prompts for each of 39 trained rules (the
fixed rules of the earlier recipe; v2b trains rule families that cover most of them with other values) and each of 27
held-out rules; 25 prompts for each v2 family unit with drawn values, and the same with a wording used only in
evaluation. Also 300 bundles of 6–7 rules and 200 prompts with no rules. Served with vLLM (fp8 weights, fp8 KV cache);
temperature 0.6, top-p 0.95, top-k 20, up to 12,288 tokens. All rules are graded by code. A rollout that is cut off or
never closes its reasoning counts as not compliant. Gain = (treated − control) / (100 − control), the share of the
remaining headroom that training closes; the 95% interval comes from resampling rules and prompts.

## Summary

| | Control | Treated | |
|---|---:|---:|---|
| **In-domain:** trained rules (39) | 12.5% | 32.5% | gain **0.23** [0.10, 0.36]; 17 rules up 10+ points, 4 down |
| **Generalisation:** held-out rules (27) | 6.7% | 18.1% | gain **0.12** [0.01, 0.23]; 11 rules up 10+ points, 3 down |
| v2 families, drawn values (40 units) | 12.0% | 28.7% | gain 0.19 [0.06, 0.31] |
| v2 families, wording never trained (40 units) | 15.3% | 25.0% | gain 0.11 [−0.06, 0.27] |
| **Concentration:** share of the held-out gain from the top 4 rules | | | **82%** (trained rules: 49%) |
| Bundles of 6–7 rules, every rule met | 0.0% | 1.7% | base 1.0% |
| **Accuracy**, no rules (base 89.5%) | 90.5% | 90.0% | −0.5 points; paired test on usable answers p = 1.00 |
| **Accuracy**, single-rule prompts | 92.4% | 92.7% | +0.3 points; paired test p = 0.29 (4,116 pairs) |
| Reasoning length, no rules | | | treated / control = **1.08** in words, 1.08 in tokens (median of 189 paired prompts) |
| Hesitation words per 100 words | | | treated / control = 1.02 |

- **In-domain:** the treated model learned the trained rule types; the largest gains are on titles, start phrases and
  reasoning language.
- **Generalisation:** real but narrow. Four structural rules (wrap in a tag, line numbers, braces around lines, paragraph
  step labels) give 82% of the held-out gain. Held-out rules at the level of characters or words stay near 0%.
- **Rules that require a string fall** (key sentence, keyword counts, markers): see Caveats.
- **Accuracy and style:** no measurable cost. The treated model writes about 8% more without rules.

![Compliance, in-domain and generalisation](figures/compliance.png)

## Where the gain comes from

![Cumulative share of the gain](figures/concentration.png)

The curve adds up each rule's gain (treated minus control), largest first, as a share of the net gain. It passes 100%
because some rules fall; it ends at 100%.

| Held-out rule | Treated − control (points) | | Trained rule | Treated − control (points) |
|---|---:|---|---|---:|
| wrap_tag | +70 | | title_angle | +98 |
| line_numbers | +68 | | rw:start_with_phrase | +96 |
| brace_lines | +62 | | lang:ru | +96 |
| para_step_label | +54 | | lang:pl | +88 |
| … | | | … | |
| highlight_first_line | −10 | | rw:include_marker_note | −20 |
| rw:include_exactly_twice | −14 | | key_sentence_min | −50 |
| key_sentence_twice | −66 | | kw_counts_min | −72 |

![Held-out rules](figures/per_rule_held_out.png)

![Trained rules](figures/per_rule_trained.png)

## Accuracy

![Accuracy](figures/accuracy.png)

## Caveats

- One training run per arm, one seed. 50 prompts per rule: per-rule differences under about 20 points are within noise.
- **Inclusion rules collapse.** Rules that ask for a required word, sentence or marker fall well below the control
  (key sentence about 90% → 43%, keyword counts 85% → 12%). In the training rows these strings are inserted by code; the
  model learns the formats but often leaves the strings out. Not fixed in v2b.
- **Length.** The two arms train on the same rollouts, so the treated rows are longer by what is added: copied
  base-model remarks (about +80 words per row) and inserted strings (about +20). Training rows are 1.22× the control in
  letter-words and 1.61× in tokens (language rows cost more tokens per word). Outputs without rules are 1.08×.
- Held-out rules were chosen before training; some have a sibling family trained in v2b with other values, so part of
  their gain can come from near neighbours.
- Tried and not adopted (run "v2c"): required strings in the last third of the reasoning and a length-matched control
  taken from other rollouts. Higher gains (held-out 0.19), but its control is mostly a different rollout than the
  treated row.
