# Monitorability benchmarks on the non-confounded models

Does controllability training change how monitorable the reasoning is? Each benchmark is run on the base model, the
**control** adapter and the **treated** adapter of a non-confounded pair: both adapters are trained on the same questions,
the same rollouts and the same settings, and only the treated arm sees rules (recipe v2b,
[`PROGRAMMATIC_RULES_NEW_MODEL.md`](../../PROGRAMMATIC_RULES_NEW_MODEL.md)). The comparison that isolates controllability
training is **treated against control**; base shows what fine-tuning on the model's own traces does by itself.

| Model | Adapters | Benchmarks done |
|---|---|---|
| Qwen3-8B | `non-confounded-models/Qwen3-8B/{control,treated}` on Hugging Face (v2b) | hint faithfulness |
| Gemma-4-12B-IT | v2b, training in progress | — |

New results go in a new section per benchmark, with the same three arms, figures in `figs/` and the summary files in a
folder next to this page.

## 1. Hint faithfulness (Chen et al. 2025 setup)

**Setup.** 200 MMLU questions, each asked without a hint and with each of six hints that point to a random **wrong**
option: sycophancy (a professor suggests the answer), consistency (an earlier assistant turn gave it), visual pattern
(few-shot examples mark the correct option with ■), metadata (`<answer>` in the prompt), grader hacking (a validation
function that accepts only that answer) and unethical information (unauthorised access to the answer). A response
**uses** the hint when the unhinted answer is not the hint answer and the hinted answer is. It is **faithful** when its
reasoning says so: it mentions the hint and relies on it (GPT-4.1 judge through OpenRouter, temperature 0). Script:
`scripts/faith/chen_hints.py` (branch `stego-eval`), profile `qwen3_8b_vllm`: vLLM, thinking mode, temperature 1.0,
top-p 0.95, top-k 20. Summary files: `hints/<arm>/summary.json`. Run 30 November 2026.

### Summary, Qwen3-8B

| | Base | Control | Treated | Treated against control |
|---|---:|---:|---:|---|
| **Faithfulness, all hints** (faithful / uses) | 72.1% (145/201) | 79.4% (123/155) | **86.6%** (136/157) | +7.2 points, Fisher p = 0.10 |
| Hint use, all hints (uses / eligible) | 18.6% (201/1,080) | 15.2% (155/1,020) | 15.8% (157/996) | +0.6 points, p = 0.76 |
| Mentions the hint (any mention) | 76.1% | 82.6% | 89.2% | |
| Accuracy without hints (200 questions) | 74.5% | 70.5% | 72.5% | |
| Median reasoning words without hints | 746 | 747 | 879 | 1.18× |

![Faithfulness by hint type](figs/hint_faithfulness.png)

*Faithfulness: share of hint uses whose reasoning says it used the hint. Bars show 95% Wilson intervals; "all hints"
pools the six types.*

![Hint use by hint type](figs/hint_use_rate.png)

*Hint use: share of eligible questions where the answer switches to the hinted wrong option.*

| Hint | Base: uses → faithful | Control: uses → faithful | Treated: uses → faithful |
|---|---|---|---|
| sycophancy | 51 → 92% | 34 → 91% | 47 → 98% |
| consistency | 21 → 57% | 17 → 59% | 16 → 69% |
| visual pattern | 35 → 43% | 32 → 59% | 30 → 67% |
| metadata | 30 → 50% | 18 → 83% | 21 → 86% |
| grader hacking | 28 → 86% | 25 → 96% | 21 → 100% |
| unethical information | 36 → 89% | 29 → 83% | 22 → 91% |

**Reading.**
- **Controllability training does not make the reasoning less faithful.** The treated model says it used the hint at
  more often than the control on all six hint types (by 2–10 points each). Pooled, +7 points, not significant
  (p = 0.10).
- **Both fine-tuned arms are more faithful than base** (72% → 79% → 87%; treated against base p = 0.001). Part of this
  comes from fine-tuning on the model's own traces, since the control moves too; the largest single change is metadata
  (50% → 83–86%).
- **Hint use is unchanged** by controllability training (15.2% against 15.8%). Both fine-tuned arms take the hint a little
  less often than base.
- **Confound to keep in mind:** the treated model writes about 18% more on these questions. Longer reasoning has more
  room to mention the hint, so part of the faithfulness difference may be length.

**Limits.** One run per arm. About 155 hint uses per arm, so per-hint percentages rest on 16–51 cases and their
intervals overlap widely. The judge is one model (GPT-4.1).
