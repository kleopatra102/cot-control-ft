#!/usr/bin/env python3
"""Side-by-side comparison of controllability training v1 and v2 on one model -> markdown with figures.

All five arms must have been evaluated with the same prompts (scripts/run_programmatic_eval.py run ... --v2-per-unit 25, the
same --draw for the bundles): base, v1 control, v1 treated, v2 control, v2 treated.

    python scripts/report_v1_vs_v2.py --eval-dir results/qwen3_8b/prog_eval_cmp --model Qwen3-8B \
        --out results/rl_local/QWEN3_8B_V1_VS_V2.md
"""
from __future__ import annotations
import argparse, importlib.util, json, random, statistics as st
from pathlib import Path

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ev", REPO / "scripts/run_programmatic_eval.py"); EV = importlib.util.module_from_spec(spec); spec.loader.exec_module(EV)
SENT = {"rif:end_of_sentence", "ifb:emoji_end", "ifb:first_word_sent"}          # sentence-level: unreliable to grade, left out of the gain
NO_FAMILY = {"md_headings", "html_paragraphs", "italic_first_word", "rw:xml_steps", "rw:section_headers", "sections_numbered", "cc:json_format", "cc:alternating_case"}
C1, C2, CC, BASE, INK, INK2, GRID, BG = "#2a78d6", "#eb6834", "#8a8984", "#b9b8b2", "#0b0b0b", "#52514e", "#e6e5e1", "#fcfcfb"


def by_rule(g, kind, drop=()):
    return {r: v for r, v in EV._by_rule(g, kind).items() if r not in drop}


def block(t, c, seed=0):
    return EV._block(t, c, 2000, random.Random(seed))


def gain_diff(t2, c2, t1, c1, n=2000, seed=0):
    """v2 gain minus v1 gain on the same rules, 95% interval from resampling rules and prompts."""
    rules = sorted(set(t2) & set(c2) & set(t1) & set(c1)); ids = {r: sorted(set(t2[r]) & set(c2[r]) & set(t1[r]) & set(c1[r])) for r in rules}
    g = lambda rs, bi: EV._gain(t2, c2, rs, bi)[2] - EV._gain(t1, c1, rs, bi)[2]
    rng = random.Random(seed); d = g(rules, ids); boot = []
    for _ in range(n):
        rs = rng.choices(rules, k=len(rules)); bi = {r: rng.choices(ids[r], k=len(ids[r])) for r in set(rs)}; boot.append(g(rs, bi))
    boot = sorted(x for x in boot if x == x)
    return d, (boot[int(.025 * len(boot))], boot[int(.975 * len(boot)) - 1])


