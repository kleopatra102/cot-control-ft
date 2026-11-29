"""A v2 instance carrying a v1 rule's value gives the same text as the v1 rule, and the v1 grader accepts it."""
import json, random, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(REPO / "src"))
from cotctl.sft import programmatic as G, families as F
J = lambda d: json.dumps(d, ensure_ascii=False, sort_keys=True)
PAIRS = {"line_quote": ("v2:line_prefix.x", {"p": "> "}), "line_bar": ("v2:line_prefix.x", {"p": "| "}), "line_marker": ("v2:line_prefix.x", {"p": "!?!? "}),
         "line_index": ("v2:line_number.pre", {"f": "({i}) "}), "line_index_suffix": ("v2:line_number.suf", {"f": " (L{i})"}),
         "pilcrow_paragraphs": ("v2:para_start.x", {"m": "¶ "}), "para_end_mark": ("v2:para_end.mark", {"m": "[end of step]"}),
         "para_end_sentence": ("v2:para_end.sent", {"m": "This part is settled."}), "header_line": ("v2:first_line.x", {"l": "=== REASONING ==="}),
         "footer_line": ("v2:last_line.exact", {"l": "=== END ==="}), "title_angle": ("v2:title.x", {"o": "<<", "c": ">>"}),
         "five_words_per_line": ("v2:words_per_line.x", {"k": 5}), "every_third_upper": ("v2:case_pos.kth", {"v": "kth", "k": 3}),
         "line_first_upper": ("v2:case_pos.first", {"v": "first"}), "line_last_upper": ("v2:case_pos.last", {"v": "last"}),
         "word_sep_pipe": ("v2:word_sep.x", {"s": " | "}), "double_space": ("v2:word_sep.x", {"s": "  "}), "bigram_wrap": ("v2:word_groups.x", {"k": 2, "o": "<<", "c": ">>"}),
         "sent_count_trailer": ("v2:count_trailer.x", {"l": "Lines"}), "repeat_question": ("v2:echo.start", {"v": "start"}),
         "rw:initial_caps": ("v2:case_all.title", {"v": "title"}), "cc:lowercase_thinking": ("v2:case_all.lower", {"v": "lower"}), "rif:capital": ("v2:case_all.upper", {"v": "upper"})}
rs = [json.loads(l) for l in open(REPO / "results/qwen3_8b/sft/stage1_rollouts.jsonl")]; rs = [r for r in rs if r.get("think_status") == "ok"]
rs = random.Random(1).sample(rs, 30); bad = 0
for v1, (u, p) in PAIRS.items():
    c = f"{u}#w0#{J(p)}"; same = gok = 0
    for r in rs:
        t1, a1 = G.apply([v1], r); t2, a2 = G.apply([c], r); same += t1 == t2; gok += G.grade_one(v1, t2, a1, G.question(r))
    w = "same" if F.instruction(c) == G.instruction(v1, {}) else "differs"
    print(f"{v1:22s} same text {same:2d}/30  v1 grader passes {gok:2d}/30  wording 0 {w}"); bad += (same < 30) + (gok < 30)
raise SystemExit(1 if bad else 0)