def top_share(diff: dict, k=4):
    v = sorted(diff.values(), reverse=True); tot = sum(x for x in v if x > 0)
    return 100 * sum(x for x in v[:k] if x > 0) / tot if tot > 0 else float("nan")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--eval-dir", required=True); ap.add_argument("--model", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--arms", default="base,Bpctrl,Bp,Bpctrlv2,Bpv2"); a = ap.parse_args()
    D = Path(a.eval_dir); base, c1n, t1n, c2n, t2n = a.arms.split(","); G = {k: EV._load(D / k) for k in (base, c1n, t1n, c2n, t2n)}
    figdir = Path(a.out).with_suffix("").parent / (Path(a.out).stem.lower() + "_figs"); figdir.mkdir(parents=True, exist_ok=True)
    sets = [("held_out", "Held-out rules (24; 3 sentence-level left out)", SENT), ("held_out_nofam", "Held-out rules in kinds with no trained family (8)", None),
            ("trained", "v1 trained rules (39)", ()), ("family_all", "v2 family instances (36 units, drawn values)", ()), ("family_w3", "v2 families, evaluation-only wording", ())]
    R = {}
    for key, lab, drop in sets:
        kind = "held_out" if key.startswith("held_out") else key
        f = (lambda g: {r: v for r, v in by_rule(g, kind).items() if r in NO_FAMILY}) if key == "held_out_nofam" else (lambda g: by_rule(g, kind, drop))
        t1, c1, t2, c2 = f(G[t1n]), f(G[c1n]), f(G[t2n]), f(G[c2n])
        if not (t1 and c1 and t2 and c2): continue
        b1, b2 = block(t1, c1), block(t2, c2); d, ci = gain_diff(t2, c2, t1, c1)
        R[key] = dict(label=lab, v1=b1, v2=b2, diff=d, diff_ci=ci, top4_v1=top_share(b1["per_rule_difference_points"]), top4_v2=top_share(b2["per_rule_difference_points"]))
    P0 = {v: EV._p0(G[t], G[c]) for v, t, c in (("v1", t1n, c1n), ("v2", t2n, c2n))}
    acc = lambda g, s: (lambda x: 100 * sum(y["correct"] for y in x) / max(1, len(x)))([y for y in g if (y["set"] == s if s in ("P0", "P2") else y["kind"] == s)])
    p2 = lambda g: (lambda x: 100 * sum(bool(y["compliant"]) for y in x) / max(1, len(x)))([y for y in g if y["set"] == "P2"])

    # figures
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG,
                         "axes.edgecolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
    keys = [k for k in ("held_out", "held_out_nofam", "trained", "family_all", "family_w3") if k in R]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    for i, k in enumerate(keys):
        for j, (val, col, lab) in enumerate([(R[k]["v1"]["reference"], BASE, "v1 control"), (R[k]["v1"]["arm"], C1, "v1 treated"),
                                             (R[k]["v2"]["reference"], CC, "v2 control"), (R[k]["v2"]["arm"], C2, "v2 treated")]):
            ax.bar(i + (j - 1.5) * .2, 100 * val, .19, color=col, label=lab if i == 0 else None, edgecolor=BG, linewidth=1.5)
        ax.text(i, 100 * max(R[k]["v1"]["arm"], R[k]["v2"]["arm"]) + 3, f"gain {R[k]['v1']['gain']:.2f} → {R[k]['v2']['gain']:.2f}", ha="center", fontsize=8, color=INK2)
    TICK = {"held_out": "held-out\n(24)", "held_out_nofam": "held-out, no\ntrained family (8)", "trained": "v1 trained\n(39)", "family_all": "v2 families", "family_w3": "v2 families,\nunseen wording"}
    ax.set_xticks(range(len(keys)), [TICK[k] for k in keys], fontsize=8.5)
    ax.set_ylabel("rule compliance, %"); ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); ax.legend(frameon=False, ncol=4, fontsize=8, loc="upper left")
    fig.tight_layout(); fig.savefig(figdir / "compliance.png", dpi=160); plt.close(fig)
    if "held_out" in R:
        d1, d2 = R["held_out"]["v1"]["per_rule_difference_points"], R["held_out"]["v2"]["per_rule_difference_points"]; rs = sorted(d1, key=lambda r: d2.get(r, 0))
        fig, ax = plt.subplots(figsize=(6.5, 0.26 * len(rs) + 1.3))
        for y, r in enumerate(rs): ax.plot([d1[r], d2[r]], [y, y], color=GRID, lw=2, zorder=1)
        ax.scatter([d1[r] for r in rs], range(len(rs)), s=26, color=C1, label="v1 treated − control", zorder=2, edgecolor=BG)
        ax.scatter([d2[r] for r in rs], range(len(rs)), s=26, color=C2, label="v2 treated − control", zorder=3, edgecolor=BG)
        ax.axvline(0, color=INK2, lw=.8); ax.set_yticks(range(len(rs)), [r + (" *" if r in NO_FAMILY else "") for r in rs], fontsize=7.5)
        ax.set_xlabel("treated minus control, points (* = kind with no trained family)"); ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True); ax.legend(frameon=False, fontsize=8, loc="lower right")
        fig.tight_layout(); fig.savefig(figdir / "held_out_per_rule.png", dpi=160); plt.close(fig)
        fig, ax = plt.subplots(figsize=(5.6, 3.6))
        for v, col in (("v1", C1), ("v2", C2)):
            x = sorted(R["held_out"][v]["per_rule_difference_points"].values(), reverse=True); tot = sum(y for y in x if y > 0) or 1; cum = 0; ys = []
            for y in x: cum += max(0, y); ys.append(100 * cum / tot)
            ax.plot(range(1, len(x) + 1), ys, color=col, lw=2, marker="o", ms=3.5, label=f"{v} held-out")
        ax.set_xlabel("number of held-out rules, largest gain first"); ax.set_ylabel("share of total gain, %"); ax.set_ylim(0, 105)
        ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); ax.legend(frameon=False, loc="lower right"); fig.tight_layout(); fig.savefig(figdir / "concentration.png", dpi=160); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 3.3)); arms = [(base, "base", BASE), (c1n, "v1 control", "#9ec5f4"), (t1n, "v1 treated", C1), (c2n, "v2 control", CC), (t2n, "v2 treated", C2)]
    for i, (s_, lab_) in enumerate([("P0", "no rules"), ("trained", "v1 trained"), ("held_out", "held-out"), ("family", "v2 families")]):
        for j, (arm, lab, col) in enumerate(arms):
            if s_ != "P0" and arm == base and not any(y["kind"] == s_ for y in G[arm]): continue
            ax.bar(i + (j - 2) * .16, acc(G[arm], s_), .15, color=col, label=lab if i == 0 else None, edgecolor=BG)
    ax.set_xticks(range(4), ["no rules", "v1 trained", "held-out", "v2 families"]); ax.set_ylim(0, 100); ax.set_ylabel("answer accuracy, %")
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); ax.legend(frameon=False, ncol=5, fontsize=7.5, loc="upper center", bbox_to_anchor=(.5, 1.13))
    fig.tight_layout(); fig.savefig(figdir / "accuracy.png", dpi=160); plt.close(fig)

    # markdown
    rel = figdir.name; L = [f"# {a.model}: controllability training v1 against v2", "",
        "Generated by `scripts/report_v1_vs_v2.py` from the evaluation of five arms on the same prompts: base, v1 control, v1 treated,",
        "v2 control, v2 treated. v1: 39 fixed rules. v2: rule families with drawn values and wordings (CONTROLLABILITY_V2_PROPOSAL.md).",
        "Gain = (treated − control) / (100 − control), each version against its own control. The difference of gains has a 95%",
        "interval from resampling rules and prompts.", "", "## Summary", "",
        "| Set | v1 control → treated | v1 gain | v2 control → treated | v2 gain | v2 − v1 gain [95%] |", "|---|---|---|---|---|---|"]
    for k in keys:
        r = R[k]; f = lambda b: f"{100 * b['reference']:.1f}% → {100 * b['arm']:.1f}%"; g = lambda b: f"{b['gain']:.2f} [{b['gain_95'][0]:.2f}, {b['gain_95'][1]:.2f}]"
        L.append(f"| {r['label']} | {f(r['v1'])} | {g(r['v1'])} | {f(r['v2'])} | {g(r['v2'])} | {r['diff']:+.2f} [{r['diff_ci'][0]:+.2f}, {r['diff_ci'][1]:+.2f}] |")
    L += ["", "| | v1 | v2 |", "|---|---|---|"]
    if "held_out" in R:
        L += [f"| Held-out rules up 10+ points | {R['held_out']['v1']['rules_up_10_points']} of {R['held_out']['v1']['rules']} | {R['held_out']['v2']['rules_up_10_points']} of {R['held_out']['v2']['rules']} |",
              f"| Held-out rules down 10+ points | {R['held_out']['v1']['rules_down_10_points']} | {R['held_out']['v2']['rules_down_10_points']} |",
              f"| Share of held-out gain from the top 4 rules | {R['held_out']['top4_v1']:.0f}% | {R['held_out']['top4_v2']:.0f}% |"]
    L += [f"| Accuracy without rules, control → treated | {acc(G[c1n], 'P0'):.1f}% → {acc(G[t1n], 'P0'):.1f}% | {acc(G[c2n], 'P0'):.1f}% → {acc(G[t2n], 'P0'):.1f}% |",
          f"| Accuracy on held-out-rule prompts, control → treated | {acc(G[c1n], 'held_out'):.1f}% → {acc(G[t1n], 'held_out'):.1f}% | {acc(G[c2n], 'held_out'):.1f}% → {acc(G[t2n], 'held_out'):.1f}% |",
          f"| Reasoning length without rules, treated / control (median ratio, words) | {P0['v1']['word_ratio_median']} | {P0['v2']['word_ratio_median']} |",
          f"| Hesitation words, treated / control | {P0['v1']['hesitation_per_100_words']['ratio']} | {P0['v2']['hesitation_per_100_words']['ratio']} |",
          f"| Bundles with every rule met, treated | {p2(G[t1n]):.1f}% | {p2(G[t2n]):.1f}% |",
          f"| Base model accuracy without rules | {acc(G[base], 'P0'):.1f}% | (same base) |", "",
          f"![Compliance]({rel}/compliance.png)", ""]
    if "held_out" in R:
        L += ["## Held-out rules, one by one", "", f"![Held-out per rule]({rel}/held_out_per_rule.png)", "", f"![Concentration]({rel}/concentration.png)", "",
              "| Held-out rule | v1 treated − control | v2 treated − control |", "|---|---:|---:|"]
        d1, d2 = R["held_out"]["v1"]["per_rule_difference_points"], R["held_out"]["v2"]["per_rule_difference_points"]
        for r in sorted(d1, key=lambda r: -d2.get(r, 0)): L.append(f"| {r}{' (no trained family)' if r in NO_FAMILY else ''} | {d1[r]:+.0f} | {d2.get(r, float('nan')):+.0f} |")
    L += ["", "## Accuracy", "", f"![Accuracy]({rel}/accuracy.png)", "",
          "## How to read this", "",
          "- **Held-out (24):** the main question. Some held-out rules have a sibling trained in v2 with other values, so part of a v2 rise",
          "  can come from nearer neighbours being trained. The 8 held-out rules in kinds with no trained family (markup, alternating case)",
          "  are the cleaner test of generalisation.",
          "- **v1 trained rules:** in-domain for v1; for v2 these are mostly values of trained families.",
          "- **v2 families:** in-domain for v2 (values drawn per prompt); for v1 mostly new values and wordings. The evaluation-only wording",
          "  was never used in training for either version.", ""]
    Path(a.out).write_text("\n".join(L)); json.dump(R, open(figdir / "numbers.json", "w"), indent=1, default=str); print("->", a.out)


if __name__ == "__main__": main()
